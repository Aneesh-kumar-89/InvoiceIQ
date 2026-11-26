import io
import uuid
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from xml.sax.saxutils import escape

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from reportlab.lib import colors
from reportlab.lib.enums import TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle

from ..models.db import SalesInvoice, SalesInvoiceLineItem
from .audit import audit
from .deps import Ctx, require
from .sales_invoice_schemas import SalesInvoiceCreate

router = APIRouter(prefix="/api/sales-invoices", tags=["sales-invoices"])
CENT = Decimal("0.01")

def money(value: Decimal) -> Decimal:
    return value.quantize(CENT, rounding=ROUND_HALF_UP)

def calculate(body: SalesInvoiceCreate):
    rows = []
    subtotal = discount_total = tax_total = Decimal("0")
    cgst = sgst = igst = other_tax = Decimal("0")
    india = body.tax_mode == "india_gst"
    if india and (body.seller_country != "IN" or body.customer_country != "IN"):
        raise HTTPException(422, "India GST mode requires both seller and customer country to be IN")
    if india and (not body.seller_state_code or not body.customer_state_code):
        raise HTTPException(422, "Seller and customer state codes are required for India GST invoices")
    intra_state = (body.seller_state_code == body.customer_state_code)
    for i, item in enumerate(body.line_items):
        gross = money(item.quantity * item.unit_price)
        discount = money(item.discount)
        if discount > gross:
            raise HTTPException(422, f"Line {i+1}: discount cannot exceed line amount")
        taxable = money(gross - discount)
        tax = money(taxable * item.tax_rate / Decimal("100")) if body.tax_mode != "none" else Decimal("0.00")
        subtotal += gross
        discount_total += discount
        tax_total += tax
        if india:
            if intra_state:
                cgst += money(tax / 2)
                sgst += tax - money(tax / 2)
            else:
                igst += tax
        elif body.tax_mode == "international":
            other_tax += tax
        rows.append({"position": i, "description": item.description, "quantity": item.quantity,
                     "unit": item.unit, "unit_price": item.unit_price, "discount": discount,
                     "tax_rate": item.tax_rate, "taxable_amount": taxable, "tax_amount": tax,
                     "line_total": money(taxable + tax)})
    subtotal, discount_total = money(subtotal), money(discount_total)
    taxable_total = money(subtotal - discount_total)
    cgst, sgst, igst, other_tax = map(money, (cgst, sgst, igst, other_tax))
    total_tax = money(cgst + sgst + igst + other_tax)
    total = money(taxable_total + total_tax)
    return rows, dict(subtotal=subtotal, discount=discount_total, taxable_amount=taxable_total,
                      cgst=cgst, sgst=sgst, igst=igst, other_tax=other_tax, total_tax=total_tax,
                      total_amount=total)

def serialize(inv):
    return {"id": str(inv.id), "invoice_number": inv.invoice_number,
            "invoice_date": inv.invoice_date.isoformat(), "due_date": inv.due_date.isoformat() if inv.due_date else None,
            "currency": inv.currency, "seller_name": inv.seller_name, "seller_address": inv.seller_address,
            "seller_email": inv.seller_email, "seller_phone": inv.seller_phone, "seller_tax_id": inv.seller_tax_id,
            "seller_gstin": inv.seller_gstin, "seller_country": inv.seller_country,
            "seller_state_code": inv.seller_state_code, "customer_name": inv.customer_name,
            "customer_address": inv.customer_address, "customer_email": inv.customer_email,
            "customer_tax_id": inv.customer_tax_id, "customer_gstin": inv.customer_gstin,
            "customer_country": inv.customer_country, "customer_state_code": inv.customer_state_code,
            "tax_mode": inv.tax_mode, "tax_label": inv.tax_label, "subtotal": str(inv.subtotal),
            "discount": str(inv.discount), "taxable_amount": str(inv.taxable_amount),
            "cgst": str(inv.cgst), "sgst": str(inv.sgst), "igst": str(inv.igst),
            "other_tax": str(inv.other_tax), "total_tax": str(inv.total_tax), "total_amount": str(inv.total_amount),
            "notes": inv.notes, "created_at": inv.created_at.isoformat(),
            "line_items": [{"description": x.description, "quantity": str(x.quantity), "unit": x.unit,
                            "unit_price": str(x.unit_price), "discount": str(x.discount),
                            "tax_rate": str(x.tax_rate), "taxable_amount": str(x.taxable_amount),
                            "tax_amount": str(x.tax_amount), "line_total": str(x.line_total)}
                           for x in inv.line_items]}

