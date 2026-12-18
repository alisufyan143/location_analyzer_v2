# Location Analyzer v4

**UK postcode → calibrated QSR sales forecast**

Offline UK geospatial features, a SciPy-weighted meta-ensemble, FastAPI serving, and a React map dashboard — packaged with PostgreSQL and Docker Compose.

**Live product flow:** enter a postcode (and optional brand / date range) → resolve demographics, transport, and POIs → forecast **daily / weekly / monthly £ sales** → explore results on a Leaflet map and charts.

Predictions are **model-raw** (no post-hoc £ pads or competitor-brand averaging).

---

## Why this project exists

Inherited a fragile, scraper-dependent pipeline and incomplete sales history. Rebuilt the stack so the sales team could trust inputs and forecasts:

| Phase | What happened |
|-------|----------------|
| **Ship early** | First usable XGBoost model so the team had something to work with |
| **Ground truth** | CRM scrape for **17 restaurants** (folder layout: name–postcode → year → month); treated as authority over fabricated rows |
| **Data hygiene** | Found **12k+ missing**, **2k+ duplicate**, **1k+ fabricated** rows; merge protocol: verify → backup → validate → ingest → verify; **DVC** for versions |
| **Offline geo** | Replaced live CrystalRoof / Doogal-style scrapers with UK census & related sources for **1.7M+ postcodes** (England, Wales, Scotland, NI) |
| **ML** | Time-based hold-out, train-only transforms, six model families + Optuna, **Monte Carlo / SciPy meta-weights**, XAI-led recalibration with the sales team |
| **Product** | FastAPI + React + map; **SQLite → PostgreSQL**; Docker Compose for a lean, deployable stack |

**Calibration note:** early models looked “accurate” for the wrong reasons (e.g. overweighting unemployment). After XAI and business review, duplicate drivers were cut, proxies (footfall / education density) and calendar features (Ramadan, Eid, Christmas, payday, etc.) were added. R² dropped; forecasts aligned better with how the business actually works.

---

## Stack at a glance

| Layer | Choice |
|--------|--------|
| UI | React (Vite), Recharts, Leaflet + OpenStreetMap |
| API | FastAPI, modular `PredictService` |
| ML | V4 meta-ensemble: ExtraTrees ~47%, TabNet ~46%, CatBoost ~6% (other members pruned, kept on disk) |
| Features | Offline `UnitedResolver` / Scotland path over Postgres `geo.*` |
| DB | PostgreSQL + PostGIS — schemas `app` (cache/UI) and `geo` (reference) |
| Artifacts | DVC (models, training masters, legacy reload sources) |
| Run | **Docker Compose** (postgres, redis, migrate, api, frontend) |

Repo: [alisufyan143/location_analyzer_v4](https://github.com/alisufyan143/location_analyzer_v4)

---

## Architecture (one picture)

```text
Browser (React :5173)
    │  POST /predict
    ▼
FastAPI (Compose :8001)
    ├─ app.* cache  ──► hit: reuse features
    ├─ geo.* resolve ─► miss: UnitedResolver (E/W/NI/Scotland)
    ├─ branch maturity + calendar row per day
    └─ V4 preprocessor + meta-ensemble → £ series + map lat/lng
         ▲
    models/v4 (DVC)     PostgreSQL (app + geo + PostGIS)
```

Style: **modular monolith** (not a microservice mesh). Clear modules so containers can scale later.

Deeper walkthrough: [`docs/COMPLETE_SYSTEM_OVERVIEW.md`](docs/COMPLETE_SYSTEM_OVERVIEW.md)

---

## Quick start (Docker Compose)

Requires [Docker Desktop](https://www.docker.com/products/docker-desktop/) (or Docker Engine + Compose). Copy `.env.example` → `.env` if needed. Compose resolves `postgres` / `redis` by service name.

```powershell
# Windows: ensure Docker CLI is on PATH if needed
# $env:Path = "$env:LOCALAPPDATA\Programs\DockerDesktop\resources\bin;" + $env:Path

docker compose --env-file .env up -d
```

| URL | Role |
|-----|------|
| http://127.0.0.1:5173/ | UI |
| http://127.0.0.1:8001/health | API health |
| http://127.0.0.1:8001/docs | OpenAPI |

**Stop** (keeps DB volume):

```powershell
docker compose --env-file .env down
```

Do **not** use `down -v` unless you intend to wipe the Compose Postgres volume.

### Models

```bash
dvc pull   # or ensure models/v4 exists for the API volume mount
```

ML pins that match trained artifacts are in `requirements-api.txt` (`scikit-learn==1.8.0`, `category-encoders==2.6.3`). Loose upgrades break the pickled preprocessor.

### Geo data

Alembic creates schema only. Load `app`/`geo` once (dump/restore from a filled DB, or `scripts/db/migrate_uk_master_to_postgres.py`). See [`docs/database_design.md`](docs/database_design.md) and [`docs/deploy_compose_vm.md`](docs/deploy_compose_vm.md).

---

## Dev without Compose (optional)

```bash
conda activate location_analyzer_v3
set PYTHONPATH=src
python -m uvicorn src.location_analyzer.api.main:app --host 127.0.0.1 --port 8000 --reload

cd frontend && npm install && npm run dev -- --host
```

Point `DATABASE_URL` at local Postgres. Useful for hot-reload; Compose is the supported product path.

---

## Repository map

```text
frontend/                      React SPA
src/location_analyzer/
  api/                         HTTP + deps
  application/                 PredictService (use-case)
  pipeline/                    Offline feature assembly
  data/                        ORM, repository, geo resolvers
  ml/                          V4 PredictionService
models/v4/                     Ensemble + preprocessor (DVC)
alembic/                       Schema migrations
scripts/db/                    Migrate / validate helpers
docs/                          Design + system overview
.github/workflows/             CI / CD scaffolding
```

---

## Skills this demonstrates

- Dirty CRM/Excel → governed merge protocol and DVC  
- Offline feature store vs brittle live scrapers at inference  
- Time-series ML discipline (hold-out, train-only transforms, Optuna, meta-ensemble)  
- XAI + stakeholder loop (calibration over vanity metrics)  
- Full stack: FastAPI, React, Postgres/PostGIS, Docker Compose, CI scaffolding  

---

## Docs

| Doc | Contents |
|-----|----------|
| [COMPLETE_SYSTEM_OVERVIEW.md](docs/COMPLETE_SYSTEM_OVERVIEW.md) | Full system research brief (Gemini / agents) + project evolution |
| [architecture.md](docs/architecture.md) | Module map |
| [database_design.md](docs/database_design.md) | `app` / `geo` |
| [deploy_compose_vm.md](docs/deploy_compose_vm.md) | VM / Compose runbook |
| [dvc_workflow.md](docs/dvc_workflow.md) | Artifacts + Alembic |
| [testing.md](docs/testing.md) / [cicd.md](docs/cicd.md) | Tests and pipelines |
