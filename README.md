# InvoiceIQ AI

Invoice processing and accounts-payable automation: upload → OCR → AI extraction → validation →
duplicate detection → human review → approve → export.

## Status (read this first)

This codebase was authored in a sandbox with **no network, no PostgreSQL, no Docker, and without FastAPI,
SQLAlchemy, Pydantic, pytest, PyMuPDF or Node packages installed.** So the status is split honestly:

### Verified by execution (66 backend tests run: 59 pass, 7 skipped with reason "fastapi/sqlalchemy/httpx not installed")
`cd backend && python -m unittest discover -s tests -t .`
- Regression tests for sprint-2 bugs (supplier_contact column consistency; naive-vs-aware datetime expiry), mutation-checked: they fail when the fixes are reverted
- Password hashing (scrypt) and JWT creation/expiry/tampering
- Money and date parsing (Indian/European formats, ambiguous dates)
- GSTIN format + checksum (including a published sample GSTIN); generic tax-ID format rules
- Validation engine: required fields, dates, currency, line/subtotal/tax/total reconciliation, GST rules
  (CGST/SGST vs IGST, state-code consistency), non-India invoices not subjected to GST rules, no input mutation
- Duplicate detection: exact hash, formatting variants, fuzzy invoice numbers, different supplier/currency
- Upload validation by magic bytes, size limit, truncated PDF, filename sanitising
- Extraction: strict normalisation (unknown keys dropped, nulls kept), JSON recovery, retry/backoff,
  no retry on 401, prompt-injection framing, provider gating, labelled mock mode
- Tesseract OCR on a generated invoice PNG; corrupt image does not crash; missing PDF engine degrades gracefully
- CSV/XLSX export: exact decimals, formula-injection neutralised, per-currency summary

### Written but NOT executed (needs your environment)
- FastAPI app, routers, tenancy/RBAC dependencies, background processing pipeline
- SQLAlchemy models and the Alembic baseline (never run against PostgreSQL)
- `tests/test_api.py` (auth, org isolation, upload→process→approve→export, RBAC); skips if FastAPI missing
- React/TypeScript frontend (never compiled or rendered; no `node_modules`)
- Dockerfiles / docker-compose
- PyMuPDF PDF text extraction and PaddleOCR (code paths exist; only Tesseract was exercised)

Expect first-run fixes. Run the commands below and treat any failure as a bug to fix, not as proof of design.

## Sprint 3
See **VERIFICATION.md** for exact commands and the evidence table. Added six pages (Suppliers, Expenses, Reports, Analytics, Team, Settings), `scripts/e2e_check.py`, `scripts/verify_postgres.sh`, frontend API/helper tests. PostgreSQL, Vite build, Vitest and the live E2E run remain **unexecuted** in the authoring sandbox.

## Sprint 2 changes
- Bug A: `supplier_contact` added to model, update schema, serializer, review form; migration `0002` (idempotent, nullable) added.
- Bug B: `core/timeutil.is_expired` normalises to UTC; used for invitation accept and password-reset confirm (same defect).
- Still unexecuted: PostgreSQL/Alembic, FastAPI endpoints, frontend build/tests, end-to-end workflow (no network in the authoring sandbox).

## Run

```
cp .env.example .env        # set POSTGRES_PASSWORD, JWT_SECRET (32+ chars)
docker compose up --build   # web on :8080, API docs on api:8000/docs (internal)
```
Local dev: `pip install -r backend/requirements-dev.txt`, set `DATABASE_URL`/`JWT_SECRET`,
`alembic upgrade head`, `uvicorn app.main:app`; frontend: `cd frontend && npm install && npm run dev`.
Demo data (synthetic): `DEMO_PASSWORD=... python backend/scripts_seed_demo.py`.

## AI configuration
Default `AI_PROVIDER=none`: the app runs, OCR works, and the UI shows a warning. With
`ALLOW_MOCK_EXTRACTION=true`, a clearly labelled **SIMULATED** sample is filled in (never derived from the document).
External providers (`anthropic`, `openai`-compatible) require `AI_API_KEY`, `AI_MODEL` and
`AI_EXTERNAL_DISCLOSURE_ACK=true`; invoice text is then sent to that third party, so obtain customer authorization first.

## Checklist vs. the spec
| Area | State |
|---|---|
| Auth, JWT, roles, logout (token revocation) | written, unrun |
| Password reset / invitations | token flow written; **email delivery not implemented** (invite token returned to inviter) |
| Workspace + multi-tenancy | written, unrun (org id from membership, 404 on foreign org) |
| Upload, content sniffing, hash dedupe | sniffing/hash **tested**; endpoints unrun |
| OCR / PDF text | Tesseract **tested**; PyMuPDF/PaddleOCR unrun |
| AI extraction, retries, mock | **tested** (with fake HTTP; no real provider call made) |
| Validation, GSTIN, duplicates | **tested** |
| Review UI, dashboard, invoice list | written, unrun |
| Exports CSV/XLSX | builders **tested**; endpoints unrun |
| Analytics | basic overview/monthly/supplier APIs; dashboard shows counts + bar chart (no chart library, no date-range UI) |
| Pages | All nine navigation pages written; none rendered in a browser yet |
| Not built | table/line-item extraction from layout, Celery/Redis, S3 storage, billing/usage tracking, licensing docs, DB backup scripts, password-reset email, audit-log viewer |

## Known limitations / deviations
- Endpoints use the `X-Organization-Id` header (`/api/organizations/current`) instead of `/api/organizations/{id}`.
- Background work uses FastAPI `BackgroundTasks` (lost if the process restarts mid-job; reprocess from the UI/API).
- Rate limiting is in-memory (single process). Use Redis for multi-worker deployments.
- Alembic baseline uses `create_all`; generate real revisions with `--autogenerate` on PostgreSQL.
- GSTIN checks are format/checksum only, not government verification.
- Money is `Numeric(18,2)` in the DB; XLSX stores numbers as floats (exact for typical invoice magnitudes).


## Sprint 4 stabilization merge

This merged build combines Claude Sprint 3's pages, frontend helper/tests, PostgreSQL verification script, and end-to-end script with the following Sprint 4 fixes:

- Alembic explicitly adds the backend root to `sys.path`, fixing console-script/Docker import resolution.
- `/api/health` executes `SELECT 1` against the configured database and reports database readiness.
- Docker Compose publishes the API on `${API_PORT:-8000}`, health-checks the API, and waits for API readiness before starting the web container.
- Approved invoices can receive category-only updates through `PUT /api/invoices/{id}/category`; financial fields remain locked after approval.
- The app shell waits for authentication and workspace selection before rendering pages, provides mobile navigation links, and retains the workspace switcher.
- API tests retain `TEST_DATABASE_URL` support so the PostgreSQL verification script can run the suite against PostgreSQL.

See `SPRINT4_REPORT.md`, `SPRINT4_RUNBOOK.md`, and `VERIFICATION.md`. PostgreSQL, Docker, full npm/Vite/Vitest and browser checks remain unverified until executed on a machine with those dependencies.