def get_sales_invoice(ctx, iid):
    try: key = uuid.UUID(iid)
    except ValueError: raise HTTPException(404, "Sales invoice not found")
    inv = ctx.db.scalar(select(SalesInvoice).where(SalesInvoice.id == key,
        SalesInvoice.organization_id == ctx.org_id))
    if not inv: raise HTTPException(404, "Sales invoice not found")
    return inv

@router.post("", status_code=201)
def create_sales_invoice(body: SalesInvoiceCreate, ctx: Ctx = Depends(require("edit"))):
    rows, totals = calculate(body)
    number = body.invoice_number or f"INV-{body.invoice_date:%Y%m%d}-{uuid.uuid4().hex[:6].upper()}"
    inv = SalesInvoice(organization_id=ctx.org_id, invoice_number=number,
        invoice_date=body.invoice_date, due_date=body.due_date, currency=body.currency.upper(),
        seller_name=body.seller_name, seller_address=body.seller_address, seller_email=body.seller_email,
        seller_phone=body.seller_phone, seller_tax_id=body.seller_tax_id,
        seller_gstin=body.seller_gstin.upper() if body.seller_gstin else None,
        seller_country=body.seller_country.upper(), seller_state_code=body.seller_state_code,
        customer_name=body.customer_name, customer_address=body.customer_address,
        customer_email=body.customer_email, customer_tax_id=body.customer_tax_id,
        customer_gstin=body.customer_gstin.upper() if body.customer_gstin else None,
        customer_country=body.customer_country.upper(), customer_state_code=body.customer_state_code,
        tax_mode=body.tax_mode, tax_label=body.tax_label, notes=body.notes, **totals)
    ctx.db.add(inv)
    ctx.db.flush()
    for row in rows:
        ctx.db.add(SalesInvoiceLineItem(organization_id=ctx.org_id, invoice_id=inv.id, **row))
    audit(ctx, "sales_invoice.created", "sales_invoice", inv.id, {"invoice_number": number})
    try:
        ctx.db.commit()
    except IntegrityError:
        ctx.db.rollback()
        raise HTTPException(409, "Invoice number already exists in this workspace")
    return serialize(get_sales_invoice(ctx, str(inv.id)))

@router.get("")
def list_sales_invoices(ctx: Ctx = Depends(require("view")), q: str | None = Query(default=None, max_length=100)):
    stmt = select(SalesInvoice).where(SalesInvoice.organization_id == ctx.org_id).order_by(SalesInvoice.created_at.desc())
    items = ctx.db.scalars(stmt).all()
    if q:
        ql = q.lower()
        items = [x for x in items if ql in x.invoice_number.lower() or ql in x.customer_name.lower()]
    return {"items": [serialize(x) for x in items], "total": len(items)}

@router.get("/{iid}")
def sales_invoice_detail(iid: str, ctx: Ctx = Depends(require("view"))):
    return serialize(get_sales_invoice(ctx, iid))

