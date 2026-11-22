"""Tests for the offline parts of scripts/e2e_check.py (PDF generator + multipart builder)."""
import importlib.util, os, unittest
from app.services.files import validate_upload

spec = importlib.util.spec_from_file_location("e2e", os.path.join(os.path.dirname(__file__), "..", "scripts", "e2e_check.py"))
e2e = importlib.util.module_from_spec(spec); spec.loader.exec_module(e2e)


class E2ETools(unittest.TestCase):
    def test_pdf_passes_upload_validation(self):
        data = e2e.sample_invoice_pdf()
        self.assertEqual(validate_upload(data, 10 ** 6).kind, "pdf")

    def test_different_numbers_produce_different_hashes(self):
        a, b = e2e.sample_invoice_pdf("A-1"), e2e.sample_invoice_pdf("A-2")
        self.assertNotEqual(validate_upload(a, 10 ** 6).sha256, validate_upload(b, 10 ** 6).sha256)

    def test_pdf_escapes_parentheses(self):
        self.assertIn(b"\\(x\\)", e2e.make_pdf(["(x)"]))

    def test_multipart_shape(self):
        body, ct = e2e.multipart([("files", "a.pdf", "application/pdf", b"%PDF-")])
        self.assertTrue(ct.startswith("multipart/form-data; boundary="))
        self.assertIn(b'filename="a.pdf"', body)
        self.assertTrue(body.rstrip().endswith(b"--"))


if __name__ == "__main__":
    unittest.main()
