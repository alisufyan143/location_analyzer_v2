# Docker deployment

The SQLite-era two-container guide is obsolete. Runtime is **PostgreSQL + PostGIS** only.

**Use the Phase 2 VM runbook:** [`docs/deploy_compose_vm.md`](deploy_compose_vm.md)

Quick production start:

```bash
cp .env.example .env   # set POSTGRES_PASSWORD, DATABASE_URL host=postgres
dvc pull models/v4
docker compose -f docker-compose.yml --env-file .env up -d --build
```

- UI: `http://<host>/`
- API health: `http://<host>:8000/health` (or `/health` via nginx)
- Scale: `docker compose -f docker-compose.yml --env-file .env up -d --scale api=2`

## Smoke / CI / monitoring (Phase 3–4)

```bash
BASE_URL=http://127.0.0.1:8000 ./scripts/smoke_prod.sh
# Windows: .\scripts\smoke_prod.ps1
```

- Testing markers & local CI gate: [`docs/testing.md`](testing.md)
- GitHub Actions CI + VM CD skeleton: [`docs/cicd.md`](cicd.md)
- `/health`, `/metrics`, Prometheus scrape sample: [`docs/monitoring.md`](monitoring.md)
