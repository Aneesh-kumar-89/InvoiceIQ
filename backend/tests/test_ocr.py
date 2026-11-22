import io, unittest
from PIL import Image, ImageDraw, ImageFont

from app.services.ocr import extract_document


def make_invoice_png(rotate=0):
    img = Image.new("RGB", (1200, 800), "white")
    d = ImageDraw.Draw(img)
    try:
        f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 36)
    except OSError:
        f = ImageFont.load_default()
    for i, line in enumerate(["TAX INVOICE", "Invoice No: INV-2025-001", "Acme Traders", "Total Amount: 1180.00"]):
        d.text((60, 60 + i * 80), line, fill="black", font=f)
    if rotate:
        img = img.rotate(rotate, expand=True, fillcolor="white")
    buf = io.BytesIO(); img.save(buf, "PNG")
    return buf.getvalue()


class OCR(unittest.TestCase):
    def test_png_ocr_reads_key_fields(self):
        doc = extract_document(make_invoice_png(), "png")
        self.assertEqual(doc.page_count, 1)
        self.assertIn("1180", doc.pages[0].text)
        self.assertIn("INV", doc.pages[0].text.upper())
        self.assertTrue(doc.pages[0].method.startswith("ocr-"))

    def test_garbage_image_does_not_crash(self):
        doc = extract_document(b"\x89PNG\r\n\x1a\nnot really an image", "png")
        self.assertTrue(doc.warnings)

    def test_pdf_without_engine_degrades_gracefully(self):
        doc = extract_document(b"%PDF-1.4\n%%EOF", "pdf")
        self.assertEqual(doc.page_count, 0)
        self.assertTrue(doc.warnings)


if __name__ == "__main__":
    unittest.main()
