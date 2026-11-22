import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..core.config import get_settings
from ..core.db import get_engine
from ..domain.parsing import parse_date, to_decimal
from ..models.db import (ExpenseCategory, Invoice, InvoiceApproval, InvoiceDocument, InvoiceLineItem, Organization, ProcessingJob,
                         ValidationResult, ExtractionResult)
from ..services import extraction as ex
from ..services.files import UploadRejected, safe_display_name, storage_path, validate_upload
from ..services.pipeline import process_invoice, revalidate
from .audit import audit
from .deps import Ctx, require
from .schemas import DecisionIn, InvoiceUpdate

router = APIRouter(prefix="/api/invoices", tags=["invoices"])
FIELDS = ["invoice_number", "invoice_date", "due_date", "po_number", "invoice_type", "currency", "supplier_name",
          "supplier_address", "supplier_tax_id", "supplier_gstin", "supplier_contact", "customer_name", "billing_address",
          "shipping_address", "customer_tax_id", "customer_gstin", "subtotal", "discount", "taxable_amount",
          "cgst", "sgst", "igst", "other_taxes", "total_tax", "total_amount", "amount_payable", "notes"]


def _s(v):
    return None if v is None else (v.isoformat() if hasattr(v, "isoformat") else str(v))


def serialize(inv: Invoice, detail=False) -> dict:
    d = {"id": str(inv.id), "status": inv.status, "category_id": _s(inv.category_id),
         "has_duplicate_warning": inv.has_duplicate_warning, "created_at": _s(inv.created_at),
         **{f: _s(getattr(inv, f)) for f in FIELDS}}
    if inv.document:
        d["filename"] = inv.document.original_filename
    if detail:
        d["line_items"] = [{k: _s(getattr(li, k)) for k in ("description", "quantity", "unit", "unit_price",
                                                           "discount", "tax_rate", "tax_amount", "line_total")}
                           for li in inv.line_items]
    return d


def _get(ctx: Ctx, iid: str) -> Invoice:
    try:
        key = uuid.UUID(iid)
    except ValueError:
        raise HTTPException(404, "Invoice not found")
    inv = ctx.db.scalar(select(Invoice).where(Invoice.id == key, Invoice.organization_id == ctx.org_id,
                                              Invoice.deleted_at.is_(None)))
    if not inv:
        raise HTTPException(404, "Invoice not found")   # same response for "other org" and "missing"
    return inv


def _run_in_background(invoice_id, org_id):
    get_engine()
    from ..core import db as dbmod
    s = dbmod._Session()
    try:
        process_invoice(s, invoice_id, org_id)
    finally:
        s.close()


@router.post("/upload", status_code=201)
async def upload(background: BackgroundTasks, files: list[UploadFile] = File(...),
                 ctx: Ctx = Depends(require("upload"))):
    cfg = get_settings()
    org = ctx.db.get(Organization, ctx.org_id)
    if org.invoice_limit is not None:
        used = ctx.db.scalar(select(func.count()).select_from(Invoice).where(Invoice.organization_id == ctx.org_id,
                                                                            Invoice.deleted_at.is_(None)))
        if used + len(files) > org.invoice_limit:
            raise HTTPException(402, "Invoice limit for this plan reached")
    results = []
    for f in files:
        name = safe_display_name(f.filename)
        data = await f.read(cfg.max_upload_mb * 1024 * 1024 + 1)
        try:
            info = validate_upload(data, cfg.max_upload_mb * 1024 * 1024)
        except UploadRejected as exc:
            results.append({"filename": name, "ok": False, "error": str(exc)})
            continue
        dup = ctx.db.scalar(select(InvoiceDocument).where(InvoiceDocument.organization_id == ctx.org_id,
                                                          InvoiceDocument.sha256 == info.sha256))
        if dup:
            results.append({"filename": name, "ok": False, "error": "This exact file was already uploaded",
                            "existing_invoice_id": str(dup.invoice_id)})
            continue
        path = storage_path(cfg.storage_dir, str(ctx.org_id), info.kind)
        with open(path, "wb") as fh:
            fh.write(data)
        inv = Invoice(organization_id=ctx.org_id, status="uploaded")
        ctx.db.add(inv)
        ctx.db.flush()
        ctx.db.add(InvoiceDocument(organization_id=ctx.org_id, invoice_id=inv.id, original_filename=name,
                                   storage_key=path, mime_type=info.mime, size_bytes=info.size, sha256=info.sha256,
                                   uploaded_by=ctx.user.id))
        ctx.db.add(ProcessingJob(organization_id=ctx.org_id, invoice_id=inv.id))
        audit(ctx, "invoice.uploaded", "invoice", inv.id)
        results.append({"filename": name, "ok": True, "invoice_id": str(inv.id)})
    ctx.db.commit()   # jobs must be visible before the background worker starts
    for r in results:
        if r["ok"]:
            background.add_task(_run_in_background, uuid.UUID(r["invoice_id"]), ctx.org_id)
    return {"results": results, "ai_warning": ex.build_provider(cfg)[1]}


