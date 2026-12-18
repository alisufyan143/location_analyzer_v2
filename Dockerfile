# =============================================================================
# Location Analyzer API — UV multi-stage, slim offline inference
# =============================================================================
# DOCKER_BUILDKIT=1 docker compose build api
# Models mounted at runtime from ./models/v4 — never baked into the image.
# =============================================================================

FROM python:3.11-slim-bookworm AS builder

COPY --from=ghcr.io/astral-sh/uv:0.6.14 /uv /usr/local/bin/uv

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    VIRTUAL_ENV=/opt/venv \
    PATH="/opt/venv/bin:$PATH"

WORKDIR /build

RUN uv venv /opt/venv

COPY requirements-api.txt ./

# Exact pins for pickle-critical packages are in requirements-api.txt.
# Fail the build if category_encoders / sklearn are missing after install.
RUN --mount=type=cache,target=/root/.cache/uv \
    uv pip install --python /opt/venv/bin/python \
        torch --index-url https://download.pytorch.org/whl/cpu \
    && uv pip install --python /opt/venv/bin/python -r requirements-api.txt \
    && /opt/venv/bin/python -c "import category_encoders, sklearn, joblib, pytorch_tabnet, torch, fastapi, uvicorn, sqlalchemy, psycopg2, redis, bokeh, filelock, pydantic_settings; print('deps-ok', sklearn.__version__)" \
    && find /opt/venv -type d -name '__pycache__' -prune -exec rm -rf {} + 2>/dev/null || true

FROM python:3.11-slim-bookworm AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    VIRTUAL_ENV=/opt/venv \
    PATH="/opt/venv/bin:$PATH" \
    PYTHONPATH=/app/src \
    ML_V4_MODELS_DIR=models/v4 \
    UVICORN_HOST=0.0.0.0 \
    UVICORN_PORT=8000 \
    UVICORN_WORKERS=1

WORKDIR /app

# Runtime libs only — no compilers, no UV, no pip cache
RUN apt-get update && apt-get install -y --no-install-recommends \
        libgomp1 \
        curl \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --create-home --uid 1000 --shell /bin/bash appuser \
    && mkdir -p /app/logs /app/data /app/models/v4 \
    && chown -R appuser:appuser /app

COPY --from=builder /opt/venv /opt/venv

COPY --chown=appuser:appuser pyproject.toml alembic.ini ./
COPY --chown=appuser:appuser alembic ./alembic
COPY --chown=appuser:appuser src ./src

USER appuser

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=90s --retries=3 \
    CMD curl -fsS http://127.0.0.1:8000/health || exit 1

CMD ["sh", "-c", "exec uvicorn location_analyzer.api.main:app --host ${UVICORN_HOST} --port ${UVICORN_PORT} --workers ${UVICORN_WORKERS}"]
