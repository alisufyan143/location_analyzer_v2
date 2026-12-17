# =============================================================================
# Location Analyzer API — multi-stage, offline inference (no Playwright)
# =============================================================================
# Build:  docker compose build api
# Run:    PYTHONPATH=src  →  uvicorn location_analyzer.api.main:app
# Models: mount host ./models/v4 after `dvc pull` (not baked into the image)
# =============================================================================

# ---------- builder ----------
FROM python:3.11-slim AS builder

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_NO_CACHE_DIR=1 \
    VIRTUAL_ENV=/opt/venv \
    PATH="/opt/venv/bin:$PATH"

WORKDIR /build

RUN apt-get update && apt-get install -y --no-install-recommends \
        build-essential \
        libgomp1 \
    && rm -rf /var/lib/apt/lists/* \
    && python -m venv /opt/venv \
    && pip install --upgrade pip setuptools wheel

COPY requirements-api.txt ./

# CPU PyTorch first (TabNet), then the rest of the API stack
RUN pip install torch --index-url https://download.pytorch.org/whl/cpu \
    && pip install -r requirements-api.txt

# ---------- runtime ----------
FROM python:3.11-slim AS runtime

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

RUN apt-get update && apt-get install -y --no-install-recommends \
        libgomp1 \
        curl \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --create-home --uid 1000 --shell /bin/bash appuser \
    && mkdir -p /app/logs /app/data /app/models/v4 \
    && chown -R appuser:appuser /app

COPY --from=builder /opt/venv /opt/venv

# Application source + Alembic (migrations run via the `migrate` service)
COPY --chown=appuser:appuser pyproject.toml alembic.ini ./
COPY --chown=appuser:appuser alembic ./alembic
COPY --chown=appuser:appuser src ./src

USER appuser

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=90s --retries=3 \
    CMD curl -fsS http://127.0.0.1:8000/health || exit 1

# Single worker by default (ensemble held in memory). Raise UVICORN_WORKERS carefully.
CMD ["sh", "-c", "exec uvicorn location_analyzer.api.main:app --host ${UVICORN_HOST} --port ${UVICORN_PORT} --workers ${UVICORN_WORKERS}"]