@router.get("")
def list_invoices(ctx: Ctx = Depends(require("view")), q: str | None = None, status: str | None = None,
                  supplier: str | None = None, currency: str | None = None, date_from: str | None = None,
                  date_to: str | None = None, category_id: str | None = None,
                  has_duplicate: bool | None = None,
                  sort: str = Query("created_at", pattern="^(created_at|invoice_date|total_amount|supplier_name)$"),
                  order: str = Query("desc", pattern="^(asc|desc)$"), page: int = Query(1, ge=1),
                  page_size: int = Query(25, ge=1, le=100)):
    stmt = select(Invoice).where(Invoice.organization_id == ctx.org_id, Invoice.deleted_at.is_(None))
    if q:
        like = f"%{q}%"
        stmt = stmt.where(Invoice.invoice_number.ilike(like) | Invoice.supplier_name.ilike(like))
    if status: stmt = stmt.where(Invoice.status == status)
    if supplier: stmt = stmt.where(Invoice.supplier_name.ilike(f"%{supplier}%"))
    if currency: stmt = stmt.where(Invoice.currency == currency.upper())
    if category_id: stmt = stmt.where(Invoice.category_id == category_id)
    if has_duplicate is not None: stmt = stmt.where(Invoice.has_duplicate_warning == has_duplicate)
    if date_from and parse_date(date_from): stmt = stmt.where(Invoice.invoice_date >= parse_date(date_from))
    if date_to and parse_date(date_to): stmt = stmt.where(Invoice.invoice_date <= parse_date(date_to))
    total = ctx.db.scalar(select(func.count()).select_from(stmt.subquery()))
    col = getattr(Invoice, sort)
    stmt = stmt.order_by(col.desc() if order == "desc" else col.asc()).offset((page - 1) * page_size).limit(page_size)
    rows = ctx.db.scalars(stmt).all()
    return {"items": [serialize(r) for r in rows], "total": total, "page": page, "page_size": page_size}


@router.get("/{iid}")
def detail(iid: str, ctx: Ctx = Depends(require("view"))):
    inv = _get(ctx, iid)
    vr = ctx.db.scalar(select(ValidationResult).where(ValidationResult.invoice_id == inv.id).order_by(
        ValidationResult.created_at.desc()))
    er = ctx.db.scalar(select(ExtractionResult).where(ExtractionResult.invoice_id == inv.id).order_by(
        ExtractionResult.created_at.desc()))
    return {**serialize(inv, detail=True),
            "validation": {"issues": vr.issues, "duplicates": vr.duplicates} if vr else None,
            "extraction": {"provider": er.provider, "simulated": er.simulated, "warnings": er.errors,
                           "confidence": (er.extracted or {}).get("confidence", {})} if er else None}


@router.get("/{iid}/document")
def document(iid: str, ctx: Ctx = Depends(require("view"))):
    inv = _get(ctx, iid)
    d = inv.document
    return FileResponse(d.storage_key, media_type=d.mime_type,
                        headers={"X-Content-Type-Options": "nosniff", "Content-Disposition": "inline",
                                 "Content-Security-Policy": "default-src 'none'; sandbox"})


@router.put("/{iid}/category")
def assign_category(iid: str, body: dict, ctx: Ctx = Depends(require("edit"))):
    """Assign or clear an expense category, including on approved invoices.

    This endpoint intentionally cannot change financial fields on an approved invoice.
    """
    inv = _get(ctx, iid)
    raw = body.get("category_id")
    category = None
    if raw not in (None, ""):
        try:
            category_id = uuid.UUID(str(raw))
        except ValueError:
            raise HTTPException(422, "Invalid category_id")
        category = ctx.db.scalar(select(ExpenseCategory).where(
            ExpenseCategory.id == category_id,
            ExpenseCategory.organization_id == ctx.org_id,
            ExpenseCategory.is_active.is_(True)))
        if not category:
            raise HTTPException(404, "Category not found")
    old = str(inv.category_id) if inv.category_id else None
    inv.category_id = category.id if category else None
    audit(ctx, "invoice.category_assigned", "invoice", inv.id,
          {"category_id": [old, str(category.id) if category else None]})
    return serialize(inv)


