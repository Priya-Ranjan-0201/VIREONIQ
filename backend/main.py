import os
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.cors import CORSMiddleware
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
import sentry_sdk
from sentry_sdk.integrations.fastapi import FastApiIntegration
from sentry_sdk.integrations.sqlalchemy import SqlalchemyIntegration
from sqlalchemy import text
import structlog

from core.config import settings
from api.api_v1.router import api_router
from core.logging import LoggingMiddleware
from core.observability import ObservabilityMiddleware, metrics_registry
from core.rate_limit import limiter, rate_limit_key_func, rate_limit_exceeded_handler
from db.session import engine

logger = structlog.get_logger("vireoniq.main")

# ─── Sentry Observability ─────────────────────
if settings.SENTRY_DSN:
    sentry_sdk.init(
        dsn=settings.SENTRY_DSN,
        integrations=[
            FastApiIntegration(transaction_style="endpoint"),
            SqlalchemyIntegration(),
        ],
        traces_sample_rate=0.2 if settings.is_production else 1.0,
        profiles_sample_rate=0.1,
        environment=settings.ENVIRONMENT,
        release="vireoniq@v0.9.0-beta",
        send_default_pii=False,  # GDPR compliance
    )

# ─── Lifespan Context Manager ─────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    settings.validate_production_settings()

    # Startup: Initialize SQLite tables & dev seed ONLY in non-production SQLite fallback mode
    from db.session import is_sqlite, engine
    if is_sqlite and not settings.is_production:
        from db.models import Base
        import db.models  # noqa: F401 - Ensure all models are loaded before create_all
        try:
            logger.info("sqlite_auto_init_start")
            async with engine.begin() as conn:
                await conn.run_sync(Base.metadata.create_all)
            logger.info("sqlite_auto_init_complete")

            if (settings.ENVIRONMENT or "").strip().lower() == "development":
                from scripts.seed_user import seed_user
                await seed_user()
        except Exception as e:
            logger.exception("sqlite_auto_init_failed", error=str(e))

    # Startup: Initialize Qdrant collections
    try:
        from core.qdrant import qdrant_client as client
        from qdrant_client.http.models import Distance, VectorParams

        try:
            collections = client.get_collections()
            collection_names = [c.name for c in collections.collections]

            if "resume_embeddings" not in collection_names:
                client.recreate_collection(
                    collection_name="resume_embeddings",
                    vectors_config=VectorParams(size=384, distance=Distance.COSINE)
                )
            if "known_answers" not in collection_names:
                client.recreate_collection(
                    collection_name="known_answers",
                    vectors_config=VectorParams(size=384, distance=Distance.COSINE)
                )
            if "psychometric_dna" not in collection_names:
                client.recreate_collection(
                    collection_name="psychometric_dna",
                    vectors_config=VectorParams(size=128, distance=Distance.COSINE)
                )
            logger.info("qdrant_collections_initialized")
        except Exception as e:
            logger.warning("qdrant_collection_init_failed", error=str(e))
    except Exception as e:
        logger.warning("qdrant_startup_skipped", error=str(e))

    yield
    # Shutdown
    pass

app = FastAPI(
    title=settings.PROJECT_NAME,
    description="VIREONIQ Career Outcomes Engine API",
    version="0.9.0-beta",
    lifespan=lifespan,
    openapi_url=f"{settings.API_V1_STR}/openapi.json" if not settings.is_production else None,
    docs_url="/docs" if not settings.is_production else None,
    redoc_url="/redoc" if not settings.is_production else None,
)

# ─── Rate Limiter Registration ────────────────
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, rate_limit_exceeded_handler)
app.add_middleware(SlowAPIMiddleware)

# ─── Global Error Handling ────────────────────
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    request_id = getattr(request.state, "request_id", None) or os.urandom(8).hex()
    logger.exception(
        "unhandled_exception",
        path=request.url.path,
        method=request.method,
        request_id=request_id,
        error=str(exc) if not settings.is_production else "masked_in_production",
    )
    return JSONResponse(
        status_code=500,
        content={
            "status": "error",
            "code": "INTERNAL_SERVER_ERROR",
            "message": "An internal error occurred. Please contact support with the request ID." if settings.is_production else f"Internal error: {str(exc)}",
            "request_id": request_id,
        }
    )

