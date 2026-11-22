# Verification guide and status (Sprint 3)

The authoring sandbox had **no network**, so PostgreSQL, FastAPI, SQLAlchemy, Vite, Vitest, react-router-dom and
@types/react could not be installed. Nothing below is marked "passed" unless it was actually executed there.

## Run these on your machine (in order)

```bash
# 0. configure
cp .env.example .env            # set POSTGRES_PASSWORD, JWT_SECRET (>=32 chars)

# 1. backend deps + unit/regression/integration tests (SQLite)
cd backend && pip install -r requirements-dev.txt
python -m unittest discover -s tests -t .          # expect 66 tests, 0 skipped once FastAPI is installed

# 2. PostgreSQL: empty-DB migration, 0002 add-column path, types, tests on PG, E2E, restart persistence
bash scripts/verify_postgres.sh 2>&1 | tee postgres_verification.log

# 3. frontend
cd ../frontend && npm install && npm run build && npm test

# 4. full stack, then E2E against the real stack
cd .. && docker compose up --build -d
python backend/scripts/e2e_check.py --base http://localhost:8080     # nginx proxies /api to the API
```
`e2e_check.py` prints `EXTRACTION IS SIMULATED` or `REAL AI PROVIDER`; simulated runs are not evidence of AI extraction.
Send me `postgres_verification.log`, the npm output and the e2e output and I will fix whatever fails.

## Final report

| Component | Implemented | Executed | Passed | Remaining issues |
|---|---|---|---|---|
| **Unit tests** (security, parsing, GSTIN, validation, duplicates, uploads, extraction, exports, regressions) | Yes | Yes, here | **59 pass**, 0 fail | none known |
| API integration tests (`test_api.py`, 7 tests) | Yes | **No** | n/a (skipped: FastAPI/SQLAlchemy/httpx not installed) | independently reported passing in your run |
| E2E tooling tests (synthetic PDF, multipart) | Yes | Yes, here | 4 pass | synthetic PDF text layer confirmed readable by pdfjs |
| **PostgreSQL**: migrations, types, FKs, isolation, restart persistence | Script written (`verify_postgres.sh`) | **No** | n/a | no PostgreSQL/Docker here; `0001` uses `create_all` on live models |
| FastAPI backend (endpoints live) | Yes | **No** here | n/a | your run reports API workflow passing on SQLite |
| Frontend: syntax/JSX/imports (esbuild bundle) | Yes | Yes | bundle builds | third-party packages externalised |
| Frontend: partial `tsc --strict` with permissive shims | Yes | Yes | 0 errors | **not** a real typecheck: no `@types/react`, router or lucide types |
| Frontend: `npm install` / `npm run build` / Vitest | Yes | **No** | n/a | must run locally |
| Frontend unit tests (7: api client headers/errors/401, fmtMap) | Yes | Yes, under a **minimal shim, not Vitest** | 7 pass; negative control fails correctly | rerun under real Vitest |
| UI pages: Suppliers, Expenses, Reports, Analytics, Team, Settings | Yes, reuse existing APIs | **Not rendered** | n/a | never opened in a browser; no component tests |
| Authentication / authorization / org isolation / invoice processing / approval / export | Yes | Unit-level only here | see above | live checks are in `e2e_check.py` (not yet run) |
| **End-to-end workflow** | Script written | **No** | n/a | needs a running stack |

## Defects found and fixed this sprint
- Shell rendered pages before the workspace id was set, so first API calls would have lacked `X-Organization-Id` (HTTP 400). Fixed in `App.tsx`.
- `vite-env.d.ts` was missing (CSS import types). Added.
- Mobile had no navigation (sidebar hidden below `md`). Added a select-based nav and a workspace switcher.
- `verify_postgres.sh` would have lost its schema after the tests' `drop_all`; now rebuilds via Alembic.

## Product decisions to confirm
- Approved invoices are locked, so Expenses cannot recategorise them. Allowing category-only edits after approval would need a small backend change.
- Expenses totals are summed in the browser (floating point) over up to 2,000 invoices; exports remain the exact source of truth. A server-side category-totals endpoint would be better.
- Team page can invite and accept but not change roles or remove members (no such API yet). Invite codes are shown once because email is not wired.
- Charts are CSS bars; no chart library or hover interaction.
