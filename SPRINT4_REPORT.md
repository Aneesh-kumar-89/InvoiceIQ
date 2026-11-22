# InvoiceIQ AI — Sprint 4 Execution Report

Date: 2026-11-13

## Work performed in this environment

### Backend test suite

- `python -m pytest -q -o cache_dir=/tmp/invoiceiq-pytest-cache`
- Result: **63 passed**.

### Alembic startup defect found and fixed

A direct run of `alembic upgrade head` from `backend/` initially failed with:

`ModuleNotFoundError: No module named 'app'`

The Alembic environment now explicitly adds the backend directory to `sys.path` before importing application models. This is important because the Docker entrypoint invokes the Alembic console script before starting Uvicorn.

Verification:

- Fresh SQLite database migrated successfully.
- `alembic current` reported `0002 (head)`.

### Live API execution

Started Uvicorn against a fresh SQLite database and tested the running service over HTTP:

- `/api/health`: HTTP 200.
- `/docs`: HTTP 200.
- User registration: HTTP 201.
- Workspace creation: HTTP 201.
- Synthetic PDF invoice upload: HTTP 201.
- Invoice processing reached `pending_review`.
- Extraction correctly reported `simulated: true` because no external AI provider was configured.
- Invoice approval: HTTP 200, status `approved`.
- CSV export: HTTP 200; included the approved invoice.
- XLSX export: HTTP 200; non-empty workbook returned.
- Cross-organization invoice access: HTTP 404.

### PostgreSQL dialect compatibility

SQLAlchemy successfully compiled PostgreSQL DDL for all **14 application tables** and **26 indexes**. This is a static dialect compilation check only; it is not a substitute for running migrations or transactions against a live PostgreSQL server.

### Frontend source checks

- TypeScript transpile-only syntax check: **15 TS/TSX files, zero syntax diagnostics**.
- `npm install` attempted but could not complete because DNS resolution for `registry.npmjs.org` failed.
- No `node_modules` directory was available.
- Vite production build, full TypeScript type-check, Vitest and browser rendering therefore remain **not verified**.
- A Chromium browser attempt to open the local service was blocked by the execution environment's browser policy. Do not treat this as frontend browser verification.

### Additional readiness improvement

- `/api/health` now executes `SELECT 1` against the configured database and reports `database: ok` only when the database responds.
- Added an API integration regression test for the readiness endpoint.
- Backend suite after this addition: **63 passed**.
- Fresh SQLite migration and live Uvicorn health check passed again after the change.

## Deployment configuration changes

- Fixed Alembic import path handling for console-script and Docker startup.
- Added API healthcheck to Docker Compose.
- Made the web container wait for the API healthcheck.
- Published the API on `${API_PORT:-8000}` so local Swagger docs can be reached at `http://localhost:8000/docs`.
- Added restart policies to services.
- Added `API_PORT` to `.env.example`.

## Still outstanding

| Area | Status |
|---|---|
| Backend unit/regression/API tests | PASS — 63 tests |
| Fresh SQLite migration | PASS — revision 0002 |
| Live Uvicorn API workflow | PASS |
| Cross-organization access check | PASS — foreign invoice returned 404 |
| PostgreSQL DDL compilation | PASS — static only |
| Live PostgreSQL migration and runtime | NOT RUN — PostgreSQL unavailable |
| Docker image build / Compose startup | NOT RUN — Docker unavailable |
| npm dependency installation | BLOCKED — registry DNS unavailable |
| React/Vite production build | NOT RUN |
| Vitest frontend tests | NOT RUN |
| Browser UI rendering | NOT RUN |
| Real AI provider | NOT RUN — no provider credentials |

## Next required checks on a machine with Docker and internet access

1. Copy `.env.example` to `.env`.
2. Set a strong `POSTGRES_PASSWORD` and a random `JWT_SECRET` of at least 32 characters.
3. Run `docker compose config`.
4. Run `docker compose up --build`.
5. Open `http://localhost:8080` for the application.
6. Open `http://localhost:8000/docs` for API documentation.
7. In `frontend/`, run `npm install`, `npm run build`, and `npm test`.
8. Verify the complete workflow with synthetic invoice files.

Do not upload real customer financial documents until PostgreSQL, frontend, deployment, privacy and security checks have been completed.
