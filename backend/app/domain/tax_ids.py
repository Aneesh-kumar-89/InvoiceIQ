"""Tax identifier FORMAT checks. These do NOT verify registration with any tax authority."""
import re

_CHARS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
_GSTIN_RE = re.compile(r"^(\d{2})([A-Z]{5}\d{4}[A-Z])([1-9A-Z])Z([0-9A-Z])$")
_VALID_STATE_CODES = set(range(1, 39)) | {97, 99}


def gstin_checksum_char(first14: str) -> str:
    total = 0
    for i, ch in enumerate(first14):
        prod = _CHARS.index(ch) * (1 if i % 2 == 0 else 2)
        total += prod // 36 + prod % 36
    return _CHARS[(36 - total % 36) % 36]


def check_gstin(gstin) -> dict:
    """Return {'valid', 'reason', 'state_code'}. Format + checksum only, not government verification."""
    g = (gstin or "").strip().upper().replace(" ", "")
    m = _GSTIN_RE.match(g)
    if not m:
        return {"valid": False, "reason": "Does not match the 15-character GSTIN format", "state_code": None}
    if int(m.group(1)) not in _VALID_STATE_CODES:
        return {"valid": False, "reason": f"Unknown state code {m.group(1)}", "state_code": m.group(1)}
    if gstin_checksum_char(g[:14]) != g[14]:
        return {"valid": False, "reason": "Checksum character does not match", "state_code": m.group(1)}
    return {"valid": True, "reason": None, "state_code": m.group(1)}


# Configurable generic tax-id patterns for non-India countries (format checks only).
GENERIC_TAX_ID_PATTERNS = {
    "US": re.compile(r"^\d{2}-?\d{7}$"),
    "GB": re.compile(r"^(GB)?\d{9}(\d{3})?$"),
    "DE": re.compile(r"^DE\d{9}$"),
    "FR": re.compile(r"^FR[0-9A-Z]{2}\d{9}$"),
}


def check_generic_tax_id(country: str, value) -> dict:
    v = (value or "").strip().upper().replace(" ", "")
    pat = GENERIC_TAX_ID_PATTERNS.get((country or "").upper())
    if pat is None:
        return {"valid": None, "reason": "No format rule configured for this country"}
    ok = bool(pat.match(v))
    return {"valid": ok, "reason": None if ok else "Does not match expected format"}
