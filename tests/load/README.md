# Load test stubs (Phase 3)

Baseline stubs for production capacity checks. They are **not** run in CI by default.

## Option A — k6

Install: https://k6.io/docs/get-started/installation/

```bash
# Against local API
k6 run tests/load/k6_baseline.js

# Against a staging/prod URL
BASE_URL=https://api.example.com k6 run -e BASE_URL=https://api.example.com tests/load/k6_baseline.js
```

Default profile: 5 VUs for 30s hitting `GET /health` (and optionally `POST /predict` when `ENABLE_PREDICT=1`).

## Option B — Locust

```bash
pip install locust
locust -f tests/load/locustfile.py --host http://127.0.0.1:8000
# Open http://localhost:8089 — start with ~5 users, spawn rate 1
```

## Notes

- Prefer health-only traffic first; enable `/predict` only against environments that can absorb scraper/ML load.
- Do not point aggressive load at production without approval.
- Coordinate with Phase 1/2 once Redis/Postgres pooling is tuned.
