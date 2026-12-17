# CI/CD (Phase 4)

## CI — pull requests

Workflow: [`.github/workflows/ci.yml`](../.github/workflows/ci.yml)

On every PR / push to `main`:

1. Install `.[dev]` (includes **ruff**, **pytest**)
2. `ruff check src tests`
3. `pytest -m "not slow and not live"`
4. Docker build of API (`Dockerfile`) and frontend (`frontend/Dockerfile`) — push disabled

### Run the CI gate locally

```bash
pip install -e ".[dev]"
ruff check src tests
pytest -m "not slow and not live" -q
docker build -t location-analyzer-api:local .
docker build -t location-analyzer-frontend:local ./frontend
```

## CD — VM skeleton

Workflow: [`.github/workflows/cd-vm.yml`](../.github/workflows/cd-vm.yml)

Triggers: `workflow_dispatch` (choose staging/production) or push to `main` touching deploy-relevant paths.

**Secrets (placeholders — set in GitHub Environment; do not invent hosts):**

| Secret | Purpose |
|--------|---------|
| `DEPLOY_HOST` | SSH hostname |
| `DEPLOY_USER` | SSH user |
| `DEPLOY_SSH_KEY` | Private key |
| `DEPLOY_PATH` | Remote directory with `docker-compose.yml` |
| `SMOKE_BASE_URL` | Optional public API URL for smoke |

If secrets are missing, the job **notices and skips SSH** (skeleton still green).

Remote script intent:

```bash
cd "$DEPLOY_PATH"
docker compose pull || true
docker compose up -d
docker compose ps
```

Optional smoke: dispatch with `run_smoke=true` and set `SMOKE_BASE_URL`.

## Health + smoke

Expanded `/health` schema (see [`docs/monitoring.md`](monitoring.md) and [`docs/testing.md`](testing.md)):

```json
{
  "status": "healthy|degraded|unhealthy",
  "model_loaded": true,
  "model_version": "v4",
  "db": "ok|error|unknown",
  "redis": "not_configured"
}
```

## Coordination with Phase 1 / 2

- Phase 1 owns heavy `routes.py` / resolver rewrites — CD only needs a running compose stack and stable `/health`.
- Phase 1 already added request-id + optional API key middleware; `/metrics` is on the open-path allowlist.
- Phase 2 Compose service name for the API is `api` (scrape `api:8000`); Redis is in compose — `/health.redis` pings when `REDIS_URL` is set and the `redis` package is installed.
