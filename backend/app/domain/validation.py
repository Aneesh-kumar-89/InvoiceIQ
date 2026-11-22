"""Invoice validation engine. Operates on plain dicts with Decimal-compatible values.

Each issue: {code, severity: error|warning|info, kind: completeness|format|arithmetic|consistency,
             field, message}. Format checks are NOT official tax-authority verification.
Nothing here modifies the invoice: source values are never silently corrected.
"""
from datetime import date, timedelta
from decimal import Decimal
from typing import Optional

from .parsing import parse_date, to_decimal
from .tax_ids import check_generic_tax_id, check_gstin

SUPPORTED_CURRENCIES = {"INR", "USD", "EUR", "GBP"}
REQUIRED_FIELDS = ["invoice_number", "invoice_date", "supplier_name", "total_amount", "currency"]
ZERO = Decimal("0")


def _issue(code, severity, kind, field, message):
    return {"code": code, "severity": severity, "kind": kind, "field": field, "message": message}


def _d(obj, key) -> Optional[Decimal]:
    return to_decimal(obj.get(key))


def validate_invoice(inv: dict, country: str = "IN", tolerance: Decimal = Decimal("0.05"),
                     today: Optional[date] = None) -> list:
    issues = []
    today = today or date.today()
    add = issues.append

    for f in REQUIRED_FIELDS:
        if inv.get(f) in (None, "", []):
            add(_issue("MISSING_REQUIRED", "error", "completeness", f, f"Required field '{f}' is missing"))

    num = inv.get("invoice_number")
    if num and (len(str(num).strip()) < 2 or not any(c.isalnum() for c in str(num))):
        add(_issue("INVOICE_NUMBER_SUSPICIOUS", "warning", "format", "invoice_number",
                   "Invoice number looks too short or has no alphanumeric characters"))

    inv_date, due_date = parse_date(inv.get("invoice_date")), parse_date(inv.get("due_date"))
    if inv.get("invoice_date") and inv_date is None:
        add(_issue("DATE_UNPARSEABLE", "error", "format", "invoice_date", "Invoice date could not be read"))
    if inv.get("due_date") and due_date is None:
        add(_issue("DATE_UNPARSEABLE", "error", "format", "due_date", "Due date could not be read"))
    if inv_date and inv_date > today + timedelta(days=1):
        add(_issue("DATE_IN_FUTURE", "warning", "consistency", "invoice_date", "Invoice date is in the future"))
    if inv_date and due_date and due_date < inv_date:
        add(_issue("DUE_BEFORE_INVOICE", "error", "consistency", "due_date", "Due date is earlier than invoice date"))

    cur = (inv.get("currency") or "").upper()
    if cur and cur not in SUPPORTED_CURRENCIES:
        add(_issue("CURRENCY_UNSUPPORTED", "warning", "format", "currency",
                   f"Currency '{cur}' is not in the supported list {sorted(SUPPORTED_CURRENCIES)}"))

    items = inv.get("line_items") or []
    line_sum, line_sum_ok = ZERO, bool(items)
    for i, li in enumerate(items, 1):
        q, p, lt = _d(li, "quantity"), _d(li, "unit_price"), _d(li, "line_total")
        disc = _d(li, "discount") or ZERO
        if lt is None:
            line_sum_ok = False
            add(_issue("LINE_TOTAL_MISSING", "warning", "completeness", f"line_items[{i}].line_total",
                       f"Line {i}: total missing"))
            continue
        line_sum += lt
        if q is not None and p is not None:
            expected = q * p - disc
            if abs(expected - lt) > tolerance:
                add(_issue("LINE_MISMATCH", "warning", "arithmetic", f"line_items[{i}].line_total",
                           f"Line {i}: quantity x unit price - discount = {expected}, invoice shows {lt}"))

    subtotal, discount = _d(inv, "subtotal"), _d(inv, "discount") or ZERO
    taxable, total_tax, total = _d(inv, "taxable_amount"), _d(inv, "total_tax"), _d(inv, "total_amount")
    cgst, sgst, igst = (_d(inv, k) or ZERO for k in ("cgst", "sgst", "igst"))
    other = _d(inv, "other_taxes") or ZERO
    payable = _d(inv, "amount_payable")

    if subtotal is not None and line_sum_ok and abs(line_sum - subtotal) > tolerance * max(1, len(items)):
        add(_issue("SUBTOTAL_MISMATCH", "error", "arithmetic", "subtotal",
                   f"Sum of line totals is {line_sum}, subtotal shows {subtotal}"))
    if subtotal is not None and taxable is not None and abs(subtotal - discount - taxable) > tolerance:
        add(_issue("TAXABLE_MISMATCH", "error", "arithmetic", "taxable_amount",
                   f"Subtotal - discount = {subtotal - discount}, taxable amount shows {taxable}"))
    components = cgst + sgst + igst + other
    if total_tax is not None and components and abs(components - total_tax) > tolerance:
        add(_issue("TAX_COMPONENT_MISMATCH", "error", "arithmetic", "total_tax",
                   f"Tax components add to {components}, total tax shows {total_tax}"))
    base = taxable if taxable is not None else (subtotal - discount if subtotal is not None else None)
    tax_for_total = total_tax if total_tax is not None else (components if components else None)
    if total is not None and base is not None and tax_for_total is not None:
        diff = abs(base + tax_for_total - total)
        if diff > tolerance:
            sev = "warning" if diff < Decimal("1.00") else "error"  # small gaps are often round-off lines
            add(_issue("TOTAL_MISMATCH", sev, "arithmetic", "total_amount",
                       f"Taxable + tax = {base + tax_for_total}, invoice total shows {total}"))
    if total is not None and payable is not None and payable > total + tolerance:
        add(_issue("PAYABLE_EXCEEDS_TOTAL", "warning", "consistency", "amount_payable",
                   "Amount payable is higher than the invoice total"))
    if total is not None and total <= ZERO:
        add(_issue("TOTAL_NOT_POSITIVE", "warning", "consistency", "total_amount",
                   "Total is zero or negative (credit note?)"))

    issues.extend(_country_checks(inv, country, cgst, sgst, igst, tolerance))
    return issues


