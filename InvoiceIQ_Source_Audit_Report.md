# InvoiceIQ AI — Source Audit Report

**Audit scope:** Latest uploaded `InvoiceIQ_AI_Sprint4_Merged(1).zip`  
**Approach:** Read-only inspection and execution against an isolated SQLite database. No source files in the extracted project were changed intentionally. No Docker or PostgreSQL environment was available.

## Executive assessment

The source package is a coherent prototype with a meaningful invoice workflow. In this audit environment, the backend test suite passed and a clean SQLite-backed API end-to-end run passed. It is **not yet a buyer-ready production release**: PostgreSQL and Docker deployment remain unverified, the frontend production build/browser experience remains unverified, and no real AI provider extraction was demonstrated.

## Verification performed

| Check | Result | Boundary |
|---|---|---|
| ZIP integrity | PASS | Archive readable; 103 entries |
| Python `compileall` | PASS | Syntax only |
| Backend pytest suite | **71 passed** | Executed in this audit environment |
| Fresh Alembic migration | PASS | SQLite only; reached `0002 (head)` |
| Live Uvicorn API workflow | **30/30 passed** | Synthetic PDF; extraction was explicitly simulated |
| Cross-organisation access checks | PASS | E2E checks returned expected isolation responses |
| Logout token revocation | PASS on clean rerun | One earlier E2E run reported a failure; isolated check and clean rerun passed, so retain as a point to regression-test |
| Frontend dependency install/build/tests | NOT VERIFIED | `npm install` timed out; no successful build/test result |
| Docker Compose build/start | NOT VERIFIED | Docker unavailable |
| PostgreSQL migration/runtime | NOT VERIFIED | PostgreSQL client/server unavailable |
| Real AI provider extraction | NOT VERIFIED | No live provider call was part of this audit |

## High-priority findings

1. **Secrets included in archive.** The ZIP contains `.env` and a dated `.env` backup. The primary file has non-placeholder AI API key and JWT signing secret values. Do not distribute this archive. Revoke/rotate the AI key and JWT secret; change any reused database password. Never include environment files in a buyer package.
2. **Database migration baseline is prototype-grade.** Revision `0001` creates the schema from current SQLAlchemy metadata using `Base.metadata.create_all()`. Revision `0002` compensates for a nullable column that may already exist. This is not a conventional, fully reviewed migration history and has not been exercised on PostgreSQL.
3. **Frontend build is unverified and dependency install is not reproducible.** No package lockfile is present. Docker uses `npm install`; dependencies are version ranges. A clean, deterministic frontend build must be established and a lockfile committed.
4. **Real AI extraction remains unproven.** The 30-step E2E run used `provider=mock`; its values are simulated, not read from the invoice. No provider accuracy, latency, timeout, failure or cost behavior can be claimed from this run.
5. **Configuration documentation is inconsistent.** `.env.example` describes `none | anthropic | openai`, while code also implements `gemini`. README AI provider wording also omits Gemini. This must be reconciled before handover.

## Product and operational gaps confirmed in source documentation/code

- Password-reset token generation exists, but email delivery is not implemented; normal users cannot receive the reset token through the product.
- Invitation email delivery is not implemented; invite tokens are returned for manual sharing.
- Team role changes and member removal endpoints are absent.
- Background processing uses FastAPI `BackgroundTasks`; jobs are not durable across process restarts.
- Authentication rate limiting is in-memory and process-local.
- GSTIN validation is local format/checksum validation, not live GST portal verification.
- No S3/object storage, billing/usage metering, backup/restore scripts, audit-log viewer, or durable queue are included, according to the README.
- Expenses category totals are calculated client-side over a bounded invoice list; this is not a server-side accounting ledger/reporting implementation.
- No evidence of security audit, penetration test, compliance certification, uptime SLA, customer deployment or revenue was found in this package.

## Package hygiene

- Archive contains `.env`, `.env.pre-gemini_20261115_183016`, `config.py.pre-gemini`, `extraction.py.pre-gemini`, `test_core.py.pre-gemini`, `e2e_check.py.pre-gemini-wait-fix`, and two PowerShell logs.
- The archive has no visible package lockfile, `.dockerignore`, `.gitignore`, or Python dependency lockfile.
- The two included PowerShell logs did not match the simple credential-pattern scan used in this audit; this is not a guarantee that they contain no sensitive information.

## Recommended next work, in order

1. Rotate exposed credentials and establish a clean, secret-free working copy.
2. Fix migration history for a clean PostgreSQL deployment; run migrations and integration tests against an actual PostgreSQL instance.
3. Establish deterministic frontend installation, type-check, production build and Vitest run; inspect all pages in a browser at desktop and mobile sizes.
4. Verify one real AI provider using a controlled synthetic invoice; record provider/model, extraction field-by-field results, timeouts/retries, and external-data disclosure behavior. Do not use real customer invoices for this test.
5. Add operational hardening: durable background queue, persistent rate limiting, email delivery, backup/restore, logging/audit access, and deployment TLS/security headers as required by the intended deployment model.
6. Only then create a clean buyer demo bundle, with clearly labelled simulated mode if live AI is not enabled.

## Scope limitation

This was a source and local SQLite audit, not a formal security assessment or production certification. Passing tests do not prove production readiness.
