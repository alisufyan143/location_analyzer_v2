# Testing guide (Phase 3)

## Markers

Declared in `pyproject.toml`:

| Marker | Purpose |
|--------|---------|
| `unit` | Fast, isolated (no DB / network / model artifacts) |
| `integration` | Needs PostgreSQL (or other local services) |
| `api` | FastAPI TestClient contract tests |
| `e2e` | End-to-end API flows |
| `slow` | Long-running (deselect in CI) |
| `live` | Hits live websites / scrapers |

## Layout

```text
tests/
  conftest.py              # path bootstrap + require_postgres
  unit/                    # new unit contracts (e.g. PredictionService mock)
  api/                     # health / API schema checks
  load/                    # k6 + Locust stubs (not CI)
  test_config.py           # @unit
  test_exceptions.py       # @unit
  test_cache.py            # @unit
  test_logging.py          # @unit
  test_api.py              # @api (predict marked @slow)
  test_database.py         # @integration @slow — Postgres only
  test_e2e.py              # @e2e @slow — skips sqlite
  test_scrapers.py         # @live @slow
```

Existing top-level modules were **not** force-moved (avoid import/path breakage). New suites live under `unit/` and `api/`.

## Run locally (same as CI)

```bash
# Install
pip install -e ".[dev]"

# Lint
ruff check src tests

# Default PR gate — exclude slow + live
pytest -m "not slow and not live" -q

# Unit only
pytest -m unit -q

# Integration (requires DATABASE_URL=postgresql://...)
pytest -m integration -q

# API contract
pytest -m api -q
```

Postgres-only: `test_database.py` and `test_e2e.py` use `require_postgres` / skip sqlite.

## Smoke (staging / prod)

```bash
# Bash
BASE_URL=http://127.0.0.1:8000 ./scripts/smoke_prod.sh
PREDICT=1 POSTCODE="SW1A 1AA" ./scripts/smoke_prod.sh

# PowerShell
.\scripts\smoke_prod.ps1
$env:PREDICT="1"; .\scripts\smoke_prod.ps1
```

## Load stubs

See [`tests/load/README.md`](../tests/load/README.md) for k6 and Locust.

## Coordination

- **Phase 1**: Keep `/health` keys (`status`, `model_loaded`, `model_version`, `db`, `redis`) if rewriting `main.py`.
- **Phase 2**: Integration tests may grow Redis fixtures once caching lands; mark them `integration` / `slow`.
