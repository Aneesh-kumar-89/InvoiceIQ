"""Regression tests for the two defects found in review.

Bug A: extraction emitted `supplier_contact` but the Invoice model lacked it -> AttributeError in _flat().
       These tests parse the source with `ast` (no SQLAlchemy needed) so they run anywhere and fail if any
       extraction field is missing from the model, update schema, serializer, or if the migration chain breaks.
Bug B: naive datetimes (SQLite) were compared with aware UTC datetimes -> TypeError in invitation accept.
"""
import ast
import os
import re
import unittest
from datetime import datetime, timedelta, timezone

from app.core.timeutil import as_utc, is_expired
from app.services import extraction as ex

ROOT = os.path.join(os.path.dirname(__file__), "..")


def _read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as fh:
        return fh.read()


def _tree(rel):
    return ast.parse(_read(rel))


def _class_fields(rel, cls):
    for n in ast.walk(_tree(rel)):
        if isinstance(n, ast.ClassDef) and n.name == cls:
            return {s.target.id for s in n.body if isinstance(s, ast.AnnAssign)}
    raise AssertionError(f"{cls} not found in {rel}")


def _list_literal(rel, name):
    for n in ast.walk(_tree(rel)):
        if isinstance(n, ast.Assign) and any(getattr(t, "id", None) == name for t in n.targets):
            return {e.value for e in n.value.elts}
    raise AssertionError(f"{name} not found in {rel}")


EXTRACTED = set(ex.TEXT_FIELDS + ex.DATE_FIELDS + ex.MONEY_FIELDS + ["currency"])


class BugA_SupplierContact(unittest.TestCase):
    def test_supplier_contact_is_part_of_extraction_schema(self):
        self.assertIn("supplier_contact", EXTRACTED)
        self.assertEqual(ex.normalize_extraction({"supplier_contact": " 040-123 "})["supplier_contact"], "040-123")

    def test_every_extracted_field_exists_on_invoice_model(self):
        missing = EXTRACTED - _class_fields("app/models/db.py", "Invoice")
        self.assertEqual(missing, set(), f"Invoice model lacks columns for: {missing}")

    def test_every_extracted_field_is_editable_via_update_schema(self):
        missing = EXTRACTED - _class_fields("app/api/schemas.py", "InvoiceUpdate")
        self.assertEqual(missing, set(), f"InvoiceUpdate lacks: {missing}")

    def test_every_extracted_field_is_serialized(self):
        missing = EXTRACTED - _list_literal("app/api/invoices.py", "FIELDS")
        self.assertEqual(missing, set(), f"serialize() FIELDS lacks: {missing}")

    def test_migration_chain_adds_column_idempotently(self):
        src = _read("alembic/versions/0002_invoice_supplier_contact.py")
        self.assertRegex(src, r'down_revision\s*=\s*"0001"')
        self.assertIn("add_column", src)
        self.assertIn("nullable=True", src)          # existing rows must upgrade without a default
        self.assertIn("_has_column()", src)          # safe whether or not 0001 already created it

    def test_check_would_detect_the_original_bug(self):
        """Meta-test: prove the field-set comparison fails when a column is absent."""
        model_fields = _class_fields("app/models/db.py", "Invoice") - {"supplier_contact"}
        self.assertIn("supplier_contact", EXTRACTED - model_fields)


class BugB_NaiveDatetime(unittest.TestCase):
    now = datetime(2025, 6, 1, 12, 0, tzinfo=timezone.utc)

    def test_naive_future_is_not_expired_and_does_not_raise(self):
        self.assertFalse(is_expired(datetime(2025, 6, 2, 12, 0), now=self.now))        # naive
        self.assertFalse(is_expired(datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(days=1)))             # naive vs real clock

    def test_naive_past_is_expired(self):
        self.assertTrue(is_expired(datetime(2025, 5, 31, 12, 0), now=self.now))

    def test_aware_values_and_other_offsets(self):
        self.assertFalse(is_expired(datetime(2025, 6, 2, tzinfo=timezone.utc), now=self.now))
        self.assertTrue(is_expired(datetime(2025, 5, 1, tzinfo=timezone.utc), now=self.now))
        ist = timezone(timedelta(hours=5, minutes=30))
        self.assertTrue(is_expired(datetime(2025, 6, 1, 17, 0, tzinfo=ist), now=self.now))   # 11:30 UTC < 12:00
        self.assertFalse(is_expired(datetime(2025, 6, 1, 18, 0, tzinfo=ist), now=self.now))  # 12:30 UTC

    def test_missing_expiry_counts_as_expired(self):
        self.assertTrue(is_expired(None))

    def test_as_utc_returns_aware(self):
        self.assertIsNotNone(as_utc(datetime(2025, 1, 1)).tzinfo)

    def test_unsafe_comparison_is_gone_from_routes(self):
        """The raw `< datetime.now(timezone.utc)` on DB values must not reappear."""
        for rel in ("app/api/orgs.py", "app/api/auth.py"):
            src = _read(rel)
            self.assertIsNone(re.search(r"expires_at\s*<\s*datetime\.now", src), rel)
            self.assertIn("is_expired(", src, rel)


if __name__ == "__main__":
    unittest.main()