@router.put("/{iid}")
def update(iid: str, body: InvoiceUpdate, ctx: Ctx = Depends(require("edit"))):
    inv = _get(ctx, iid)
    if inv.status in ("approved", "processing"):
        raise HTTPException(409, f"A {inv.status} invoice cannot be edited")
    changes, patch = {}, body.model_dump(exclude_unset=True)
    for f, v in patch.items():
        if f == "line_items":
            continue
        if f == "category_id":
            new = uuid.UUID(v) if v else None
        elif f in ("invoice_date", "due_date"):
            new = parse_date(v) if v else None
            if v and new is None: raise HTTPException(422, f"{f}: unreadable date")
        elif f in ("subtotal", "discount", "taxable_amount", "cgst", "sgst", "igst", "other_taxes", "total_tax",
                   "total_amount", "amount_payable"):
            new = to_decimal(v) if v not in (None, "") else None
            if v not in (None, "") and new is None: raise HTTPException(422, f"{f}: not a number")
        else:
            new = (v.strip().upper() if f in ("currency", "supplier_gstin", "customer_gstin") else v) or None
        old = getattr(inv, f)
        if old != new:
            changes[f] = [_s(old), _s(new)]
            setattr(inv, f, new)
    if "line_items" in patch:
        inv.line_items.clear()
        for i, li in enumerate(patch["line_items"]):
            inv.line_items.append(InvoiceLineItem(
                organization_id=ctx.org_id, position=i, description=li.get("description"), unit=li.get("unit"),
                **{k: to_decimal(li.get(k)) for k in ex.LINE_MONEY}))
        changes["line_items"] = "replaced"
    ctx.db.flush()
    revalidate(ctx.db, inv, ctx.db.get(Organization, ctx.org_id).country)
    if inv.status == "failed" and inv.invoice_number:
        inv.status = "pending_review"
    audit(ctx, "invoice.edited", "invoice", inv.id, changes)
    return serialize(inv, detail=True)


@router.post("/{iid}/process", status_code=202)
def reprocess(iid: str, background: BackgroundTasks, ctx: Ctx = Depends(require("edit"))):
    inv = _get(ctx, iid)
    if inv.status in ("approved", "processing"):
        raise HTTPException(409, f"A {inv.status} invoice cannot be reprocessed")
    ctx.db.add(ProcessingJob(organization_id=ctx.org_id, invoice_id=inv.id))
    inv.status = "uploaded"
    ctx.db.commit()
    background.add_task(_run_in_background, inv.id, ctx.org_id)
    return {"status": "queued"}


@router.get("/{iid}/processing-status")
def processing_status(iid: str, ctx: Ctx = Depends(require("view"))):
    inv = _get(ctx, iid)
    job = ctx.db.scalar(select(ProcessingJob).where(ProcessingJob.invoice_id == inv.id).order_by(
        ProcessingJob.created_at.desc()))
    return {"invoice_status": inv.status, "job_status": job.status if job else None,
            "stage": job.stage if job else None, "error": job.error if job else None}


@router.get("/{iid}/validation")
def get_validation(iid: str, ctx: Ctx = Depends(require("view"))):
    inv = _get(ctx, iid)
    vr = ctx.db.scalar(select(ValidationResult).where(ValidationResult.invoice_id == inv.id).order_by(
        ValidationResult.created_at.desc()))
    return {"issues": vr.issues, "duplicates": vr.duplicates, "passed": vr.passed} if vr else \
        {"issues": [], "duplicates": [], "passed": None}


@router.post("/{iid}/validate")
def run_validation(iid: str, ctx: Ctx = Depends(require("edit"))):
    inv = _get(ctx, iid)
    issues, dups = revalidate(ctx.db, inv, ctx.db.get(Organization, ctx.org_id).country)
    return {"issues": issues, "duplicates": dups}


def _decide(iid, body: DecisionIn, ctx: Ctx, decision: str):
    inv = _get(ctx, iid)
    if inv.status not in ("pending_review", "rejected") or (decision == "approved" and inv.status != "pending_review"):
        raise HTTPException(409, f"Cannot {decision[:-1]} an invoice that is {inv.status}")
    if decision == "approved":
        vr = ctx.db.scalar(select(ValidationResult).where(ValidationResult.invoice_id == inv.id).order_by(
            ValidationResult.created_at.desc()))
        blocking = (vr and not vr.passed) or inv.has_duplicate_warning
        if blocking and not body.acknowledge_warnings:
            raise HTTPException(409, "This invoice has validation errors or a possible duplicate. "
                                     "Review them and approve again with acknowledge_warnings=true.")
    inv.status = decision
    ctx.db.add(InvoiceApproval(organization_id=ctx.org_id, invoice_id=inv.id, decision=decision,
                               decided_by=ctx.user.id, note=body.note))
    audit(ctx, f"invoice.{decision}", "invoice", inv.id,
          {"note": body.note, "acknowledged_warnings": body.acknowledge_warnings})
    return serialize(inv)


@router.post("/{iid}/approve")
def approve(iid: str, body: DecisionIn, ctx: Ctx = Depends(require("approve"))):
    return _decide(iid, body, ctx, "approved")


@router.post("/{iid}/reject")
def reject(iid: str, body: DecisionIn, ctx: Ctx = Depends(require("approve"))):
    return _decide(iid, body, ctx, "rejected")


@router.delete("/{iid}", status_code=204)
def delete(iid: str, ctx: Ctx = Depends(require("delete"))):
    inv = _get(ctx, iid)
    inv.deleted_at = datetime.now(timezone.utc)    # soft delete
    audit(ctx, "invoice.deleted", "invoice", inv.id)
