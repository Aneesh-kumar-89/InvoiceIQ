# InvoiceIQ AI — Sprint 4 Local Runbook

## Recommended: Windows 10/11 with Docker Desktop

1. Install Docker Desktop and start it.
2. Install Node.js 22 LTS (npm is included).
3. Extract this project folder.
4. Open PowerShell in the `invoiceiq` project root.

Copy the environment template:

```powershell
Copy-Item .env.example .env
```

Generate a strong JWT secret:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Open `.env` and replace:

- `POSTGRES_PASSWORD` with a strong database password.
- `JWT_SECRET` with the generated random value.
- Keep `AI_PROVIDER=none` for the first demo. The application will clearly label simulated extraction; it will not claim that simulated fields were read from the invoice.

Start the application:

```powershell
docker compose config
docker compose up --build
```

Open these addresses:

- Application: http://localhost:8080
- API health: http://localhost:8000/api/health
- API documentation: http://localhost:8000/docs

The web service waits for the API healthcheck. The API healthcheck verifies that PostgreSQL responds to `SELECT 1`.

## Frontend-only development

If you want Vite's development server instead of the Nginx container:

```powershell
cd frontend
npm install
npm run build
npm test
npm run dev
```

The Vite development server proxies `/api` to `http://localhost:8000`. Start the backend separately and make sure its `DATABASE_URL` points to a running PostgreSQL instance or a local SQLite database for development.

## Backend-only local development

From the project root, create and configure `.env` first. Then in PowerShell:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
$env:DATABASE_URL = "sqlite:///./invoiceiq-dev.db"
$env:JWT_SECRET = "replace-this-with-a-random-secret-at-least-32-chars"
$env:STORAGE_DIR = "./storage"
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

For PostgreSQL, use the connection string in `.env.example` and set the database service/credentials correctly. Do not run a local SQLite database and then claim PostgreSQL verification.

## First acceptance test

1. Register a new user.
2. Create a workspace.
3. Upload a synthetic PDF/JPG/PNG invoice.
4. Open the invoice review screen.
5. Check whether extraction is marked `SIMULATED` if no AI provider is configured.
6. Review and edit fields.
7. Approve the invoice (acknowledge warnings only after reviewing them).
8. Export CSV and XLSX from Reports.

Use only synthetic or explicitly authorized, anonymized documents during testing.

## What is still not certified

The current working environment could not access npm registry DNS, Docker or a PostgreSQL server. Therefore the frontend production build/browser rendering, Docker image build and live PostgreSQL migration/runtime still need to be run on a machine with those dependencies. Passing SQLite tests and PostgreSQL DDL compilation do not replace those checks.
