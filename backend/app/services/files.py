"""Upload validation by real content (magic bytes), hashing, safe storage names."""
import hashlib
import os
import re
import uuid
from dataclasses import dataclass

ALLOWED = {"pdf": "application/pdf", "jpeg": "image/jpeg", "png": "image/png"}


class UploadRejected(ValueError):
    pass


@dataclass
class SniffedFile:
    kind: str        # pdf | jpeg | png
    mime: str
    sha256: str
    size: int


def sniff_kind(head: bytes):
    if head.startswith(b"%PDF-"):
        return "pdf"
    if head.startswith(b"\xff\xd8\xff"):
        return "jpeg"
    if head.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    return None


def validate_upload(data: bytes, max_bytes: int) -> SniffedFile:
    """Trust content, not filename or declared MIME. Never executes the file."""
    if not data:
        raise UploadRejected("File is empty")
    if len(data) > max_bytes:
        raise UploadRejected(f"File exceeds the {max_bytes // (1024 * 1024)} MB limit")
    kind = sniff_kind(data[:16])
    if kind is None:
        raise UploadRejected("Unsupported file type. Upload a PDF, JPG or PNG")
    if kind == "pdf" and b"%%EOF" not in data[-2048:]:
        raise UploadRejected("PDF appears truncated or corrupt")
    return SniffedFile(kind, ALLOWED[kind], hashlib.sha256(data).hexdigest(), len(data))


def safe_display_name(name: str) -> str:
    base = os.path.basename(name or "invoice")
    return re.sub(r"[^A-Za-z0-9._ -]", "_", base)[:150] or "invoice"


def storage_path(root: str, org_id: str, kind: str) -> str:
    """Server-generated path; the user-supplied filename is never part of it."""
    ext = {"pdf": "pdf", "jpeg": "jpg", "png": "png"}[kind]
    d = os.path.join(root, str(org_id))
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, f"{uuid.uuid4().hex}.{ext}")
