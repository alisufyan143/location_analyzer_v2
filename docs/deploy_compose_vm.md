# Deploy Location Analyzer on a single VM (Docker Compose)

Production-oriented runbook for Phase 2 Compose: **PostGIS + Redis + Alembic migrate + API + frontend (nginx)**.

Predictions are **offline** (Postgres `geo`/`app` + `models/v4`). The API image does **not** include Playwright or browsers.

## Architecture (Compose services)

| Service | Image / build | Role |
|---------|---------------|------|
| `postgres` | `postgis/postgis:16-3.4` | App + geo data (named volume `location_analyzer_pgdata`) |
| `redis` | `redis:7-alpine` | Cache / rate-limit ready (`REDIS_URL`) |
| `migrate` | same as API | One-shot `alembic upgrade head` |
| `api` | `Dockerfile` (multi-stage) | FastAPI / Uvicorn, `PYTHONPATH=/app/src` |
| `frontend` | `frontend/Dockerfile` | Vite build → nginx; proxies `/predict`, `/health`, `/export-plot`, `/docs` → `api` |

Production compose file has **no source bind-mounts**. Models are a **read-only host path** (DVC artifacts), not application source.

Local binds live in `docker-compose.override.yml` (auto-merged by `docker compose`). On a VM, always pin the production file:

```bash
docker compose -f docker-compose.yml --env-file .env up -d --build
```

## 1. VM prerequisites

- Ubuntu 22.04+ (or similar) with ≥ **16 GB RAM**, ≥ **40 GB** free disk (geo DB + models ≈ 1–2 GB+)
- Open ports: **80** (UI + proxied API), optionally **8000** (direct API)
- Git, and network access to your Git remote + DVC storage

### Install Docker Engine + Compose plugin

```bash
# Official convenience script (or follow https://docs.docker.com/engine/install/)
curl -fsSL https://get.docker.com | sh
sudo usermod -aG docker "$USER"
# log out/in, then:
docker version
docker compose version
```

### Install DVC (for model pull)

```bash
sudo apt-get update && sudo apt-get install -y python3-pip
pip3 install --user 'dvc[s3]'   # or plain `dvc` if remote is local/SSH
export PATH="$HOME/.local/bin:$PATH"
```

Configure the DVC remote to match your team (see `docs/dvc_workflow.md`). On this project the default remote was a local Windows path; on a Linux VM point `.dvc/config` (or `dvc remote modify`) at shared object storage / a synced directory.

## 2. Clone and configure

```bash
git clone <YOUR_REPO_URL> Location-Analyzer-Prediction-
cd Location-Analyzer-Prediction-

cp .env.example .env
chmod 600 .env
```

Edit `.env` at minimum:

```env
POSTGRES_USER=postgres
POSTGRES_PASSWORD=<strong-random>
POSTGRES_DB=location_analyzer
DATABASE_URL=postgresql://postgres:<strong-random>@postgres:5432/location_analyzer
REDIS_URL=redis://redis:6379/0
MODELS_V4_HOST_PATH=./models/v4
FRONTEND_PUBLISH_PORT=80
API_PUBLISH_PORT=8000
UVICORN_WORKERS=1
```

`DATABASE_URL` **must** use hostname `postgres` inside Compose (not `localhost`).

## 3. Pull ML artifacts (`models/v4`)

```bash
dvc pull models/v4
ls models/v4   # need preprocessor, et_model, tabnet_model.zip, ensemble_weights.json (prod_* names also OK)
```

Compose mounts `${MODELS_V4_HOST_PATH}` → `/app/models/v4:ro`.

**Bake alternative (optional):** remove `models/` from `.dockerignore`, `COPY models/v4` in the Dockerfile, and drop the volume mount. Prefer the mount + `dvc pull` so image rebuilds stay small.

## 4. First boot

```bash
# Production: do NOT merge the local override
docker compose -f docker-compose.yml --env-file .env up -d --build
```

Order of operations Compose enforces:

1. `postgres` healthy (`pg_isready`)
2. `redis` healthy (`PING`)
3. `migrate` runs `alembic upgrade head` → exits 0
4. `api` starts (depends on migrate success + healthy postgres/redis)
5. `frontend` starts once `api` `/health` is healthy

