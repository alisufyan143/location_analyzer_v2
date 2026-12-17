# Monitoring (Phase 4)

## `/health` (implemented)

`GET /health` returns:

| Field | Values | Notes |
|-------|--------|-------|
| `status` | `healthy` \| `degraded` \| `unhealthy` | healthy = model + db ok; degraded = model up, db not ok; unhealthy = model missing |
| `model_loaded` | bool | `app.state.model_service is not None` |
| `model_version` | string \| null | Currently `"v4"` when loaded |
| `db` | `ok` \| `error` \| `unknown` | `SELECT 1` via lifespan engine |
| `redis` | `ok` \| `error` \| `not_configured` | Placeholder until Phase 2 caching |

Phase 1 agents rewriting `main.py` should **preserve these keys** (see comments in `src/location_analyzer/api/main.py`).

## `/metrics` (minimal middleware)

Implemented in `src/location_analyzer/api/metrics.py` via `attach_metrics(app)`:

- `GET /metrics` — Prometheus text exposition (`http_requests_total`, latency sum/count)
- Process-local counters (fine for single-worker VM demos)

Optional upgrade later:

```bash
pip install prometheus-fastapi-instrumentator
# Then replace attach_metrics with Instrumentator().instrument(app).expose(app)
```

## Prometheus + Grafana (optional Compose)

Add alongside the API when you want dashboards (not required for CI):

```yaml
# snip — optional services for docker-compose.monitoring.yml
services:
  prometheus:
    image: prom/prometheus:v2.54.1
    volumes:
      - ./deploy/prometheus.yml:/etc/prometheus/prometheus.yml:ro
    ports:
      - "9090:9090"

  grafana:
    image: grafana/grafana:11.2.0
    ports:
      - "3000:3000"
    environment:
      GF_SECURITY_ADMIN_PASSWORD: admin
```

Example scrape config (`deploy/prometheus.yml`):

```yaml
global:
  scrape_interval: 15s

scrape_configs:
  - job_name: location-analyzer-api
    metrics_path: /metrics
    static_configs:
      # Compose network DNS name for the API service
      - targets: ["api:8000"]
```

Grafana: add Prometheus datasource `http://prometheus:9090`, panel on `rate(http_requests_total[5m])` and `/health` blackbox if desired.

## What to alert on (starter)

- `/health` status `unhealthy` for > 2 minutes
- `db == error`
- Elevated `http_requests_total{status="5xx"}` rate
- (Later) Redis down once Phase 2 lands
