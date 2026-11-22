"""Processing orchestration: store -> OCR/text -> AI extraction -> validate -> duplicates.
A failure at any stage is recorded on the job/invoice; it never propagates as a crash."""
import logging
import os
import re
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..core.config import get_settings
from ..domain.duplicates import find_duplicates, norm_supplier
from ..domain.parsing import parse_date, to_decimal
from ..domain.validation import summarize, validate_invoice
from ..models.db import (AuditLog, ExtractionResult, Invoice, InvoiceDocument, InvoiceLineItem, Organization,
                         ProcessingJob, Supplier, ValidationResult)
from . import extraction as ex
from .ocr import extract_document

log = logging.getLogger("invoiceiq.pipeline")   # log ids/stages only, never invoice content

SCALAR = ex.TEXT_FIELDS + ["currency"]


def _apply_extraction(inv: Invoice, data: dict):
    for f in SCALAR:
        setattr(inv, f, data.get(f))
    for f in ex.DATE_FIELDS:
        setattr(inv, f, parse_date(data.get(f)))
    for f in ex.MONEY_FIELDS:
        setattr(inv, f, to_decimal(data.get(f)))
    inv.line_items.clear()
    for i, li in enumerate(data.get("line_items", [])):
        inv.line_items.append(InvoiceLineItem(
            organization_id=inv.organization_id, position=i, description=li["description"], unit=li["unit"],
            **{k: to_decimal(li[k]) for k in ex.LINE_MONEY}))


def _flat(inv: Invoice) -> dict:
    d = {f: getattr(inv, f) for f in SCALAR + ex.DATE_FIELDS + ex.MONEY_FIELDS}
    d["line_items"] = [{k: getattr(li, k) for k in ex.LINE_TEXT + ex.LINE_MONEY} for li in inv.line_items]
    return d


def revalidate(db: Session, inv: Invoice, country: str):
    """Run validation + duplicate detection against the saved invoice and store the result."""
    issues = validate_invoice(_flat(inv), country=country)
    doc = inv.document
    cand = dict(id=str(inv.id), file_hash=doc.sha256 if doc else None, supplier_name=inv.supplier_name,
                invoice_number=inv.invoice_number, invoice_date=inv.invoice_date, total_amount=inv.total_amount,
                currency=inv.currency)
    others = db.execute(select(Invoice, InvoiceDocument.sha256).outerjoin(
        InvoiceDocument, InvoiceDocument.invoice_id == Invoice.id).where(
        Invoice.organization_id == inv.organization_id, Invoice.id != inv.id, Invoice.deleted_at.is_(None))).all()
    existing = [dict(id=str(o.id), file_hash=h, supplier_name=o.supplier_name, invoice_number=o.invoice_number,
                     invoice_date=o.invoice_date, total_amount=o.total_amount, currency=o.currency)
                for o, h in others]
    dups = find_duplicates(cand, existing)
    inv.has_duplicate_warning = bool(dups)
    db.add(ValidationResult(organization_id=inv.organization_id, invoice_id=inv.id, issues=issues,
                            duplicates=dups, passed=summarize(issues)["passed"]))
    return issues, dups


def _upsert_supplier(db, inv):
    if not inv.supplier_name:
        return
    norm = norm_supplier(inv.supplier_name) or inv.supplier_name.lower()
    s = db.scalar(select(Supplier).where(Supplier.organization_id == inv.organization_id,
                                         Supplier.normalized_name == norm))
    if s is None:
        s = Supplier(organization_id=inv.organization_id, name=inv.supplier_name, normalized_name=norm,
                     address=inv.supplier_address, tax_id=inv.supplier_tax_id, gstin=inv.supplier_gstin)
        db.add(s)
        db.flush()
    inv.supplier_id = s.id


def process_invoice(db: Session, invoice_id: uuid.UUID, org_id: uuid.UUID):
    s = get_settings()
    inv = db.scalar(select(Invoice).where(Invoice.id == invoice_id, Invoice.organization_id == org_id))
    job = db.scalar(select(ProcessingJob).where(ProcessingJob.invoice_id == invoice_id).order_by(
        ProcessingJob.created_at.desc()))
    if inv is None or job is None:
        return
    org = db.get(Organization, org_id)
    job.status, job.attempts, inv.status = "running", job.attempts + 1, "processing"
    db.commit()
    stage = "read"
    try:
        doc = inv.document
        with open(doc.storage_key, "rb") as fh:
            data = fh.read()
        kind = {"application/pdf": "pdf", "image/jpeg": "jpeg", "image/png": "png"}[doc.mime_type]
        stage = "ocr"; job.stage = stage
        text_doc = extract_document(data, kind)
        doc.page_count = text_doc.page_count or None
        warnings = list(text_doc.warnings)
        if not text_doc.text.strip():
            raise ex.ExtractionError("No readable text found in the document")

        stage = "extract"; job.stage = stage
        provider, ai_warning = ex.build_provider(s)
        if provider:
            result = ex.extract_with_provider(provider, text_doc.text)
        else:
            # Never substitute fixed demo values into a real uploaded invoice.
            result = ex.extract_with_rules(text_doc.text, doc.original_filename)
            warnings.append(ai_warning or "AI not configured; used offline rule-based extraction")
            if not any(result.get(k) for k in ("invoice_number", "invoice_date", "supplier_name", "total_amount")):
                warnings.append("Local parser could not identify key invoice fields; manual review required")
        db.add(ExtractionResult(organization_id=org_id, invoice_id=inv.id,
                                provider=(result or {}).get("_meta", {}).get("provider", "none"),
                                simulated=bool(result and result["_meta"]["simulated"]),
                                ocr_text=text_doc.text, extracted=result, errors=warnings))
        if result:
            _apply_extraction(inv, result)
            _upsert_supplier(db, inv)
        stage = "validate"; job.stage = stage
        db.flush()
        revalidate(db, inv, org.country)
        inv.status, job.status, job.error = "pending_review", "done", None   # never auto-approved
        db.add(AuditLog(organization_id=org_id, action="invoice.processed", entity="invoice", entity_id=inv.id,
                        changes={"warnings": len(warnings)}))
    except Exception as exc:
        db.rollback()
        log.warning("processing failed invoice=%s stage=%s err=%s", invoice_id, stage, type(exc).__name__)
        inv = db.get(Invoice, invoice_id)
        job = db.scalar(select(ProcessingJob).where(ProcessingJob.invoice_id == invoice_id).order_by(
            ProcessingJob.created_at.desc()))
        inv.status, job.status, job.stage = "failed", "failed", stage
        job.error = str(exc) if isinstance(exc, ex.ExtractionError) else f"{type(exc).__name__} during {stage}"
    db.commit()