def make_pdf(inv):
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=18*mm, leftMargin=18*mm,
                            topMargin=16*mm, bottomMargin=16*mm, title=f"Invoice {inv.invoice_number}")
    styles = getSampleStyleSheet()
    story = [Paragraph("INVOICE", styles["Title"]), Spacer(1, 5*mm),
             Paragraph(f"<b>{escape(inv.seller_name)}</b>", styles["Heading2"])]
    for line in (inv.seller_address, inv.seller_email, inv.seller_phone,
                 f"GSTIN: {inv.seller_gstin}" if inv.seller_gstin else None):
        if line: story.append(Paragraph(escape(line).replace("\\n", "<br/>"), styles["BodyText"]))
    story += [Spacer(1, 5*mm), Paragraph(f"<b>Bill To:</b> {escape(inv.customer_name)}", styles["Heading3"])]
    if inv.customer_address: story.append(Paragraph(escape(inv.customer_address).replace("\\n", "<br/>"), styles["BodyText"]))
    story += [Spacer(1, 4*mm), Paragraph(f"Invoice No: {escape(inv.invoice_number)} &nbsp;&nbsp; Date: {inv.invoice_date:%d %b %Y}", styles["BodyText"])]
    if inv.due_date: story.append(Paragraph(f"Due date: {inv.due_date:%d %b %Y}", styles["BodyText"]))
    data = [["Description", "Qty", "Unit price", "Tax %", "Amount"]]
    for li in inv.line_items:
        data.append([Paragraph(escape(li.description), styles["BodyText"]), str(li.quantity),
                     f"{inv.currency} {li.unit_price}", f"{li.tax_rate}%", f"{inv.currency} {li.line_total}"])
    table = Table(data, colWidths=[76*mm, 17*mm, 31*mm, 18*mm, 34*mm], repeatRows=1)
    table.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor("#27233d")),
        ("TEXTCOLOR",(0,0),(-1,0),colors.white),("GRID",(0,0),(-1,-1),0.4,colors.HexColor("#d7d4e2")),
        ("VALIGN",(0,0),(-1,-1),"TOP"),("ALIGN",(1,1),(-1,-1),"RIGHT"),
        ("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,colors.HexColor("#f6f5fa")]),
        ("LEFTPADDING",(0,0),(-1,-1),6),("RIGHTPADDING",(0,0),(-1,-1),6),
        ("TOPPADDING",(0,0),(-1,-1),7),("BOTTOMPADDING",(0,0),(-1,-1),7)]))
    story += [Spacer(1, 5*mm), table, Spacer(1, 5*mm)]
    tax_rows = [["Subtotal", f"{inv.currency} {inv.subtotal}"], ["Discount", f"-{inv.currency} {inv.discount}"],
                ["Taxable amount", f"{inv.currency} {inv.taxable_amount}"]]
    if inv.cgst: tax_rows.append(["CGST", f"{inv.currency} {inv.cgst}"])
    if inv.sgst: tax_rows.append(["SGST", f"{inv.currency} {inv.sgst}"])
    if inv.igst: tax_rows.append(["IGST", f"{inv.currency} {inv.igst}"])
    if inv.other_tax: tax_rows.append([inv.tax_label or "Tax", f"{inv.currency} {inv.other_tax}"])
    tax_rows += [["Total tax", f"{inv.currency} {inv.total_tax}"], ["Grand total", f"{inv.currency} {inv.total_amount}"]]
    totals = Table(tax_rows, colWidths=[120*mm, 56*mm], hAlign="RIGHT")
    totals.setStyle(TableStyle([("ALIGN",(1,0),(1,-1),"RIGHT"),("FONTNAME",(0,-1),(-1,-1),"Helvetica-Bold"),
        ("LINEABOVE",(0,-1),(-1,-1),1,colors.HexColor("#27233d")),("TOPPADDING",(0,0),(-1,-1),5),
        ("BOTTOMPADDING",(0,0),(-1,-1),5)]))
    story.append(totals)
    if inv.notes: story += [Spacer(1, 5*mm), Paragraph(f"<b>Notes:</b> {escape(inv.notes)}", styles["BodyText"])]
    doc.build(story)
    buffer.seek(0)
    return buffer

@router.get("/{iid}/pdf")
def sales_invoice_pdf(iid: str, ctx: Ctx = Depends(require("view"))):
    inv = get_sales_invoice(ctx, iid)
    pdf = make_pdf(inv)
    safe_number = "".join(c for c in inv.invoice_number if c.isalnum() or c in "-_")[:80] or "invoice"
    return StreamingResponse(pdf, media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{safe_number}.pdf"'})
