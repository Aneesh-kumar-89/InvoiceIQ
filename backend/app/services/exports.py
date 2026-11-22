"""CSV / XLSX export. Money is written as exact Decimal strings in CSV and numeric cells in XLSX."""
import csv
import io
from decimal import Decimal

from openpyxl import Workbook

from ..domain.parsing import to_decimal

COLUMNS = ["invoice_number", "invoice_date", "due_date", "supplier_name", "currency", "category",
           "subtotal", "total_tax", "total_amount", "amount_payable", "status"]
MONEY = {"subtotal", "total_tax", "total_amount", "amount_payable"}
_FORMULA_CHARS = ("=", "+", "-", "@", "\t", "\r")


def _safe(v):
    """Neutralize spreadsheet formula injection from untrusted invoice text."""
    if isinstance(v, str) and v.startswith(_FORMULA_CHARS):
        return "'" + v
    return v


def to_csv(rows: list) -> bytes:
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(COLUMNS)
    for r in rows:
        w.writerow([format(to_decimal(r.get(c)), "f") if c in MONEY and to_decimal(r.get(c)) is not None
                    else _safe("" if r.get(c) is None else r.get(c)) for c in COLUMNS])
    return buf.getvalue().encode("utf-8-sig")


def summary(rows: list) -> dict:
    """Totals per currency; currencies are never added together."""
    out = {}
    for r in rows:
        cur = r.get("currency") or "UNKNOWN"
        s = out.setdefault(cur, {"count": 0, "total_amount": Decimal("0"), "total_tax": Decimal("0")})
        s["count"] += 1
        s["total_amount"] += to_decimal(r.get("total_amount")) or Decimal("0")
        s["total_tax"] += to_decimal(r.get("total_tax")) or Decimal("0")
    return out


def to_xlsx(rows: list) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "Invoices"
    ws.append(COLUMNS)
    for r in rows:
        line = []
        for c in COLUMNS:
            d = to_decimal(r.get(c)) if c in MONEY else None
            line.append(float(d) if d is not None else _safe("" if r.get(c) is None else r.get(c)))
        ws.append(line)
        for i, c in enumerate(COLUMNS, 1):
            if c in MONEY:
                ws.cell(row=ws.max_row, column=i).number_format = "#,##0.00"
    s = wb.create_sheet("Summary")
    s.append(["Currency", "Invoice count", "Total amount", "Total tax"])
    for cur, v in sorted(summary(rows).items()):
        s.append([cur, v["count"], float(v["total_amount"]), float(v["total_tax"])])
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()
