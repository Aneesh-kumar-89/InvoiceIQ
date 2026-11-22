#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

if [[ ! -f .env ]]; then
  echo "Missing .env. Copy .env.example to .env and configure secrets first." >&2
  exit 1
fi

echo "== Compose configuration =="
docker compose config >/dev/null

echo "== Build and start services =="
docker compose up --build -d

echo "== Wait for API health =="
for i in $(seq 1 30); do
  if curl -fsS http://localhost:8000/api/health >/dev/null; then break; fi
  sleep 2
done
curl -fsS http://localhost:8000/api/health

echo
echo "== Frontend build and tests =="
cd "$ROOT/frontend"
npm install
npm run build
npm test

echo "== Ready =="
echo "Application: http://localhost:8080"
echo "API docs:    http://localhost:8000/docs"
