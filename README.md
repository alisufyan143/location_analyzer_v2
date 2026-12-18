# Location Analyzer v4

**Type a UK postcode → get a daily / weekly / monthly £ sales forecast for a QSR site.**

Built end-to-end for a real sales team: clean the data, replace broken web scrapers, train a calibrated ensemble, and ship a map dashboard they can actually use.

Repo: [alisufyan143/location_analyzer_v4](https://github.com/alisufyan143/location_analyzer_v4)

---

## Demo

<!--
GitHub README note:
- Relative <video src="assets/..."> is stripped by GitHub and will NOT play inline.
- Inline playback needs a user-attachments CDN URL (Edit README on github.com → drag this MP4 in).
- This file is ~4.7MB (under the 10MB free-plan upload limit) so drag-and-drop works.
-->

[![Location Analyzer demo — click to open the video](assets/demo-poster.jpg)](assets/location-analyzer-demo.mp4)

**[▶ Watch demo (MP4, ~4.7 MB)](assets/location-analyzer-demo.mp4)** · 18s · 1920×1032 · recompressed with ffmpeg (CRF 18, same resolution)

**What you see:** enter a postcode → offline demographics & map → predicted £ sales over time → charts (no live website scraping).

---

## What this system does

1. Looks up the postcode in a **local UK geo database** (demographics, income proxies, transport, POIs).  
2. Builds a row per day (brand maturity + calendar flags: Ramadan, Eid, Christmas, payday, …).  
3. Runs a **V4 meta-ensemble** and returns **model-raw** £ forecasts (no hidden “inflate by X%” pads).  
4. Shows results in a **React** UI (Leaflet map + charts). Optional HTML report export.

Example (local run, `BS2 8JP`, Jan–Mar 2026): **~£1,044 average predicted sales per day** across 90 days (range roughly £865–£1,361).

---

## Results that matter

| Area | Outcome |
|------|---------|
| **Ensemble error** | Robust Monte-Carlo blend ≈ **£227 MAE** on the validation setup used in the notebook |
| **Serving blend** | **TabNet ~51.8%** + **ExtraTrees ~48.2%** (RF / XGB / CatBoost / LightGBM pruned to ~0%) |
| **Models trained** | Six families (RF, ExtraTrees, XGBoost, LightGBM, CatBoost, TabNet) + Optuna tuning |
| **Ground truth** | CRM history for **17 restaurants** used as authority when fixing the training set |
| **Data cleaned** | **12k+** missing rows · **2k+** duplicates · **1k+** fabricated rows removed or repaired |
| **Offline geo** | **1.7M+** UK postcodes (England, Wales, Scotland, NI) — inference does **not** depend on live scrapers |
| **Product** | FastAPI + React + PostgreSQL/PostGIS + Docker Compose (UV-built lean API image) |

Predictions are **honest model output** — no competitor-brand averaging and no post-hoc £ stimulus.

---

## The hard work (story in plain English)

This did not start as a clean Kaggle notebook.

| Step | What I did |
|------|------------|
| **1. Ship something usable** | First XGBoost model so sales could work while the data was still messy |
| **2. Rebuild ground truth** | Automated CRM pull (restaurant → year → month folders); **17 sites** treated as truth |
| **3. Fix the training set** | Found missing, duplicate, and made-up rows; merge rule: verify → backup → validate → ingest → verify; versions with **DVC** |
| **4. Kill brittle scrapers** | Replaced live CrystalRoof / Doogal-style calls with a **census-backed offline geo DB** |
| **5. Train properly** | Time hold-out (not random shuffle), train-only transforms, six learners, Optuna, SciPy / Monte Carlo **meta-weights** |
| **6. Recalibrate with XAI + sales** | Models looked “right” for the wrong reasons (e.g. unemployment overweight). Cut bad drivers; added footfall / education-density proxies and calendar features. **R² fell; business trust went up** — on purpose |
| **7. Ship a product** | React map UI, FastAPI, SQLite → **Postgres**, Compose stack, slim **UV** Docker images |

One sentence: *data truth → offline features → calibrated ensemble → something you can demo and deploy.*

---

## How it fits together

```text
Browser (React)
    │  POST /predict
    ▼
FastAPI
    ├─ cache in Postgres (app.*)
    ├─ miss → offline geo resolve (geo.*)
    ├─ maturity + calendar features
    └─ V4 ensemble (TabNet + ExtraTrees) → £ series + map pin
         ▲
    models/v4          PostgreSQL + PostGIS
```

**Style:** modular monolith (one API, clear packages) — not a microservice maze.

Full technical brief: [`docs/COMPLETE_SYSTEM_OVERVIEW.md`](docs/COMPLETE_SYSTEM_OVERVIEW.md)

---

## Stack

| Layer | Choice |
|--------|--------|
| UI | React (Vite), Recharts, Leaflet + OpenStreetMap |
| API | FastAPI + `PredictService` |
| ML | Meta-ensemble: TabNet + ExtraTrees (others pruned) |
| Features | Offline `UnitedResolver` / Scotland path |
| DB | PostgreSQL + PostGIS (`app` + `geo`) |
| Artifacts | DVC |
| Run | Docker Compose (postgres, redis, migrate, api, frontend) · UV builds |

---

## Quick start (Docker Compose)

Needs [Docker Desktop](https://www.docker.com/products/docker-desktop/). Copy `.env.example` → `.env` if needed.

```powershell
$env:DOCKER_BUILDKIT = "1"
docker compose --env-file .env up -d --build
```

| URL | Role |
|-----|------|
| http://127.0.0.1:5173/ | UI |
| http://127.0.0.1:8001/health | API health |
| http://127.0.0.1:8001/docs | OpenAPI |

Stop (keeps your Postgres data volume):

```powershell
docker compose --env-file .env down
```

Do **not** use `down -v` unless you want to wipe `location_analyzer_pgdata`.

**Models:** ensure `models/v4` is present (`dvc pull` or your trained artifacts).  
**Pins:** `scikit-learn==1.6.1`, `category-encoders==2.6.3` (must match training pickles).

### Local uvicorn (optional)

Compose Postgres is on **localhost:5433**. `.env` is set for host runs:

```powershell
conda activate location_analyzer_v3
$env:PYTHONPATH = "src"
uvicorn location_analyzer.api.main:app --host 127.0.0.1 --port 8000 --reload
```

```powershell
cd frontend
npm install
npm run dev -- --host
```

---

## Repo map

```text
frontend/                 React SPA
src/location_analyzer/    API, PredictService, geo, ML
models/v4/                Ensemble + preprocessor
assets/                   Demo video
alembic/                  Schema migrations
docs/                     Deep design docs
.github/workflows/        CI scaffolding
```

---

## What this shows on a CV / interview

- Turning **dirty CRM/Excel** into a governed training set (and owning the merge protocol)  
- Replacing **live scrapers** with an **offline geospatial feature layer**  
- **Time-series ML** done properly: hold-out, Optuna, meta-ensemble, XAI + stakeholder recalibration  
- Shipping **full stack**: FastAPI, React, PostGIS, Docker Compose, UV-slim images  

---

## Docs

| Doc | Contents |
|-----|----------|
| [COMPLETE_SYSTEM_OVERVIEW.md](docs/COMPLETE_SYSTEM_OVERVIEW.md) | Full system brief + project evolution |
| [architecture.md](docs/architecture.md) | Module map |
| [database_design.md](docs/database_design.md) | `app` / `geo` |
| [deploy_compose_vm.md](docs/deploy_compose_vm.md) | VM / Compose runbook |
| [dvc_workflow.md](docs/dvc_workflow.md) | Artifacts |
| [testing.md](docs/testing.md) / [cicd.md](docs/cicd.md) | Tests & CI |
