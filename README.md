# Location Analyzer v4

UK postcode → QSR-style sales forecast. FastAPI + React, offline geo features from PostgreSQL, V4 meta-ensemble inference.

## What it does

1. Resolve a UK postcode to demographics, transport, and POI distances (England/Wales, Scotland, NI).
2. Predict daily / weekly / monthly sales over a chosen date range with the V4 ensemble.
3. Show results on a React dashboard (Recharts + Leaflet).

Predictions are **model output only** — no post-hoc £ stimulus or competitor-brand averaging.

## Stack

| Layer | Tech |
|--------|------|
| API | FastAPI, Uvicorn |
| ML | ExtraTrees (~47%) + TabNet (~46%) + CatBoost (~6%); zero-weight members kept on disk |
| DB | **PostgreSQL** (+ PostGIS) — schemas `app` (cache/UI) and `geo` (UK reference data) |
| Artifacts | **DVC** local remote (`D:\dvc-storage\location-analyzer`) |
| UI | Vite + React; map tiles = OpenStreetMap (no map API key) |
| Env | Conda `location_analyzer_v3` (PyTorch / CUDA) |

SQLite (`uk_master.db`) is **not** used at runtime. It may still exist under DVC as a legacy re-load source for `scripts/db/migrate_uk_master_to_postgres.py`.

## Layout

```text
├── frontend/                 # React (Vite)
├── src/location_analyzer/
│   ├── api/                  # FastAPI routes + schemas
│   ├── ml/                   # V4 PredictionService
│   ├── data/                 # ORM (app), UnitedResolver / ScotlandResolver (geo)
│   └── pipeline/             # Feature assembly
├── models/v4/                # Ensemble weights (DVC)
├── alembic/                  # Postgres migrations
├── scripts/db/               # Inventory, migrate, validate helpers
├── docs/database_design.md   # app/geo design notes
└── docs/dvc_workflow.md      # DVC + Alembic workflow
```

## Prerequisites

- Windows (current setup), PostgreSQL 19 + PostGIS
- Conda env `location_analyzer_v3`
- Node.js 18+
- GPU optional but recommended for TabNet; CPU works for smaller batches

## Setup

```bash
conda activate location_analyzer_v3
dvc pull   # models, Dataset, training CSV, legacy uk_master if needed
```

`.env` (do not commit):

```env
DATABASE_URL=postgresql://postgres:YOUR_PASSWORD@localhost:5432/location_analyzer
```

Apply schema (fresh DB):

```bash
alembic upgrade head
```

If geo tables are empty, load from legacy SQLite once:

```bash
python scripts/db/validate_migration_compat.py
python scripts/db/migrate_uk_master_to_postgres.py
python scripts/db/validate_scale_readiness.py
```

Details: [`docs/database_design.md`](docs/database_design.md), [`docs/dvc_workflow.md`](docs/dvc_workflow.md).

## Run

**Backend** (port **8000**):

```bash
# from repo root
set PYTHONPATH=src
python -m uvicorn src.location_analyzer.api.main:app --host 127.0.0.1 --port 8000 --reload
```

**Frontend** (port **5173**):

```bash
cd frontend
npm install   # first time
npm run dev -- --host
```

- UI: http://localhost:5173/
- API: http://127.0.0.1:8000/
- Docs: http://127.0.0.1:8000/docs

Optional tunnel:

```bash
ngrok http 5173 --host-header="localhost:5173"
```

Vite proxies `/predict` to the API when using the default config.

## Request flow (simplified)

1. **Cache** — load features from Postgres `app` if present (unless `force_refresh`).
2. **Resolve** — otherwise build features via `UnitedResolver` / Scotland path against `geo.*`.
3. **Maturity** — known branches use `app.branch_maturity` (`brand_key` + postcode); unknown use request/default days.
4. **Forecast** — one feature row per day for the **inferred brand**; V4 ensemble → daily / weekly / monthly series.
5. **Respond** — JSON for the React UI (map pin uses returned lat/lng).

## Hardware (practical)

- **RAM**: 16 GB comfortable for API + geo DB on one machine  
- **Disk**: several GB for models + Postgres geo (~postcodes / transport / amenities)  
- **GPU**: helpful for TabNet; not mandatory for single-postcode demos  

## Notes

- Runtime **rejects** `sqlite://` `DATABASE_URL`s — use PostgreSQL only.
- Leaflet previously used CARTO dark tiles; those now require a CARTO API key. The UI uses OSM tiles + CSS dark invert instead.
