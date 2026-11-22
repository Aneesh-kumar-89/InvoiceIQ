"""API integration tests (SQLite file DB). NOT EXECUTED in the authoring environment (FastAPI/SQLAlchemy not
installable there). Run with:  pip install -r requirements-dev.txt && pytest tests/test_api.py
They skip automatically if FastAPI is missing."""
import os
import tempfile
import unittest

try:
    import fastapi, sqlalchemy, httpx  # noqa
    HAVE = True
except ImportError:
    HAVE = False

if HAVE:
    TMP = tempfile.mkdtemp()
    # Set TEST_DATABASE_URL=postgresql+psycopg://... to run the same tests against PostgreSQL.
    os.environ.update(DATABASE_URL=os.environ.get("TEST_DATABASE_URL", f"sqlite:///{TMP}/t.db"), JWT_SECRET="s" * 48, STORAGE_DIR=f"{TMP}/files",
                      AI_PROVIDER="none", ALLOW_MOCK_EXTRACTION="true")
    from fastapi.testclient import TestClient
    from app.core.db import get_engine
    from app.main import app
    from app.models.db import Base
    from tests.test_ocr import make_invoice_png


@unittest.skipUnless(HAVE, "fastapi/sqlalchemy/httpx not installed")
class Api(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        Base.metadata.drop_all(get_engine())   # clean slate (matters on a persistent PostgreSQL)
        Base.metadata.create_all(get_engine())
        cls.c = TestClient(app)

    def signup(self, email):
        r = self.c.post("/api/auth/register", json={"email": email, "password": "Str0ngPassw0rd!"})
        self.assertEqual(r.status_code, 201, r.text)
        h = {"Authorization": "Bearer " + r.json()["access_token"]}
        o = self.c.post("/api/organizations", json={"name": email + " Co"}, headers=h).json()
        h["X-Organization-Id"] = o["id"]
        return h

    def test_register_login_me_logout(self):
        h = self.signup("a1@example.com")
        self.assertEqual(self.c.get("/api/auth/me", headers=h).json()["email"], "a1@example.com")
        self.assertEqual(self.c.post("/api/auth/login", json={"email": "a1@example.com", "password": "bad"}).status_code, 401)
        self.assertEqual(self.c.post("/api/auth/login", json={"email": "a1@example.com", "password": "Str0ngPassw0rd!"}).status_code, 200)
        self.assertEqual(self.c.post("/api/auth/logout", headers=h).status_code, 204)
        self.assertEqual(self.c.get("/api/auth/me", headers=h).status_code, 401)   # token revoked

    def test_weak_password_and_duplicate_email(self):
        self.assertEqual(self.c.post("/api/auth/register", json={"email": "w@example.com", "password": "weakweakweak"}).status_code, 422)
        self.signup("dup@example.com")
        self.assertEqual(self.c.post("/api/auth/register", json={"email": "dup@example.com", "password": "Str0ngPassw0rd!"}).status_code, 409)

    def test_requires_auth(self):
        self.assertEqual(self.c.get("/api/invoices").status_code, 401)

    def test_org_isolation(self):
        a, b = self.signup("iso_a@example.com"), self.signup("iso_b@example.com")
        up = self.c.post("/api/invoices/upload", files=[("files", ("x.png", make_invoice_png(), "image/png"))], headers=a)
        self.assertEqual(up.status_code, 201, up.text)
        iid = up.json()["results"][0]["invoice_id"]
        for path in (f"/api/invoices/{iid}", f"/api/invoices/{iid}/document", f"/api/invoices/{iid}/validation"):
            self.assertEqual(self.c.get(path, headers=b).status_code, 404, path)
        self.assertEqual(self.c.post(f"/api/invoices/{iid}/approve", json={}, headers=b).status_code, 404)
        self.assertEqual(self.c.get("/api/invoices", headers=b).json()["total"], 0)
        self.assertEqual(self.c.get("/api/analytics/overview", headers=b).json()["total_invoices"], 0)
        # b cannot act inside a's workspace by passing a's org id
        h = dict(b, **{"X-Organization-Id": a["X-Organization-Id"]})
        self.assertEqual(self.c.get("/api/invoices", headers=h).status_code, 404)
        self.assertEqual(self.c.get("/api/exports/invoices/csv", headers=h).status_code, 404)

    def test_invalid_upload_rejected_by_content(self):
        h = self.signup("bad@example.com")
        r = self.c.post("/api/invoices/upload", files=[("files", ("evil.pdf", b"MZ\x90 not a pdf", "application/pdf"))], headers=h)
        self.assertFalse(r.json()["results"][0]["ok"])

    def test_upload_process_edit_approve_export(self):
        h = self.signup("flow@example.com")
        png = make_invoice_png()
        r = self.c.post("/api/invoices/upload", files=[("files", ("inv.png", png, "image/png"))], headers=h).json()
        iid = r["results"][0]["invoice_id"]
        d = self.c.get(f"/api/invoices/{iid}", headers=h).json()
        self.assertEqual(d["status"], "pending_review")           # never auto-approved
        self.assertFalse(d["extraction"]["simulated"])             # real uploads use local parsing, never mock values
        self.assertEqual(d["extraction"]["provider"], "local_rules")
        again = self.c.post("/api/invoices/upload", files=[("files", ("inv2.png", png, "image/png"))], headers=h).json()
        self.assertFalse(again["results"][0]["ok"])                # same file hash
        self.assertEqual(self.c.get("/api/exports/invoices/csv", headers=h).text.count("\n"), 1)  # header only: nothing approved
        e = self.c.put(f"/api/invoices/{iid}", json={"total_amount": "1180.00", "bogus": 1}, headers=h)
        self.assertEqual(e.status_code, 422)                       # unknown fields rejected
        e = self.c.put(f"/api/invoices/{iid}", json={"total_amount": "1180.00"}, headers=h)
        self.assertEqual(e.status_code, 200, e.text)
        ap = self.c.post(f"/api/invoices/{iid}/approve", json={"acknowledge_warnings": True}, headers=h)
        self.assertEqual(ap.status_code, 200, ap.text)
        self.assertEqual(self.c.put(f"/api/invoices/{iid}", json={"notes": "x"}, headers=h).status_code, 409)
        self.assertIn("1180.00", self.c.get("/api/exports/invoices/csv", headers=h).text)
        self.assertEqual(self.c.get("/api/exports/invoices/xlsx", headers=h).status_code, 200)

    def test_viewer_cannot_upload_or_approve(self):
        owner = self.signup("own@example.com")
        v = self.signup("viewer@example.com")
        tok = self.c.post("/api/team/invitations", json={"email": "viewer@example.com", "role": "viewer"}, headers=owner).json()["invitation_token"]
        self.assertEqual(self.c.post("/api/team/invitations/accept", json={"token": tok}, headers=v).status_code, 200)
        vh = dict(v, **{"X-Organization-Id": owner["X-Organization-Id"]})
        self.assertEqual(self.c.get("/api/invoices", headers=vh).status_code, 200)
        r = self.c.post("/api/invoices/upload", files=[("files", ("x.png", b"\x89PNG\r\n\x1a\n", "image/png"))], headers=vh)
        self.assertEqual(r.status_code, 403)


if __name__ == "__main__":
    unittest.main()