Check:

```bash
docker compose -f docker-compose.yml ps
curl -fsS http://127.0.0.1:8000/health
curl -fsS http://127.0.0.1/nginx-health
# UI
curl -fsSI http://127.0.0.1/
# OpenAPI via nginx proxy
curl -fsSI http://127.0.0.1/docs
```

- UI: `http://<vm-ip>/`
- API docs (proxied): `http://<vm-ip>/docs`
- Direct API: `http://<vm-ip>:8000/docs` (if `API_PUBLISH_PORT` published)

## 5. Load geo data (one-time)

Alembic creates schemas/tables; it does **not** load UK reference rows.

After migrate succeeds, either:

- Restore a Postgres dump into the `pgdata` volume, or
- From a machine that can reach Postgres (port published on `127.0.0.1:5432` by default), run:

```bash
# Example: tunnel or run on the VM with DATABASE_URL pointed at localhost
export DATABASE_URL=postgresql://postgres:<password>@127.0.0.1:5432/location_analyzer
python scripts/db/migrate_uk_master_to_postgres.py   # if legacy SQLite goldens available
python scripts/db/validate_scale_readiness.py
```

See `docs/database_design.md` and `docs/dvc_workflow.md`.

## 6. Scale the API

Nginx resolves `api` via Docker DNS, so replicas work:

```bash
docker compose -f docker-compose.yml --env-file .env up -d --scale api=2 --no-recreate
```

Notes:

- Each replica loads the V4 ensemble into RAM — size the VM accordingly (≈2–4 GB per replica).
- Prefer horizontal scale (`--scale`) over high `UVICORN_WORKERS` when models are large.
- Postgres remains a single instance on this single-VM design.

## 7. Backup the Postgres volume

### Logical dump (recommended)

```bash
mkdir -p backups
docker compose -f docker-compose.yml exec -T postgres \
  pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Fc \
  > "backups/location_analyzer_$(date +%Y%m%d_%H%M%S).dump"
```

Restore:

```bash
docker compose -f docker-compose.yml exec -T postgres \
  pg_restore -U postgres -d location_analyzer --clean --if-exists \
  < backups/location_analyzer_YYYYMMDD_HHMMSS.dump
```

### Volume archive

```bash
docker run --rm \
  -v location_analyzer_pgdata:/var/lib/postgresql/data:ro \
  -v "$(pwd)/backups:/backups" \
  alpine tar czf /backups/pgdata_$(date +%Y%m%d).tar.gz -C /var/lib/postgresql/data .
```

Stop writers (`api`, `migrate`) before a cold volume copy.

## 8. Day-2 operations

```bash
# Logs
docker compose -f docker-compose.yml logs -f api
docker compose -f docker-compose.yml logs -f migrate

# Rebuild after code pull
git pull
dvc pull models/v4   # if model revision changed
docker compose -f docker-compose.yml --env-file .env up -d --build

# Migrations only
docker compose -f docker-compose.yml --env-file .env run --rm migrate
```

## 9. Local development (override)

On a developer machine, plain `docker compose up --build` merges `docker-compose.override.yml` (source mounts, ports `5173` / `8000`).

```bash
cp .env.example .env
dvc pull models/v4
docker compose up --build
```

## Troubleshooting

| Symptom | Check |
|---------|--------|
| `migrate` fails | `DATABASE_URL` host = `postgres`; password URL-encoded if special chars; `docker compose logs migrate` |
| `api` unhealthy / `model_loaded: false` | `ls models/v4`; `MODELS_V4_HOST_PATH`; container logs for ensemble load errors |
| `/predict` 502 from UI | `api` healthy? `docker compose ps`; nginx → `api:8000` |
| OOM kills | Lower `--scale`, set `UVICORN_WORKERS=1`, raise VM RAM / compose memory limits |
| SQLite errors | Runtime rejects `sqlite://` — fix `.env` / remove old compose overrides |

## Security notes

- Change `POSTGRES_PASSWORD`; do not commit `.env`.
- Postgres/Redis are bound to `127.0.0.1` in production compose; public entry is frontend `:80`.
- No auth on `/predict` yet — put the VM behind a VPN, firewall, or edge auth if exposed.