def _country_checks(inv, country, cgst, sgst, igst, tol) -> list:
    """Country modules live here, not in the universal logic above."""
    out = []
    if (country or "").upper() == "IN":
        states = {}
        for who in ("supplier", "customer"):
            g = inv.get(f"{who}_gstin")
            if not g:
                if who == "supplier":
                    out.append(_issue("GSTIN_MISSING", "warning", "completeness", "supplier_gstin",
                                      "Supplier GSTIN not found on invoice"))
                continue
            r = check_gstin(g)
            states[who] = r["state_code"]
            if not r["valid"]:
                out.append(_issue("GSTIN_FORMAT", "warning", "format", f"{who}_gstin",
                                  f"{who.title()} GSTIN failed format check: {r['reason']}. "
                                  "This is a format check only, not government verification."))
        if (cgst or sgst) and igst:
            out.append(_issue("GST_MIXED", "error", "consistency", "igst",
                              "Invoice shows both CGST/SGST and IGST; normally only one applies"))
        if cgst and sgst and abs(cgst - sgst) > tol:
            out.append(_issue("CGST_SGST_UNEQUAL", "warning", "arithmetic", "sgst",
                              f"CGST ({cgst}) and SGST ({sgst}) normally match"))
        s, c = states.get("supplier"), states.get("customer")
        if s and c:
            if s == c and igst and not (cgst or sgst):
                out.append(_issue("GST_TYPE_INTRA", "warning", "consistency", "igst",
                                  "Supplier and customer share a state code but IGST was charged"))
            if s != c and (cgst or sgst) and not igst:
                out.append(_issue("GST_TYPE_INTER", "warning", "consistency", "cgst",
                                  "Supplier and customer state codes differ but CGST/SGST was charged"))
    else:
        for who in ("supplier", "customer"):
            v = inv.get(f"{who}_tax_id")
            if v:
                r = check_generic_tax_id(country, v)
                if r["valid"] is False:
                    out.append(_issue("TAX_ID_FORMAT", "warning", "format", f"{who}_tax_id",
                                      f"{who.title()} tax ID: {r['reason']} (format check only)"))
    return out


def summarize(issues: list) -> dict:
    return {"errors": sum(i["severity"] == "error" for i in issues),
            "warnings": sum(i["severity"] == "warning" for i in issues),
            "passed": not any(i["severity"] == "error" for i in issues)}
