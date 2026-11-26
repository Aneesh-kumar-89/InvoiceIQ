"""InvoiceIQ AI API. Run: uvicorn app.main:app"""
import logging
import time
from collections import defaultdict, deque

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text

from .api import auth, invoices, orgs, reports, sales_invoices
from .core.config import get_settings
from .core.db import get_engine

log = logging.getLogger("invoiceiq")
app = FastAPI(title="InvoiceIQ AI", version="0.1.0")
cfg = get_settings()
app.add_middleware(CORSMiddleware, allow_origins=[o.strip() for o in cfg.cors_origins.split(",") if o.strip()],
                   allow_methods=["*"], allow_headers=["*"])

_hits = defaultdict(deque)   # in-memory limiter: single process only. Use Redis for multi-worker deployments.


@app.middleware("http")
async def security_and_rate_limit(request: Request, call_next):
    if request.url.path.startswith("/api/auth/") and request.method == "POST":
        key, now = request.client.host if request.client else "?", time.time()
        q = _hits[key]
        while q and now - q[0] > 60:
            q.popleft()
        if len(q) >= 20:
            return JSONResponse({"detail": "Too many requests. Try again in a minute."}, status_code=429)
        q.append(now)
    resp = await call_next(request)
    resp.headers.setdefault("X-Content-Type-Options", "nosniff")
    resp.headers.setdefault("Referrer-Policy", "no-referrer")
    return resp


@app.exception_handler(Exception)
async def unhandled(request: Request, exc: Exception):
    log.error("unhandled %s on %s", type(exc).__name__, request.url.path)   # no payloads in logs
    return JSONResponse({"detail": "Internal server error"}, status_code=500)


for r in (auth.router, orgs.router, invoices.router, reports.router, sales_invoices.router):
    app.include_router(r)


@app.get("/api/health")
def health():
    """Readiness check: return healthy only when the configured database responds."""
    with get_engine().connect() as conn:
        conn.execute(text("SELECT 1"))
    from .services.extraction import build_provider
    return {"status": "ok", "database": "ok", "ai_warning": build_provider(cfg)[1],
            "mock_extraction": cfg.allow_mock_extraction}