# ─── Middleware ───────────────────────────────
# 1. CORS Middleware (Must be first to handle OPTIONS)
if settings.BACKEND_CORS_ORIGINS:
    origins = [str(origin).rstrip("/") for origin in settings.BACKEND_CORS_ORIGINS]
    # Add common dev origins if not in production
    if not settings.is_production:
        origins.extend(["http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:3000"])
        origins = list(set(origins)) # Remove duplicates

    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

# 2. Logging & Observability
app.add_middleware(LoggingMiddleware)
app.add_middleware(ObservabilityMiddleware)

# 3. Security Headers Middleware
@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    if request.url.scheme == "https" or settings.is_production:
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains; preload"
    # Allow Swagger/ReDoc UI assets in non-production while enforcing strict API CSP everywhere else
    if request.url.path.startswith(("/docs", "/redoc")) and not settings.is_production:
        response.headers["Content-Security-Policy"] = "frame-ancestors 'none';"
    else:
        response.headers["Content-Security-Policy"] = "default-src 'none'; frame-ancestors 'none';"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Permissions-Policy"] = "accelerometer=(), camera=(), geolocation=(), gyroscope=(), magnetometer=(), microphone=(), payment=(), usb=()"
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    response.headers["Pragma"] = "no-cache"
    return response

# 4. Trailing Slash Normalization (internal path rewrite avoids 307 redirects on POST/PUT/DELETE)
@app.middleware("http")
async def remove_trailing_slash(request: Request, call_next):
    path = request.scope.get("path", "")
    if path != "/" and path.endswith("/"):
        normalized = path.rstrip("/")
        request.scope["path"] = normalized
        request.scope["raw_path"] = normalized.encode("utf-8")
    return await call_next(request)

# 5. Maintenance Mode Middleware
@app.middleware("http")
async def check_maintenance_mode(request: Request, call_next):
    if getattr(settings, "MAINTENANCE_MODE", False):
        allowed_paths = {"/", "/health", "/metrics", "/docs", "/redoc"}
        path = request.scope.get("path", "")
        if path not in allowed_paths and not path.startswith("/uploads"):
            return JSONResponse(
                status_code=503,
                content={
                    "status": "error",
                    "code": "MAINTENANCE_MODE",
                    "message": "VIREONIQ is currently undergoing maintenance. Please try again later.",
                },
            )
    return await call_next(request)

# ─── Static Files (Public Offline Bundles Only) ──
os.makedirs(os.path.join("uploads", "offline-bundles"), exist_ok=True)
app.mount(
    "/uploads/offline-bundles",
    StaticFiles(directory=os.path.join("uploads", "offline-bundles")),
    name="offline_bundles",
)

# ─── Routers ─────────────────────────────────
app.include_router(api_router, prefix=settings.API_V1_STR)

# ─── Root & Health ───────────────────────────
@app.get("/", tags=["system"])
def root():
    return {
        "service": "VIREONIQ API",
        "version": "0.9.0-beta",
        "status": "operational",
        "environment": settings.ENVIRONMENT,
    }

@app.get("/metrics", tags=["system"], response_class=PlainTextResponse)
def prometheus_metrics() -> Response:
    """Prometheus text exposition endpoint (HTTP latency, errors, LLM tokens/cost, queue depth)."""
    return PlainTextResponse(
        content=metrics_registry.render_prometheus(),
        media_type="text/plain; version=0.0.4; charset=utf-8",
    )


@app.get("/health", tags=["system"])
async def health_check() -> dict:
    """
    Health check endpoint verifying databases connectivity.
    """
    db_status = "connected"
    try:
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
    except Exception as e:
        logger.warning("healthcheck_db_connection_failed", error=str(e))
        db_status = "disconnected"
        
    return {
        "status": "ok",
        "database": db_status,
        "environment": settings.ENVIRONMENT
    }
