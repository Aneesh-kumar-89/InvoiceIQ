#!/usr/bin/env bash
# Verifies PostgreSQL migrations, types, tenancy, API tests, end-to-end flow and restart persistence.
# Requires: docker, python3 with backend/requirements-dev.txt installed. Run from the backend/ directory.
#   bash scripts/verify_postgres.sh 2>&1 | tee postgres_verification.log
set -euo pipefail
PGPASS="${PGPASS:-pgtest-$(date +%s)}"; NAME=iq-pg-verify; PORT=55432
export DATABASE_URL="postgresql+psycopg://invoiceiq:${PGPASS}@localhost:${PORT}/invoiceiq"
export JWT_SECRET="${JWT_SECRET:-$(python3 -c 'import secrets;print(secrets.token_urlsafe(48))')}"
export STORAGE_DIR="${STORAGE_DIR:-$(mktemp -d)}" AI_PROVIDER="${AI_PROVIDER:-none}" ALLOW_MOCK_EXTRACTION="${ALLOW_MOCK_EXTRACTION:-true}"
psqlc() { docker exec "$NAME" psql -U invoiceiq -d invoiceiq -tAc "$1"; }
cleanup() { [ -n "${API_PID:-}" ] && kill "$API_PID" 2>/dev/null || true; docker rm -f "$NAME" >/dev/null 2>&1 || true; }
trap cleanup EXIT
start_api() { uvicorn app.main:app --port 8000 >/tmp/iq-api.log 2>&1 & API_PID=$!; for _ in $(seq 30); do curl -sf localhost:8000/api/health >/dev/null && return; sleep 1; done; echo "API failed to start"; tail /tmp/iq-api.log; exit 1; }

echo "== 1. start PostgreSQL 16 (empty) =="
docker rm -f "$NAME" >/dev/null 2>&1 || true
docker run -d --name "$NAME" -e POSTGRES_USER=invoiceiq -e POSTGRES_PASSWORD="$PGPASS" -e POSTGRES_DB=invoiceiq -p ${PORT}:5432 postgres:16 >/dev/null
for _ in $(seq 30); do docker exec "$NAME" pg_isready -U invoiceiq >/dev/null 2>&1 && break; sleep 1; done
psqlc "select version()"

echo "== 2. alembic upgrade head from an EMPTY database =="
alembic upgrade head; alembic current
echo "tables:"; psqlc "select count(*) from information_schema.tables where table_schema='public' and table_name<>'alembic_version'"
echo "foreign keys:"; psqlc "select count(*) from information_schema.table_constraints where constraint_type='FOREIGN KEY'"
echo "id column types (expect uuid):"; psqlc "select distinct data_type from information_schema.columns where table_schema='public' and column_name='id'"
echo "money column types (expect numeric):"; psqlc "select data_type||'('||numeric_precision||','||numeric_scale||')' from information_schema.columns where table_name='invoices' and column_name='total_amount'"
echo "JSON column types (expect jsonb):"; psqlc "select data_type from information_schema.columns where table_name='extraction_results' and column_name='extracted'"
echo "supplier_contact present:"; psqlc "select count(*) from information_schema.columns where table_name='invoices' and column_name='supplier_contact'"

echo "== 3. migration 0002 add-column path on a pre-0002 schema =="
psqlc "alter table invoices drop column supplier_contact"; alembic stamp 0001; alembic upgrade head
psqlc "select count(*) from information_schema.columns where table_name='invoices' and column_name='supplier_contact'"
echo "downgrade/upgrade round trip:"; alembic downgrade 0001; alembic upgrade head

echo "== 4. backend tests on PostgreSQL =="
TEST_DATABASE_URL="$DATABASE_URL" python -m unittest discover -s tests -t . 2>&1 | tail -6
echo "rebuild schema via Alembic after tests (they drop_all/create_all):"; alembic downgrade base; alembic upgrade head

echo "== 5. end-to-end against live API on PostgreSQL =="
start_api; python scripts/e2e_check.py --base http://localhost:8000
BEFORE=$(psqlc "select (select count(*) from users)||','||(select count(*) from invoices)||','||(select count(*) from audit_logs)"); echo "rows before restart (users,invoices,audit): $BEFORE"
echo "organization_id NOT NULL / indexed check:"; psqlc "select count(*) from invoices where organization_id is null"

echo "== 6. restart API, verify persistence =="
kill "$API_PID"; wait "$API_PID" 2>/dev/null || true; start_api
AFTER=$(psqlc "select (select count(*) from users)||','||(select count(*) from invoices)||','||(select count(*) from audit_logs)"); echo "rows after restart: $AFTER"
[ "$BEFORE" = "$AFTER" ] && echo "PERSISTENCE: PASS" || { echo "PERSISTENCE: FAIL"; exit 1; }
echo "ALL POSTGRESQL CHECKS COMPLETED"
