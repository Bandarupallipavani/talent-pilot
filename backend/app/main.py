import logging
import re
import time
import uuid

from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text

from app.api.routes import (
    admin,
    agency,
    auth,
    billing,
    connections,
    email,
    employer,
    evidence,
    extension,
    focus,
    insights,
    jobs,
    learning,
    notifications,
    radar,
    referrals,
    safety,
    student,
)
from app.core.config import settings
from app.core.db import engine
from app.core.observability import init_sentry
from app.core.deps import rate_limit
from app.core.redis import get_redis

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("talentpilot.api")

# Must run before the app is created so the SDK can instrument it.
init_sentry("api")

app = FastAPI(title="TalentPilot AI API", version=settings.app_version,
              docs_url=None if settings.is_production else "/api/docs", openapi_url=None if settings.is_production else "/api/openapi.json")
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origin_list, allow_credentials=True,
                   allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
                   allow_headers=["Authorization", "Content-Type", "X-Request-ID"],
                   expose_headers=["Content-Disposition", "X-Request-ID"])

# Client-supplied request IDs are echoed and logged, so only accept short opaque tokens (no CR/LF log injection).
_RID = re.compile(r"^[A-Za-z0-9_-]{1,64}$")


@app.middleware("http")
async def security_and_logging(request: Request, call_next):
    rid = request.headers.get("x-request-id") or ""
    if not _RID.match(rid):
        rid = uuid.uuid4().hex[:16]
    t0 = time.perf_counter()
    try:
        response = await call_next(request)
    except Exception:
        log.exception("unhandled error rid=%s %s %s", rid, request.method, request.url.path)
        response = JSONResponse({"detail": "Internal server error", "request_id": rid}, status_code=500)
    response.headers["X-Request-ID"] = rid
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    if settings.is_production:
        response.headers["Strict-Transport-Security"] = "max-age=63072000; includeSubDomains"
    if request.url.path != "/api/health":
        log.info("%s %s %s %.0fms rid=%s", request.method, request.url.path, response.status_code, (time.perf_counter() - t0) * 1000, rid)
    return response


for r in (auth.router, student.router, extension.router, focus.router, connections.router, referrals.router, learning.router, jobs.router, notifications.router, agency.router, employer.router, email.router,
          admin.router, billing.router, safety.router, evidence.router, radar.router, insights.router):
    app.include_router(r, prefix="/api", dependencies=[Depends(rate_limit)] if r is not notifications.router else [])


@app.get("/api/health")
async def health():
    status = {"api": "ok"}
    try:
        async with engine.connect() as c:
            await c.execute(text("select 1"))
        status["database"] = "ok"
    except Exception:
        status["database"] = "error"
    try:
        await get_redis().ping()
        status["redis"] = "ok"
    except Exception:
        status["redis"] = "error"
    code = 200 if all(v == "ok" for v in status.values()) else 503
    return JSONResponse(status, status_code=code)
