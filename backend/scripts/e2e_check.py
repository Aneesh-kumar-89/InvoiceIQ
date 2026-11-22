#!/usr/bin/env python3
"""End-to-end check against a RUNNING API (stdlib only).

    python scripts/e2e_check.py --base http://localhost:8000

Uses synthetic invoices. Reports whether extraction was real AI or SIMULATED, and never counts simulated
extraction as proof that AI extraction works. Exit code 0 only if every step passed.
"""
import argparse, json, sys, time, urllib.error, urllib.request, uuid


def make_pdf(lines, title="Synthetic invoice") -> bytes:
    """Minimal valid single-page PDF with a real text layer (Helvetica)."""
    def esc(t): return t.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    content = "BT /F1 12 Tf 50 780 Td 16 TL\n" + "\n".join(f"({esc(l)}) Tj T*" for l in lines) + "\nET"
    objs = ["<< /Type /Catalog /Pages 2 0 R >>", "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
            "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R "
            "/Resources << /Font << /F1 5 0 R >> >> >>",
            f"<< /Length {len(content.encode())} >>\nstream\n{content}\nendstream",
            "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    out, offs = b"%PDF-1.4\n", []
    for i, o in enumerate(objs, 1):
        offs.append(len(out)); out += f"{i} 0 obj\n{o}\nendobj\n".encode()
    xref = len(out)
    out += f"xref\n0 {len(objs)+1}\n0000000000 65535 f \n".encode()
    out += "".join(f"{o:010d} 00000 n \n" for o in offs).encode()
    out += f"trailer\n<< /Size {len(objs)+1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    return out


def sample_invoice_pdf(number="SYN-2025-001") -> bytes:
    return make_pdf(["TAX INVOICE", f"Invoice No: {number}", "Invoice Date: 15/01/2025",
                     "Supplier: Synthetic Traders Pvt Ltd", "Bill To: Example Customer Co",
                     "Item: Widget  Qty 10  Rate 100.00  Amount 1000.00", "Subtotal: 1000.00",
                     "CGST 9%: 90.00", "SGST 9%: 90.00", "Total Amount: 1180.00"])


def multipart(fields_files):
    b = "----iq" + uuid.uuid4().hex
    body = b""
    for name, fn, ct, data in fields_files:
        body += (f'--{b}\r\nContent-Disposition: form-data; name="{name}"; filename="{fn}"\r\n'
                 f"Content-Type: {ct}\r\n\r\n").encode() + data + b"\r\n"
    return body + f"--{b}--\r\n".encode(), f"multipart/form-data; boundary={b}"


class Client:
    def __init__(self, base): self.base, self.token, self.org = base.rstrip("/"), None, None

    def call(self, method, path, json_body=None, raw=None, ctype=None, org=True, token=True):
        h = {}
        if self.token and token: h["Authorization"] = "Bearer " + self.token
        if self.org and org: h["X-Organization-Id"] = self.org
        data = raw
        if json_body is not None: data, h["Content-Type"] = json.dumps(json_body).encode(), "application/json"
        if ctype: h["Content-Type"] = ctype
        req = urllib.request.Request(self.base + path, data=data, method=method, headers=h)
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                body = r.read()
                return r.status, (json.loads(body) if "json" in r.headers.get("content-type", "") and body else body)
        except urllib.error.HTTPError as e:
            body = e.read()
            try: return e.code, json.loads(body)
            except Exception: return e.code, body


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--base", default="http://localhost:8000"); a = ap.parse_args()
    results, ctx = [], {}

    def step(name, ok, detail=""):
        results.append((name, bool(ok), detail)); print(("PASS " if ok else "FAIL ") + name + (f"  [{detail}]" if detail else ""))
        return ok

    c = Client(a.base); pw = "E2e-Passw0rd-" + uuid.uuid4().hex[:6]; email = f"e2e_{uuid.uuid4().hex[:8]}@example.com"
    s, h = c.call("GET", "/api/health", token=False, org=False)
    if not step("health", s == 200, str(h)[:120]): return 1
    s, r = c.call("POST", "/api/auth/register", {"email": email, "password": pw}, token=False, org=False)
    step("register", s == 201); c.token = r.get("access_token") if s == 201 else None
    s, r = c.call("POST", "/api/auth/login", {"email": email, "password": pw}, token=False, org=False)
    step("login", s == 200); c.token = r.get("access_token") if s == 200 else c.token
    step("login rejects bad password", c.call("POST", "/api/auth/login", {"email": email, "password": "nope"}, token=False, org=False)[0] == 401)
    s, r = c.call("POST", "/api/organizations", {"name": "E2E Co", "country": "IN", "currency": "INR"}, org=False)
    step("create workspace", s == 201); c.org = r.get("id") if s == 201 else None
    s, r = c.call("GET", "/api/auth/me", org=False); step("current user", s == 200 and r.get("email") == email)

    body, ct = multipart([("files", "synthetic1.pdf", "application/pdf", sample_invoice_pdf())])
    s, r = c.call("POST", "/api/invoices/upload", raw=body, ctype=ct)
    ok = s == 201 and r["results"][0]["ok"]; step("upload PDF", ok, str(r)[:160] if not ok else "")
    if not ok: return summary(results)
    iid = r["results"][0]["invoice_id"]; ctx["ai_warning"] = r.get("ai_warning")
    st = None
    for _ in range(240):
        s, p = c.call("GET", f"/api/invoices/{iid}/processing-status"); st = p.get("invoice_status")
        if st in ("pending_review", "failed"): break
        time.sleep(1)
    step("processing finished", st == "pending_review", f"status={st} {p.get('error') or ''}")
    s, d = c.call("GET", f"/api/invoices/{iid}")
    ext = (d or {}).get("extraction") or {}
    simulated = ext.get("simulated", None)
    step("extraction recorded", s == 200 and bool(ext), f"provider={ext.get('provider')}")
    print("     >>> EXTRACTION IS " + ("SIMULATED (not real AI)" if simulated else "REAL AI PROVIDER" if simulated is False else "UNKNOWN"))
    step("not auto-approved", d.get("status") == "pending_review")
    s, v = c.call("GET", f"/api/invoices/{iid}/validation"); step("validation available", s == 200 and "issues" in v)

    s, e = c.call("PUT", f"/api/invoices/{iid}", {"invoice_number": "SYN-2025-001", "supplier_name": "Synthetic Traders Pvt Ltd",
                  "supplier_contact": "accounts@synthetic.example", "invoice_date": "15/01/2025", "currency": "INR",
                  "subtotal": "1000.00", "taxable_amount": "1000.00", "cgst": "90.00", "sgst": "90.00",
                  "total_tax": "180.00", "total_amount": "1180.00", "amount_payable": "1180.00"})
    step("edit invoice (incl. supplier_contact)", s == 200 and e.get("supplier_contact") == "accounts@synthetic.example", str(e)[:150] if s != 200 else "")
    step("reject unknown field", c.call("PUT", f"/api/invoices/{iid}", {"bogus": 1})[0] == 422)

    body, ct = multipart([("files", "synthetic1_copy.pdf", "application/pdf", sample_invoice_pdf())])
    s, r = c.call("POST", "/api/invoices/upload", raw=body, ctype=ct)
    step("identical file rejected by hash", s == 201 and not r["results"][0]["ok"])
    body, ct = multipart([("files", "evil.pdf", "application/pdf", b"MZ\x90\x00 not a pdf")])
    s, r = c.call("POST", "/api/invoices/upload", raw=body, ctype=ct)
    step("non-PDF content rejected", s == 201 and not r["results"][0]["ok"])

    body, ct = multipart([("files", "synthetic2.pdf", "application/pdf", sample_invoice_pdf("SYN-2025-001 "))])
    s, r = c.call("POST", "/api/invoices/upload", raw=body, ctype=ct)
    if s == 201 and r["results"][0]["ok"]:
        iid2 = r["results"][0]["invoice_id"]
        for _ in range(240):
            if c.call("GET", f"/api/invoices/{iid2}/processing-status")[1].get("invoice_status") in ("pending_review", "failed"): break
            time.sleep(1)
        c.call("PUT", f"/api/invoices/{iid2}", {"invoice_number": "SYN-2025-001", "supplier_name": "Synthetic Traders Pvt Ltd",
               "total_amount": "1180.00", "currency": "INR"})
        d2 = c.call("GET", f"/api/invoices/{iid2}")[1]
        step("possible duplicate flagged (never auto-deleted)", d2.get("has_duplicate_warning") is True and d2.get("status") != "deleted")
    else: step("second invoice upload", False, str(r)[:120])

    s, r = c.call("POST", f"/api/invoices/{iid}/approve", {"acknowledge_warnings": True})
    step("approve", s == 200 and r.get("status") == "approved", str(r)[:120] if s != 200 else "")
    step("approved invoice locked", c.call("PUT", f"/api/invoices/{iid}", {"notes": "x"})[0] == 409)
    s, csvb = c.call("GET", "/api/exports/invoices/csv")
    step("CSV export has approved invoice", s == 200 and b"SYN-2025-001" in csvb and b"1180.00" in csvb)
    s, xl = c.call("GET", "/api/exports/invoices/xlsx"); step("Excel export", s == 200 and xl[:2] == b"PK")
    s, o = c.call("GET", "/api/analytics/overview"); step("analytics overview", s == 200 and o.get("total_invoices", 0) >= 1)
    step("suppliers listed", c.call("GET", "/api/suppliers")[0] == 200)

    # isolation + auth
    other = Client(a.base); oe = f"e2e_{uuid.uuid4().hex[:8]}@example.com"
    other.token = other.call("POST", "/api/auth/register", {"email": oe, "password": pw}, token=False, org=False)[1]["access_token"]
    other.org = other.call("POST", "/api/organizations", {"name": "Other Co"}, org=False)[1]["id"]
    step("isolation: other org cannot read invoice", other.call("GET", f"/api/invoices/{iid}")[0] == 404)
    step("isolation: other org cannot read document", other.call("GET", f"/api/invoices/{iid}/document")[0] == 404)
    step("isolation: other org list empty", other.call("GET", "/api/invoices")[1].get("total") == 0)
    step("isolation: other org export empty", other.call("GET", "/api/exports/invoices/csv")[1].count(b"\n") == 1)
    step("isolation: other org analytics empty", other.call("GET", "/api/analytics/overview")[1].get("total_invoices") == 0)
    other.org = c.org
    step("isolation: cannot use another org id", other.call("GET", "/api/invoices")[0] == 404)
    step("unauthenticated request rejected", c.call("GET", "/api/invoices", token=False)[0] == 401)
    c.call("POST", "/api/auth/logout", org=False)
    step("token revoked after logout", c.call("GET", "/api/auth/me", org=False)[0] == 401)
    return summary(results)


def summary(results):
    bad = [r for r in results if not r[1]]
    print(f"\n{len(results) - len(bad)}/{len(results)} steps passed"); return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
