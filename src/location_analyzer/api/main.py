import logging
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from starlette.middleware.base import BaseHTTPMiddleware

from location_analyzer.api.routes import router
from location_analyzer.ml.predict import PredictionService  # V4 Production Ensemble
from location_analyzer.config import settings
from location_analyzer.data.database import create_db_engine, create_session_factory, init_db
from location_analyzer.logging_config import setup_logging

# Initialize structured logging immediately
setup_logging(level=settings.logging.level, log_file=settings.logging.file)
logger = logging.getLogger(__name__)


class RequestIdMiddleware(BaseHTTPMiddleware):
    """Attach a stable X-Request-ID to every request/response."""

    async def dispatch(self, request: Request, call_next):
        request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        request.state.request_id = request_id
        response: Response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        return response


class APIKeyMiddleware(BaseHTTPMiddleware):
    """When API_KEY is set, require matching X-API-Key (health/docs remain open)."""

    OPEN_PATHS = {"/", "/health", "/metrics", "/docs", "/openapi.json", "/redoc"}

    async def dispatch(self, request: Request, call_next):
        expected = settings.api_key
        if not expected:
            return await call_next(request)
        if request.url.path in self.OPEN_PATHS or request.method == "OPTIONS":
            return await call_next(request)
        provided = request.headers.get("X-API-Key")
        if provided != expected:
            return Response(
                content='{"detail":"Invalid or missing X-API-Key"}',
                status_code=401,
                media_type="application/json",
            )
        return await call_next(request)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Ensure data/log dirs exist (models, caches, logs)
    settings.paths.ensure_dirs()

    # Database: shared SQLAlchemy pool. Schema via Alembic — create_all only if DEV flag.
    try:
        engine = create_db_engine()
        if settings.database.dev_create_all:
            init_db(engine)
        app.state.engine = engine
        app.state.session_factory = create_session_factory(engine)
        logger.info("Database initialized; session factory attached (Alembic-managed schema).")
    except Exception as e:
        logger.error("Database init failed: %s. Predict will not persist.", e)
        app.state.engine = None
        app.state.session_factory = None

    # ML model (V4 Production Ensemble)
    model_dir = settings.ml.v4_models_dir
    logger.info("Initializing V4 Production Ensemble from %s...", model_dir)
    try:
        app.state.model_service = PredictionService(model_dir=str(model_dir))
        logger.info(
            "V4 Production Ensemble initialized successfully (version=%s).",
            getattr(app.state.model_service, "model_version", None),
        )
    except Exception as e:
        logger.error("Failed to initialize V4 Production Ensemble: %s", e)
        app.state.model_service = None

    yield
    # Shutdown: dispose engine pool
    engine = getattr(app.state, "engine", None)
    if engine is not None:
        engine.dispose()


app = FastAPI(
    title="Location Analyzer API",
    description="API for offline postcode feature resolution and QSR sales prediction.",
    version="2.0.0",
    lifespan=lifespan,
)

# Middleware order: last added = outermost. Request ID wraps everything.
app.add_middleware(APIKeyMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.api.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Request-ID"],
)
app.add_middleware(RequestIdMiddleware)

# --- Phase 4 metrics (minimal hook; safe alongside Phase 1 middleware) ---
# Prefer attach_metrics() over inlining scrape logic. Optional upgrade:
# prometheus-fastapi-instrumentator Instrumentator().instrument(app).expose(app)
try:
    from location_analyzer.api.metrics import attach_metrics

    attach_metrics(app)
except Exception as _metrics_err:  # pragma: no cover
    logger.warning("Metrics middleware not attached: %s", _metrics_err)


@app.get("/")
def read_root():
    return {"message": "Location Analyzer API is LIVE", "docs": "/docs", "health": "/health"}


app.include_router(router)


def _check_db() -> str:
    """Return ok | error | unknown for the SQLAlchemy engine from lifespan."""
    engine = getattr(app.state, "engine", None)
    if engine is None:
        return "unknown"
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return "ok"
    except Exception:
        return "error"


def _check_redis() -> str:
    """
    Redis is optional until Phase 2 wiring is consumed by the API.
    Report not_configured when REDIS_URL is absent; otherwise ping if redis is installed.
    """
    redis_url = getattr(settings, "redis_url", None) or getattr(
        getattr(settings, "redis", None), "url", None
    )
    if not redis_url:
        # Fall back to env-style attribute if Phase 1/2 adds it later
        import os

        redis_url = os.environ.get("REDIS_URL")
    if not redis_url:
        return "not_configured"
    try:
        import redis  # optional dependency

        client = redis.from_url(redis_url, socket_connect_timeout=1)
        client.ping()
        return "ok"
    except ImportError:
        return "not_configured"
    except Exception:
        return "error"


@app.get("/health")
def health_check():
    """
    Liveness/readiness snapshot for smoke tests and load balancers.

    Schema (Phase 3/4 — preserve these keys if rewriting this handler):
      status, model_loaded, model_version, db, redis
    """
    model = getattr(app.state, "model_service", None)
    model_loaded = model is not None
    db_status = _check_db()
    redis_status = _check_redis()

    if model_loaded and db_status == "ok":
        status = "healthy"
    elif model_loaded:
        status = "degraded"
    else:
        status = "unhealthy"

    return {
        "status": status,
        "model_loaded": model_loaded,
        "model_version": getattr(model, "model_version", "v4") if model else None,
        "db": db_status,
        "redis": redis_status,
    }
