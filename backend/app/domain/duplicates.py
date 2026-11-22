"""Potential-duplicate detection. Only produces warnings; never deletes or merges anything."""
import re
from difflib import SequenceMatcher
from typing import Iterable

from .parsing import parse_date, to_decimal

_SUFFIXES = {"pvt", "ltd", "limited", "private", "llp", "inc", "llc", "corp", "corporation",
             "co", "gmbh", "plc", "the"}


def norm_invoice_number(n) -> str:
    s = re.sub(r"[^A-Z0-9]", "", str(n or "").upper())
    s = re.sub(r"(?<=[A-Z])0+(?=\d)", "", s)   # INV-0001 == INV-001 == INV1
    return s.lstrip("0") or s


def norm_supplier(name) -> str:
    words = re.sub(r"[^a-z0-9 ]", " ", str(name or "").lower()).split()
    return " ".join(w for w in words if w not in _SUFFIXES)


def _ratio(a: str, b: str) -> float:
    return SequenceMatcher(None, a, b).ratio() if a and b else 0.0


def find_duplicates(candidate: dict, existing: Iterable[dict], fuzzy_threshold: float = 0.85) -> list:
    """Keys: id, file_hash, supplier_name, invoice_number, invoice_date, total_amount, currency."""
    c_no = norm_invoice_number(candidate.get("invoice_number"))
    c_sup = norm_supplier(candidate.get("supplier_name"))
    c_amt, c_dt = to_decimal(candidate.get("total_amount")), parse_date(candidate.get("invoice_date"))
    c_cur = (candidate.get("currency") or "").upper()
    results = []
    for e in existing:
        if e.get("id") == candidate.get("id"):
            continue
        reasons, level = [], None
        if candidate.get("file_hash") and candidate["file_hash"] == e.get("file_hash"):
            reasons.append("Identical file content (same hash)")
            level = "exact"
        e_no, e_sup = norm_invoice_number(e.get("invoice_number")), norm_supplier(e.get("supplier_name"))
        same_sup = (1.0 if c_sup and c_sup == e_sup else _ratio(c_sup, e_sup)) >= 0.88
        e_amt, e_dt = to_decimal(e.get("total_amount")), parse_date(e.get("invoice_date"))
        same_amt = c_amt is not None and e_amt is not None and c_amt == e_amt
        same_cur = not c_cur or not e.get("currency") or c_cur == e["currency"].upper()
        same_no = bool(c_no) and c_no == e_no
        fuzzy_no = bool(c_no) and not same_no and _ratio(c_no, e_no) >= fuzzy_threshold

        if same_sup and same_no and same_cur:
            reasons.append("Same supplier and invoice number")
            if same_amt:
                reasons.append("Same amount")
            level = level or ("high" if same_amt else "medium")
        elif same_sup and fuzzy_no and same_amt and same_cur:
            reasons.append("Same supplier and amount; invoice number differs only slightly")
            level = level or "medium"
        elif same_sup and same_amt and same_cur and c_dt and c_dt == e_dt:
            reasons.append("Same supplier, amount and date with a different invoice number")
            level = level or "low"
        if level:
            score = {"exact": 1.0, "high": 0.95, "medium": 0.75, "low": 0.5}[level]
            results.append({"invoice_id": e.get("id"), "confidence": level, "score": score, "reasons": reasons})
    return sorted(results, key=lambda r: -r["score"])
