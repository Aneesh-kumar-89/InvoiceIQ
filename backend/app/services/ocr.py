"""Text extraction. PDF text layer via PyMuPDF; OCR via PaddleOCR, falling back to Tesseract.
Engines are imported lazily so the app still boots when one is missing."""
import io
from dataclasses import dataclass, field
from typing import List

MIN_TEXT_CHARS_PER_PAGE = 40


@dataclass
class PageText:
    page: int
    text: str
    method: str  # text-layer | ocr-paddle | ocr-tesseract


@dataclass
class ExtractedDocument:
    pages: List[PageText] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)

    @property
    def text(self) -> str:
        return "\n\n".join(f"[page {p.page}]\n{p.text}" for p in self.pages if p.text.strip())

    @property
    def page_count(self) -> int:
        return len(self.pages)


def preprocess_image(img):
    """Grayscale, EXIF-orient, upscale small images, boost contrast."""
    from PIL import ImageOps
    img = ImageOps.exif_transpose(img).convert("L")
    if max(img.size) < 1600:
        f = 1600 / max(img.size)
        img = img.resize((int(img.width * f), int(img.height * f)))
    return ImageOps.autocontrast(img)


def _auto_rotate(img):
    """Use Tesseract OSD to fix 90/180/270 rotation when available; no-op otherwise."""
    try:
        import pytesseract
        osd = pytesseract.image_to_osd(img, config="--psm 0")
        for line in osd.splitlines():
            if line.startswith("Rotate:"):
                deg = int(line.split(":")[1])
                return img.rotate(-deg, expand=True) if deg else img
    except Exception:
        pass
    return img


def ocr_image(img) -> tuple:
    """Return (text, method)."""
    img = _auto_rotate(preprocess_image(img))
    try:
        from paddleocr import PaddleOCR  # type: ignore
        global _paddle
        if "_paddle" not in globals():
            _paddle = PaddleOCR(use_angle_cls=True, lang="en", show_log=False)
        import numpy as np
        res = _paddle.ocr(np.array(img.convert("RGB")), cls=True)
        lines = [ln[1][0] for page in (res or []) for ln in (page or [])]
        return "\n".join(lines), "ocr-paddle"
    except ImportError:
        pass
    import pytesseract
    return pytesseract.image_to_string(img, config="--psm 6"), "ocr-tesseract"


def extract_document(data: bytes, kind: str) -> ExtractedDocument:
    doc = ExtractedDocument()
    from PIL import Image
    if kind in ("jpeg", "png"):
        try:
            text, method = ocr_image(Image.open(io.BytesIO(data)))
            doc.pages.append(PageText(1, text, method))
        except Exception as exc:  # never crash the pipeline
            doc.warnings.append(f"OCR failed: {type(exc).__name__}")
        return doc
    try:
        import fitz  # PyMuPDF
    except ImportError:
        doc.warnings.append("PyMuPDF is not installed; PDF extraction unavailable")
        return doc
    try:
        pdf = fitz.open(stream=data, filetype="pdf")
    except Exception as exc:
        doc.warnings.append(f"PDF could not be opened: {type(exc).__name__}")
        return doc
    for i, page in enumerate(pdf, 1):
        text = page.get_text("text") or ""
        if len(text.strip()) >= MIN_TEXT_CHARS_PER_PAGE:
            doc.pages.append(PageText(i, text, "text-layer"))
            continue
        try:  # scanned page: render and OCR
            pix = page.get_pixmap(dpi=200)
            ocr_text, method = ocr_image(Image.open(io.BytesIO(pix.tobytes("png"))))
            doc.pages.append(PageText(i, ocr_text, method))
        except Exception as exc:
            doc.pages.append(PageText(i, text, "text-layer"))
            doc.warnings.append(f"Page {i}: OCR failed ({type(exc).__name__})")
    return doc
