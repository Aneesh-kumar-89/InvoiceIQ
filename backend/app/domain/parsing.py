"""Pure parsing helpers: money and dates. No framework dependencies."""
import re
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from typing import Optional

_DATE_ISO = ["%Y-%m-%d", "%Y/%m/%d", "%d %b %Y", "%d %B %Y", "%b %d, %Y", "%B %d, %Y", "%d-%b-%Y"]
_DATE_DMY = ["%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y", "%d/%m/%y", "%d-%m-%y"]
_DATE_MDY = ["%m/%d/%Y", "%m-%d-%Y", "%m/%d/%y"]


def to_decimal(value) -> Optional[Decimal]:
    """Convert '₹1,23,456.50', '1.234,50', '(12.00)', 12 -> Decimal. Returns None if not parseable."""
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, Decimal):
        return value
    if isinstance(value, (int, float)):
        return Decimal(str(value))
    s = str(value).strip()
    if not s:
        return None
    neg = (s.startswith("(") and s.endswith(")")) or s.startswith("-")
    s = re.sub(r"[^0-9.,]", "", s)
    if not s or not re.search(r"\d", s):
        return None
    if "," in s and "." in s:
        dec = "," if s.rfind(",") > s.rfind(".") else "."
        thou = "." if dec == "," else ","
        s = s.replace(thou, "").replace(dec, ".")
    elif "," in s:
        parts = s.split(",")
        s = parts[0] + "." + parts[1] if len(parts) == 2 and 1 <= len(parts[1]) <= 2 else s.replace(",", "")
    elif s.count(".") > 1:
        return None
    try:
        d = Decimal(s)
    except InvalidOperation:
        return None
    return -d if neg else d


def parse_date(value, dayfirst: bool = True) -> Optional[date]:
    """Parse common invoice date formats. Ambiguous numeric dates follow `dayfirst`."""
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    s = str(value).strip()
    if not s:
        return None
    order = _DATE_ISO + (_DATE_DMY + _DATE_MDY if dayfirst else _DATE_MDY + _DATE_DMY)
    for fmt in order:
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    return None
