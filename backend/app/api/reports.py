from collections import defaultdict
from decimal import Decimal

from fastapi import APIRouter, Depends
from fastapi.responses import Response
from sqlalchemy import select

from ..domain.parsing import parse_date
from ..models.db import Invoice
from ..services import exports
from .audit import audit
from .deps import Ctx, require
from .invoices import _s

router = APIRouter(prefix="/api", tags=["reports"])


def _rows(ctx, status=None, supplier=None, currency=None, category_id=None, date_from=None, date_to=None):
    stmt = select(Invoice).where(Invoice.organization_id == ctx.org_id, Invoice.deleted_at.is_(None))
    if status: stmt = stmt.where(Invoice.status == status)
    if supplier: stmt = stmt.where(Invoice.supplier_name.ilike(f"%{supplier}%"))
    if currency: stmt = stmt.where(Invoice.currency == currency.upper())
    if category_id: stmt = stmt.where(Invoice.category_id == category_id)
    if date_from and parse_date(date_from): stmt = stmt.where(Invoice.invoice_date >= parse_date(date_from))
    if date_to and parse_date(date_to): stmt = stmt.where(Invoice.invoice_date <= parse_date(date_to))
    return ctx.db.scalars(stmt).all()


def _export_rows(invs):
    return [{c: _s(getattr(i, c, None)) for c in exports.COLUMNS} for i in invs]


@router.get("/exports/invoices/csv")
def export_csv(ctx: Ctx = Depends(require("export")), supplier: str | None = None, currency: str | None = None,
               category_id: str | None = None, date_from: str | None = None, date_to: str | None = None):
    rows = _export_rows(_rows(ctx, "approved", supplier, currency, category_id, date_from, date_to))  # approved only
    audit(ctx, "export.csv", "invoice", changes={"rows": len(rows)})
    return Response(exports.to_csv(rows), media_type="text/csv",
                    headers={"Content-Disposition": 'attachment; filename="invoices.csv"'})


@router.get("/exports/invoices/xlsx")
def export_xlsx(ctx: Ctx = Depends(require("export")), supplier: str | None = None, currency: str | None = None,
                category_id: str | None = None, date_from: str | None = None, date_to: str | None = None):
    rows = _export_rows(_rows(ctx, "approved", supplier, currency, category_id, date_from, date_to))
    audit(ctx, "export.xlsx", "invoice", changes={"rows": len(rows)})
    return Response(exports.to_xlsx(rows),
                    media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition": 'attachment; filename="invoices.xlsx"'})


def _money(v):
    return Decimal(str(v)) if v is not None else Decimal("0")


@router.get("/analytics/overview")
def overview(ctx: Ctx = Depends(require("view")), date_from: str | None = None, date_to: str | None = None):
    invs = _rows(ctx, date_from=date_from, date_to=date_to)
    by_status = defaultdict(int)
    value, pending = defaultdict(Decimal), defaultdict(Decimal)
    for i in invs:
        by_status[i.status] += 1
        if i.status in ("approved", "pending_review"):
            value[i.currency or "UNKNOWN"] += _money(i.total_amount)
        if i.status == "pending_review":
            pending[i.currency or "UNKNOWN"] += _money(i.total_amount)
    done = by_status["failed"] + sum(by_status[s] for s in ("pending_review", "approved", "rejected"))
    return {"total_invoices": len(invs), "by_status": dict(by_status),
            "value_by_currency": {k: str(v) for k, v in value.items()},
            "pending_value_by_currency": {k: str(v) for k, v in pending.items()},
            "duplicates_flagged": sum(i.has_duplicate_warning for i in invs),
            "processing_success_rate": None if not done else round(1 - by_status["failed"] / done, 4)}


@router.get("/analytics/monthly")
def monthly(ctx: Ctx = Depends(require("view")), date_from: str | None = None, date_to: str | None = None):
    out = defaultdict(lambda: {"count": 0, "value": defaultdict(Decimal)})
    for i in _rows(ctx, date_from=date_from, date_to=date_to):
        if i.invoice_date and i.status != "failed":
            m = out[i.invoice_date.strftime("%Y-%m")]
            m["count"] += 1
            m["value"][i.currency or "UNKNOWN"] += _money(i.total_amount)
    return [{"month": k, "count": v["count"], "value_by_currency": {c: str(x) for c, x in v["value"].items()}}
            for k, v in sorted(out.items())]


@router.get("/analytics/suppliers")
def by_supplier(ctx: Ctx = Depends(require("view")), date_from: str | None = None, date_to: str | None = None):
    out = defaultdict(lambda: {"count": 0, "value": defaultdict(Decimal)})
    for i in _rows(ctx, "approved", date_from=date_from, date_to=date_to):
        s = out[i.supplier_name or "Unknown"]
        s["count"] += 1
        s["value"][i.currency or "UNKNOWN"] += _money(i.total_amount)
    return sorted(({"supplier": k, "count": v["count"], "value_by_currency": {c: str(x) for c, x in v["value"].items()}}
                   for k, v in out.items()), key=lambda r: -r["count"])
