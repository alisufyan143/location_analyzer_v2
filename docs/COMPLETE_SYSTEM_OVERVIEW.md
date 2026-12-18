# Location Analyzer v4 — Complete System Overview

**Document purpose:** Exhaustive research reference for the current system (architecture, behavior, data, ML, UI, ops, legacy debt).  
**Audience:** Humans or external research tools (e.g. Gemini).  
**As-of:** April 2026 (local codebase state).  
**Product version:** API `2.0.0` (`location-analyzer` in `pyproject.toml`).  
**Primary repo:** `https://github.com/alisufyan143/location_analyzer_v4`  
**Local workspace:** `D:\Location-Analyzer-Prediction-`

> **Runtime truth vs docs drift:** Prefer this document and `docs/database_design.md` over older `docs/database_schema.md`, root `.env.example`, and `docker-compose.yml` where they disagree. Runtime **rejects SQLite**; production path is **PostgreSQL + PostGIS**.

---

## Table of contents

1. [Executive summary](#1-executive-summary)
2. [Problem statement and product scope](#2-problem-statement-and-product-scope)
3. [High-level architecture (HLD)](#3-high-level-architecture-hld)
4. [Technology stack](#4-technology-stack)
5. [Repository layout](#5-repository-layout)
6. [Runtime components](#6-runtime-components)
7. [End-to-end workflows](#7-end-to-end-workflows)
8. [API specification (LLD)](#8-api-specification-lld)
9. [Feature resolution (geo layer LLD)](#9-feature-resolution-geo-layer-lld)
10. [Application data layer (app schema LLD)](#10-application-data-layer-app-schema-lld)
11. [Machine learning system (LLD)](#11-machine-learning-system-lld)
12. [Frontend system](#12-frontend-system)
13. [Configuration and environment](#13-configuration-and-environment)
14. [DVC and artifacts](#14-dvc-and-artifacts)
15. [Database migrations and ETL](#15-database-migrations-and-etl)
16. [Offline scripts and research tooling](#16-offline-scripts-and-research-tooling)
17. [Testing](#17-testing)
18. [Containerization and deployment (current state)](#18-containerization-and-deployment-current-state)
19. [Security and operational posture](#19-security-and-operational-posture)
20. [Known inconsistencies and technical debt](#20-known-inconsistencies-and-technical-debt)
21. [Glossary](#21-glossary)
22. [Appendix — key file index](#22-appendix--key-file-index)

---

## 1. Executive summary

**Location Analyzer v4** is a UK postcode → QSR (quick-service restaurant) **sales forecasting** product.

A user enters a UK postcode (and optionally a branch/brand and date range) in a React dashboard. A FastAPI backend:

1. Loads or builds **location features** (demographics, transport, POI distances, display panels).
2. Expands a **calendar-aware feature row per day** in the forecast window.
3. Runs a **V4 meta-ensemble** (TabNet + ExtraTrees; other members pruned by near-zero weights).
4. Returns **daily / weekly / monthly £ sales** series plus map coordinates and rich display data.

**Architectural style today:** **Modular monolith** — one FastAPI process owns HTTP, feature resolution, ML inference, and persistence. Separate React SPA. Single PostgreSQL database with schemas `app` (cache/UI) and `geo` (UK reference data + PostGIS).

**Not microservices.** Large artifacts (models, legacy SQLite dumps, training CSV) are tracked with **DVC** (local remote).

**Critical behavioral contract:** Predictions are **model-raw**. Post-hoc £ stimulus, inflation pads, and competitor-brand averaging have been **removed**. API still accepts deprecated `inflate_*` fields but **ignores** them. V4 CPI scaling is hard-disabled (multiplier = 1.0).

---

## 2. Problem statement and product scope

### In scope

| Capability | Description |
|------------|-------------|
| Postcode resolve | England/Wales, Scotland, Northern Ireland via offline geo DB |
| Sales forecast | Daily/weekly/monthly £ over user date range |
| Brand context | Infer brand from branch name or override; maturity for `Days_Since_Open` |
| Situational flags | Logistics strike / delivery crackdown simulation |
| Dashboard | Map pin, charts, demographics/amenities/occupation/affluence panels |
| Export | Client PDF; server Bokeh HTML via `/export-plot` |

### Out of scope (current product)

- Online live web scraping for production predictions (pipeline is offline-first)
- Training-as-a-service / AutoML UI
- Multi-tenant auth / billing
- Real-time streaming predictions
- AWS/K8s production mesh (planned later; Compose still SQLite-era today)

### Supported brands (production IDs via `BrandMatcher`)

```
Pepe's | Rio's | Maeme's | Galos | Grill Peri Peri | Grillo | Jojo's | Unknown
```

Matching heuristics: substring keys `pepe`, `rio`, `maeme`, `galo`, `grill peri`, `grillo`, `jojo`.

---

## 3. High-level architecture (HLD)

### 3.1 Style

| Dimension | Choice |
|-----------|--------|
| Application style | Modular monolith (backend) + SPA (frontend) |
| Deployables today | 2 processes: Uvicorn API + Vite/nginx UI |
| Data store | 1× PostgreSQL (`location_analyzer`) |
| Schema split | `app` (OLTP/cache) + `geo` (read-heavy reference) + PostGIS |
| Model serving | In-process eager load at API lifespan |
| Artifact store | DVC local remote `D:\dvc-storage\location-analyzer` |

### 3.2 Context diagram

```text
┌─────────────┐     HTTP/JSON      ┌──────────────────────────────┐
│  React SPA  │ ─────────────────► │  FastAPI (modular monolith)  │
│  Vite :5173 │ ◄───────────────── │  Uvicorn :8000               │
└─────────────┘   predict JSON     │                              │
                                   │  ┌────────┐  ┌─────────────┐ │
                                   │  │ routes │→ │ pipeline    │ │
                                   │  └────────┘  │ resolver    │ │
                                   │       │      └──────┬──────┘ │
                                   │       ▼             │        │
                                   │  ┌────────┐         │        │
                                   │  │ V4 ML  │         ▼        │
                                   │  │ensemble│   PostgreSQL     │
                                   │  └───┬────┘   app.* / geo.*  │
                                   │      │              ▲        │
                                   └──────┼──────────────┼────────┘
                                          │              │
                                   models/v4 (DVC)   Alembic + ETL
```

### 3.3 Logical layers (package map)

```text
src/location_analyzer/
├── api/          # HTTP adapters (FastAPI routes, Pydantic schemas)
├── pipeline/     # Inference orchestration (offline feature assembly)
├── data/         # ORM, repository, resolvers, file cache, engine
├── ml/           # V4 PredictionService (+ legacy V3 unused by API)
├── utils/        # BrandMatcher, CalendarUtility
├── scrapers/     # LEGACY — still packaged; NOT on hot path
├── config.py     # Pydantic Settings
├── exceptions.py
└── logging_config.py
```

### 3.4 Request path (simplified HLD)

```text
Browser → POST /predict
  → Cache lookup (app.*)
  → miss: UnitedResolver (geo.*) via InferencePipeline
  → optional persist to app.*
  → for each day: static ⊕ calendar ⊕ brand ⊕ maturity
  → V4 preprocessor + ensemble → £ series
  → PredictResponse JSON → React map + charts
```

### 3.5 Scalability characteristics (current)

| Strength | Limitation |
|----------|------------|
| Offline geo avoids scraper latency | Single process holds ML models in RAM/GPU |
| DB cache (30-day TTL) cuts resolve cost | Fat `routes.py` owns orchestration |
| PostGIS-ready geo schema | Dual DB drivers (SQLAlchemy + psycopg2) |
| DVC for large blobs | Compose still points at SQLite (broken vs code) |
| Horizontal scale *possible* later via Compose replicas | No auth, Redis, or metrics yet |

---

## 4. Technology stack

| Layer | Technology |
|-------|------------|
| Language | Python ≥3.10 (dev often 3.11 conda `location_analyzer_v3`) |
| API | FastAPI, Uvicorn |
| Validation | Pydantic v2 / pydantic-settings |
| ORM | SQLAlchemy 2.x |
| Migrations | Alembic |
| Geo DB client (resolvers) | psycopg2 + RealDictCursor |
| Database | PostgreSQL 19 + PostGIS (local) |
| ML | scikit-learn, joblib, pytorch-tabnet; ExtraTrees + TabNet served; CatBoost/XGB/LGB/RF optional on disk (pruned) |
| FE | React 19, Vite 7, axios, Leaflet/react-leaflet, Recharts, html2canvas, jspdf, lucide-react |
| Map tiles | OpenStreetMap (`tile.openstreetmap.org`) + CSS dark invert |
| Artifacts | DVC (local remote) |
| Packaging | `pyproject.toml` / setuptools `src` layout |
| Containers | Dockerfile (API + Playwright — heavy), frontend multi-stage nginx; compose outdated |
| Optional tunnel | ngrok (dev) |

**Notable dependency gaps/quirks:** `pyproject.toml` lists scraping stack + `aiosqlite`; does not list `catboost` as a pip dep even though `prod_cat_model.joblib` is loaded when weight ≥ 0.005. GeoAlchemy not used — spatial columns exist; resolvers use lat/lon bbox + haversine.

---

## 5. Repository layout

```text
Location-Analyzer-Prediction-/
├── frontend/                 # React SPA
├── src/location_analyzer/    # Backend package
├── alembic/                  # Postgres migrations
├── models/v3/, models/v4/    # Ensembles (DVC)
├── data/                     # Processed CSVs, uk_data, scottish_data (DVC)
├── Dataset/                  # Sales Excel sources (DVC)
├── notebooks/                # ML pipeline notebook + forecast CSVs
├── scripts/                  # Ingest, repair, verify, db migrate (~180+ py files)
├── tests/                    # pytest suite
├── docs/                     # Design docs including THIS file
├── docker-compose.yml        # OUTDATED (SQLite)
├── Dockerfile                # API image (Playwright-heavy)
├── pyproject.toml
├── dvc.yaml                  # Stub registry
├── .dvc/                     # DVC config
└── README.md
```

---

## 6. Runtime components

### 6.1 API process bootstrap (`api/main.py`)

On lifespan startup:

1. `settings.paths.ensure_dirs()` — data/cache/plot/log dirs
2. `create_db_engine()` — **rejects** `sqlite://`
3. `init_db(engine)` — currently still `Base.metadata.create_all` (competes with Alembic; debt)
4. Attach `app.state.session_factory`
5. Load `PredictionService(model_dir=settings.ml.v4_models_dir)` → `app.state.model_service`

CORS: `allow_origins=["*"]` (open).

Endpoints registered:

| Method | Path | Handler |
|--------|------|---------|
| GET | `/` | Banner + links to docs/health |
| GET | `/health` | `{status, model_loaded}` |
| POST | `/predict` | Full forecast |
| POST | `/export-plot` | Bokeh HTML report |

### 6.2 Frontend process

- Dev: Vite on `:5173`, proxies `/predict` and `/export-plot` → `localhost:8000`
- Prod image: nginx serves static build; **must** bake `VITE_API_BASE_URL` or add reverse-proxy (currently nginx config does **not** proxy API)

### 6.3 Database

- Database name: `location_analyzer`
- Connection: `DATABASE_URL`
- `search_path`: engine uses `app,geo,public`; resolvers use `geo,app,public`
- Credentials historically local `postgres` / `root` (dev) — must not ship as production defaults

---

## 7. End-to-end workflows

### 7.1 Happy path — predict (cache miss)

```text
User submits postcode in PredictionForm
  → App.jsx axios POST /predict (timeout 300s)
  → ProcessingOverlay animates (~120s copy still says "Scraping…")
  → API Phase R1: cache miss
  → Phase R2: InferencePipeline → UnitedResolver.get_features + get_display_data
  → Phase R3: if demographics+transport valid → save_scraped_result
  → Phase R5: build date range; for each day predict £
  → Aggregate weekly (Mon weeks) + monthly (scale partial months)
  → Response: features, display_data, time_series
  → MapArea flies to lat/lng; ResultsPanel charts + panels
```

### 7.2 Happy path — predict (cache hit)

```text
R1: get_features_for_postcode → hit (TTL < 30 days, valid demographics+transport)
R1b: get_display_data
skip R2/R3
R5: same ML loop
source = "database_cache"
```

### 7.3 Force refresh

`force_refresh=true` bypasses R1 cache read; still may write R3 if validation passes.

### 7.4 Brand + maturity workflow

```text
brand = inferred_brand_override OR BrandMatcher(branch_name)
base_days = request.days_since_open if not None else 1000
  # NOTE: schema Field default is 730; FE sends 1000; routes None→1000
Query app.branch_maturity for postcode
  Prefer brand_key match via BrandMatcher on stored branch_name
  Else exact case-insensitive branch_name
If found:
  Days_Since_Open(day) = max(0, base_days + (day - last_known_date).days)
Else:
  Days_Since_Open(day) = max(0, base_days + (day - range_start).days)
```

### 7.5 Export workflows

- **PDF:** client-side `ReportLayout` + html2canvas + jspdf
- **HTML plot:** POST `/export-plot` with dates/sales/features/display → Bokeh HTML string/response

### 7.6 Local developer boot

```bash
conda activate location_analyzer_v3
dvc pull
# .env: DATABASE_URL=postgresql://...
alembic upgrade head   # if needed
set PYTHONPATH=src
python -m uvicorn src.location_analyzer.api.main:app --host 127.0.0.1 --port 8000 --reload

cd frontend && npm install && npm run dev -- --host
# UI http://localhost:5173/  API http://127.0.0.1:8000/docs
```

---

## 8. API specification (LLD)

### 8.1 `PredictRequest` (`api/schemas.py`)

| Field | Type | Default / constraint | Behavior |
|-------|------|----------------------|----------|
| `postcode` | str | required | Uppercased/stripped |
| `branch_name` | Optional[str] | None | Brand + maturity |
| `force_refresh` | bool | false | Skip DB feature cache |
| `from_month` | Optional[int] | 1–12 | Start month |
| `from_year` | Optional[int] | 2010–2030 | Start year |
| `to_month` | Optional[int] | 1–12 | End month |
| `to_year` | Optional[int] | 2010–2030 | End year |
| `inflate_sales` | bool | false | **IGNORED** |
| `inflate_amount` | Optional[float] | ≥0 | **IGNORED** |
| `is_logistics_strike` | bool | false | Per-day flag |
| `is_delivery_crackdown` | bool | false | Per-day flag |
| `inferred_brand_override` | Optional[str] | None | Force brand |
| `days_since_open` | Optional[int] | schema 730 | Runtime/FE often 1000 |

**Date range defaults (routes):**

- From: current month/year if omitted
- To: +12 months from “now”, **or** if historical `from_year < now.year`, +12 months from that from-date
- `range_start` = first day of from-month; `range_end` = last day of to-month
- Invalid if end < start → HTTP 400

### 8.2 `PredictResponse`

| Field | Meaning |
|-------|---------|
| `postcode` | Echo |
| `source` | `"database_cache"` or `"live_scrape"` (misnomer — offline resolve) |
| `predicted_sales` | First **monthly** bucket total |
| `currency` | `"£"` |
| `features` | Feature dict used/returned |
| `display_data` | UI panels (ethnicity, amenities, occupation, affluence, transport, …) |
| `time_series.daily/weekly/monthly` | `{date, predicted_sales}[]` |

### 8.3 `/predict` phases (code-level LLD)

| Phase | Name in logs | Action |
|-------|--------------|--------|
| R1 | DB Cache Lookup | `PostcodeRepository.get_features_for_postcode` |
| R1b | Load Display Data | `get_display_data` on hit |
| R2 | Live Scraping Pipeline | **Actually** `InferencePipeline.run` → UnitedResolver |
| R3 | Persist to DB | Dual validation then `save_scraped_result` |
| R4 | — | **Does not exist** |
| R5 | “V3 ML Model Inference” | **Actually V4** ensemble loop |
| R6 | Prediction cache write | **Removed** |

**Cache miss / poison rules (`get_features_for_postcode`):**

- No postcode / no demographics
- Age > `DATABASE_db_cache_ttl_days` (default **30**)
- `population <= 0` or `de is None`
- Missing/invalid transport JSON

**R3 write gate:**

- `demographics_valid`: population > 0 and `de is not None`
- `crystalroof_valid`: `display_data.transport` is a dict
- Both required or skip cache write

**Errors:**

- Model offline → 500
- Resolve empty → 404
- Bad date range → 400

### 8.4 Health

```json
{"status": "healthy", "model_loaded": true|false}
```

No DB/redis/model-version fields yet.

---

## 9. Feature resolution (geo layer LLD)

### 9.1 Entry points

| Class | File | Role |
|-------|------|------|
| `InferencePipeline` | `pipeline/inference_pipeline.py` | Offline orchestration; scrapers decommissioned |
| `UnitedResolver` | `data/united_resolver.py` | UK hub; E/W/NI + route to Scotland |
| `ScotlandResolver` | `data/scotland_resolver.py` | Scottish DZ/SIMD path |

Connection: **psycopg2** lazy long-lived connection, `autocommit=True`, `RealDictCursor`, `search_path=geo,app,public`.

### 9.2 Country routing

Lookup: `geo.postcode_index` by `postcode_clean` (spaces stripped, upper).

| Condition | Path |
|-----------|------|
| `lad_code` starts with `S` | ScotlandResolver |
| `lad_code` starts with `N` | NI (`ni_census_data`, social-grade income proxy) |
| Else | England/Wales joins |

### 9.3 England/Wales feature assembly

Joins / lookups typically involving:

- `geo.postcode_index` — OA/LSOA/MSOA, lat/lon, LAD
- `geo.census_data` — demographics by OA
- `geo.area_metrics` — rateable value, workplace ratio, diversity index
- `geo.msoa_income` — income
- `geo.postcode_distances` — precomputed POI miles
- `geo.transport_nodes` — nearest NaPTAN-like node + nearby count (bbox + haversine)

**Transport score:** integer heuristic **1–9** (`Transport_Accessibility_Score`).  
**Station type map:** NaPTAN stop types → model categories (`Rail`/`Underground Station`/`Train Station`/`Mixed`/`Bus Station`).  
**Missing POI distance default:** often **10.0** miles.

### 9.4 Scotland feature assembly

- `geo.scot_postcode_index` → DZ2011 / DZ2022
- `geo.scot_simd_indicators`, `geo.scot_income`, `geo.scot_census`
- `geo.area_metrics` keyed by DZ2022 where applicable
- `geo.postcode_distances` + fallback `geo.scot_stations`
- Display affluence via `geo.scot_simd_ranks`
- Amenities still merged from UK `geo.amenities` where used

### 9.5 NI feature assembly

- `geo.ni_census_data` via `oa21` as DZ code
- Counts normalized to decimals for model-like fields
- Income: social-grade weighted proxy
- Optional V4 metrics from `app.postcode_area_demographics` if present

### 9.6 Display data panels

`get_display_data` builds UI structures (not all are V4 model inputs):

- Ethnicity
- Amenities (restaurants/pubs from `geo.amenities` ~1 km)
- Affluence (IMD / SIMD)
- Occupation (`geo.census_occupation`)
- Transport summary

Stored into Crystal* tables on R3 via repository.

### 9.7 Geo tables inventory

**Queried by resolvers:**  
`postcode_index`, `census_data`, `area_metrics`, `msoa_income`, `postcode_distances`, `transport_nodes`, `amenities`, `imd_data`, `census_occupation`, `ni_census_data`, `scot_postcode_index`, `scot_simd_indicators`, `scot_income`, `scot_census`, `scot_simd_ranks`, `scot_stations`

**DDL / migrate present, mainly feed precompute:**  
`poi_mcdonalds_kfc`, `poi_mosques`, `poi_universities` (PostGIS geography + GiST)

**Scale note:** SQLite `postcode_index` had ~5.44M rows (duplicates); Postgres unique ~**2,720,556**. Other approximate counts (from inventory): `postcode_distances` ~2.72M, `transport_nodes` ~381k, `amenities` ~166k, `census_data` ~189k, `ni_census_data` ~3.8k, `scot_postcode_index` ~230k.

### 9.8 Feature contract — resolver output (static)

Typical keys:

```
postcode, outercode, lat, lng
population, households, avg_household_income
white, non-white, percent_muslim
unemployment_rate, working, unemployed, ab, c1/c2, de
rateable_value, workplace_to_resident_ratio, ethnic_diversity_index
distance_to_mosque_mi, distance_to_university_mi, distance_to_mcdonalds_kfc_mi
Distance_to_Nearest_Station, distance_to_nearest_station_mi
Nearby_Station_Count, Nearest_Station_Type, Transport_Accessibility_Score
```

**Percentages:** decimals 0.0–1.0. **Distances:** miles.

Naming caveat: resolver uses `c1/c2`, `non-white`; ORM columns `c1_c2`, `non_white`.

---

## 10. Application data layer (app schema LLD)

### 10.1 Engine (`data/database.py`)

- SQLAlchemy `create_engine`
- Pool: `pool_size=10`, `max_overflow=20`, `pool_pre_ping=True`
- Rejects SQLite URLs with `DatabaseConnectionError`
- `init_db`: imports models + `create_all` (should be Alembic-only in production)

### 10.2 ORM tables (`schema=app`)

| Model | Table | Purpose |
|-------|-------|---------|
| `Postcode` | `app.postcodes` | Hub row: coords, predictions, POI dists, timestamps |
| `Demographics` | `app.postcode_area_demographics` | Flattened ML demographics 1:1 |
| `CrystalEthnicity` | `app.crystal_ethnicity` | JSONB display |
| `CrystalRestaurant` | `app.crystal_restaurants` | JSONB |
| `CrystalPub` | `app.crystal_pubs` | JSONB |
| `CrystalIncome` | `app.crystal_income` | Affluence JSONB |
| `CrystalTransport` | `app.crystal_transport` | Transport JSONB (also feeds ML keys) |
| `CrystalOccupation` | `app.crystal_occupation` | JSONB |
| `University` | `app.gmaps_universities` | JSONB |
| `GoogleMapsPlace` | `app.google_maps_places` | Place rows |
| `SalesData` | `app.sales_data` | Historical sales |
| `BranchMaturity` | `app.branch_maturity` | Maturity anchors; UNIQUE `(brand_key, postcode)` |

### 10.3 Repository (`PostcodeRepository`)

Major operations:

- CRUD: postcode, demographics, crystal panels, universities, places, sales
- `get_features_for_postcode` — assemble ML feature dict from ORM + TTL checks
- `get_display_data` — rehydrate UI panels
- `save_scraped_result` — persist features + display after offline resolve
- Helpers coerce demo/transport values; map feature key aliases

**Not in repository:** `BranchMaturity` queried directly in `routes.py` via SQLAlchemy `select`.

### 10.4 File cache (`data/cache.py`)

`CacheManager` JSON files under `settings.paths.cache_dir`, TTL ~30 days, categories `demographics|crystal|gmaps|sales`. Secondary to DB cache; scraper-era remnant.

### 10.5 Dual access pattern (important LLD fact)

| Concern | Mechanism |
|---------|-----------|
| App cache / maturity | SQLAlchemy session per request (short-lived) |
| Geo resolve | psycopg2 long-lived connection on resolver instance |

This is a known architectural inconsistency for pooling, testing, and future multi-worker deploy.

---

## 11. Machine learning system (LLD)

### 11.1 Active service

- **Class:** `PredictionService` / `V4EnsembleModel` in `ml/predict.py`
- **Loaded by:** `api/main.py` lifespan from `models/v4`
- **Legacy:** `ml/predict_v3.py` exists; **not** imported by live API

### 11.2 Artifacts in `models/v4/`

```
v4_preprocessor.joblib          (or prod_preprocessor.joblib)
et_model.joblib                 (or prod_et_model.joblib)
tabnet_model.zip                (or prod_tabnet_model.zip)
ensemble_weights.json           (or prod_ensemble_weights.json)
# pruned / audit-only (optional):
cat_model.joblib, rf_model.joblib, xgb_model.joblib, lgb_model.joblib
```

### 11.3 Ensemble weights (quoted from `prod_ensemble_weights.json`)

```json
{
  "rf_weight": 9.470362041018466e-16,
  "et_weight": 0.48156407237112775,
  "xgb_weight": 2.820000362831515e-16,
  "cat_weight": 1.2260165438762266e-15,
  "lgb_weight": 2.928979513096118e-16,
  "tabnet_weight": 0.5184359276288695
}
```

| Member | Approx weight | Loaded? (≥ 0.005) |
|--------|---------------|-------------------|
| TabNet | ~51.84% | Yes |
| ExtraTrees | ~48.16% | Yes |
| CatBoost / RF / XGB / LightGBM | ~0 | Pruned (files may remain on disk for audit) |

### 11.4 Prediction math

1. Align to **30 training columns** (order fixed in code)
2. `prod_preprocessor.joblib` transform
3. Strip sklearn `cat__/num__/pass__` prefixes; `fillna(0)`
4. Each loaded model predicts (log space) → `expm1` → real £
5. Weighted average; renormalize by sum of applied weights; clip ≥ 0
6. CPI multiplier: **always 1.0** (disabled)

### 11.5 Exact V4 feature order (30)

**Categorical (5):**  
`Nearest_Station_Type`, `Inferred_Brand`, `Month`, `DayOfMonth`, `DayOfWeek`

**Numeric (13):**  
`avg_household_income`, `unemployment_rate`, `Distance_to_Nearest_Station`, `Transport_Accessibility_Score`, `percent_muslim`, `Days_Since_Open`, `rateable_value`, `distance_to_nearest_station_mi`, `distance_to_mcdonalds_kfc_mi`, `distance_to_mosque_mi`, `distance_to_university_mi`, `workplace_to_resident_ratio`, `ethnic_diversity_index`

**Flags (12):**  
`is_logistics_strike`, `is_delivery_crackdown`, `is_payday_window`, `is_NYE`, `is_NYD`, `is_Christmas`, `is_month_start`, `is_ramadan`, `is_eid_al_fitr`, `is_eid_al_adha`, `is_Boxing_Day`, `is_covid_lockdown`

### 11.6 Per-day calendar overlays (`CalendarUtility`)

| Field | Rule |
|-------|------|
| `Month`, `DayOfMonth`, `DayOfWeek` | From date (Mon=0) |
| `is_payday_window` | day ≥ 25 |
| `is_month_start` | day == 1 (strict; V3 used ≤3) |
| Christmas / Boxing / NYE / NYD | Fixed calendar dates |
| `is_covid_lockdown` | UK 2020–2021 windows |
| Ramadan / Eids | `HOLIDAY_MAP` 2010–2030 |
| Strike / crackdown | From request |

### 11.7 Aggregation after daily preds

- **Weekly:** group by Monday-start week
- **Monthly:** sum days in month; scale partial months to full calendar month length
- Response headline `predicted_sales` = first monthly total

### 11.8 Training lineage (offline)

- Master training CSV: `data/processed/PHASE 3/v3_master_combined.csv` (DVC)
- Notebook: `notebooks/Machine_Learning_Pipeline.ipynb`
- Sales sources: `Dataset/` (DVC)
- V3 ensemble (legacy weights example): XGB ~0.42, ET ~0.33, TabNet ~0.25 — unused by API

### 11.9 Removed post-processing (historical)

Previously present, now removed from hot path:

1. Fixed £ stimulus (e.g. £10.5k/week style pads)
2. Inflation / CPI nominal uplift on predictions
3. Competitor ensemble swap (predict Pepe's/Rio's/Maeme's average for unknowns)

---

## 12. Frontend system

### 12.1 Components

| File | Role |
|------|------|
| `main.jsx` | React root |
| `App.jsx` | Sidebar + main; owns predict state/axios |
| `PredictionForm.jsx` | Postcode, branch, date range |
| `MapArea.jsx` | Leaflet OSM + 1-mile circle |
| `ResultsPanel.jsx` | Charts + panels + export |
| `ReportLayout.jsx` | Off-screen PDF HTML |
| `ProcessingOverlay.jsx` | Progress UI (legacy “Scraping” copy) |
| `index.css` | Dark theme + `.dark-map-tiles` invert |

### 12.2 Map

- Tiles: `https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png`
- No API key
- Position from `result.features.lat` / `lng`

### 12.3 API client behavior

- Base URL: `VITE_API_BASE_URL` or `''` (dev proxy)
- Timeout: 300000 ms
- Header: `ngrok-skip-browser-warning: true`
- Still posts `inflate_sales` / `inflate_amount` (ignored server-side)
- Default `days_since_open: 1000`

### 12.4 Vite proxy

Proxies `/predict` and `/export-plot` → `http://localhost:8000`.  
HMR configured with `clientPort: 443` (ngrok-oriented).

---

## 13. Configuration and environment

### 13.1 Settings modules (`config.py`)

| Nested settings | Env prefix | Highlights |
|-----------------|------------|------------|
| `DatabaseSettings` | `DATABASE_` | `url`, `db_cache_ttl_days=30` |
| `APISettings` | `API_` | host/port/reload/cors |
| `ScraperSettings` | `SCRAPER_` | Large Doogal policy block — legacy for inference |
| `MLSettings` | `ML_` | `v4_models_dir=models/v4`, v3 paths, CPI path |
| `PathSettings` | (fields) | data/cache/plots dirs |
| `ScotlandSettings` | `SCOTLAND_` | enabled + data_dir |
| `NgrokSettings` | `NGROK_` | optional |
| `LoggingSettings` | `LOG_` | level + file |

Global: `settings = Settings()`.

### 13.2 Required for correct runtime

```env
DATABASE_URL=postgresql://USER:PASSWORD@HOST:5432/location_analyzer
```

### 13.3 Document drift

| Source | Claim |
|--------|-------|
| README / `database.py` | Postgres only |
| `.env.example` | Often still SQLite default |
| `docker-compose.yml` | Forces SQLite URL + mounts `.db` |
| `config.py` default URL | Local postgres with password `root` |

---

## 14. DVC and artifacts

### 14.1 Remote

Local directory remote: `D:\dvc-storage\location-analyzer`  
`dvc.yaml` is a stub registry (no full pipeline stages).

### 14.2 Tracked outs (representative)

| Path | Role |
|------|------|
| `data/uk_data/uk_master.db` | Legacy SQLite geo backbone / re-migrate source (~1GB class) |
| `data/location_analyzer.db` | Legacy app SQLite snapshot |
| `data/processed/PHASE 3/v3_master_combined.csv` | Training master |
| `models/v3/`, `models/v4/` | Ensembles including zero-weight members |
| `notebooks/models/` | Retrain intermediates |
| `Dataset/` | Sales Excel |
| `data/scottish_data/` | Scotland sources |
| Raw zips under `data/uk_data/` | ONSPD, census, NI, OSM PBF, etc. |

Workflow: `conda activate location_analyzer_v3` → `dvc pull`.

---

## 15. Database migrations and ETL

### 15.1 Alembic revisions

| Revision | Purpose |
|----------|---------|
| `20260417_baseline` | Create app tables (originally public) |
| `20260417_schemas` | Create `app`+`geo`, PostGIS, move tables, JSONB harden, `brand_key`, empty geo DDL + GiST, DB `search_path` |

### 15.2 Scripts (`scripts/db/`)

| Script | Role |
|--------|------|
| `inventory_uk_master.py` | Inventory SQLite |
| `expected_counts.json` | Expected table counts/classification |
| `validate_migration_compat.py` | Pre-load checks |
| `migrate_uk_master_to_postgres.py` | Bulk COPY (tqdm, ~3 workers, sanitize/dedupe) |
| `backfill_app_from_sqlite.py` | App tables + maturity |
| `validate_scale_readiness.py` | Post-load counts / plans |
| `sync_schema_v4.py` | Legacy SQLite ALTER helper |
| `dump_postgres.ps1` / `.sh` | Dump helpers |

### 15.3 Migration status

Documented as **done**: schemas, app backfill, geo load, postcode dedupe, resolver cutover, validators.  
SQLite not on API hot path. Ingest scripts under `scripts/uk/` may still target SQLite until retargeted.

---

## 16. Offline scripts and research tooling

Approximate inventory:

| Area | Count (order of) | Purpose |
|------|------------------|---------|
| `scripts/uk/` | ~62 py | UK/NI ingest, OSM, transport, verify/parity |
| `scripts/scotland/` | ~28 py | SIMD/census/transport experiments |
| `scripts/db/` | ~6 py | Postgres migration/validation |
| Root `repair_*.py` | ~17 | Ground-truth / demographics repairs |
| Root other | large | Audits, renames, merges, v4 sourcing |
| `scripts/archive/` | ~20 | Legacy inspectors |
| `scripts/diagnostics/` | ~4 | V4 diagnostics |

These are **not** required for serving `/predict` once Postgres + models are present.

---

## 17. Testing

| Module | Focus |
|--------|--------|
| `tests/test_config.py` | Settings |
| `tests/test_database.py` | ORM/repository |
| `tests/test_api.py` | Health/predict (often mocked; scraper-era assumptions) |
| `tests/test_e2e.py` | Async pipeline |
| `tests/test_scrapers.py` | Live scrapers (`@pytest.mark.live`) |
| `tests/test_cache.py` | File cache |
| `tests/test_logging.py` | Logging |
| `tests/test_exceptions.py` | Exception types |
| `tests/conftest.py` | `src` on path |

Markers: `live`; asyncio auto.  
**Gap:** suite partially lags offline Postgres resolver / V4-only path; compose/CI not wired.

---

## 18. Containerization and deployment (current state)

### 18.1 API Dockerfile

- `python:3.11-slim`
- Installs Playwright Chromium + many system libs (scraper-era)
- `pip install -e .`
- CMD uvicorn on 8000

### 18.2 Frontend Dockerfile

- Node 20 build → nginx:alpine
- SPA fallback; **no API reverse-proxy**

### 18.3 docker-compose.yml (broken vs runtime)

```text
backend DATABASE_URL=sqlite:///./location_analyzer.db
volumes include ./location_analyzer.db
```

This **conflicts** with `database.py` SQLite rejection. Must be rewritten for Postgres+PostGIS before containerized production.

### 18.4 Non-container local deploy (what actually works today)

Conda + local Postgres + DVC + uvicorn + Vite as in README.

---

## 19. Security and operational posture

| Topic | Current state |
|-------|---------------|
| Auth | None on `/predict` |
| CORS | Allow all |
| Secrets | `.env` local; defaults historically include weak local DB password |
| Rate limiting | None |
| Observability | File/console logs; boxed phase logs; no metrics/tracing |
| Health | Model flag only |
| Backups | Manual dump scripts; Postgres volume not compose-managed correctly yet |
| CI/CD | No `.github/workflows` present at time of writing |

---

## 20. Known inconsistencies and technical debt

1. **Label drift:** Phase R5 logs “V3”; source `live_scrape` though offline; overlay says “Scraping”
2. **`days_since_open`:** schema default 730 vs routes/FE 1000
3. **Dual DB drivers:** SQLAlchemy pool vs psycopg2 long-lived
4. **`create_all` + Alembic** both exist
5. **Compose / `.env.example` SQLite** vs hard Postgres runtime
6. **Scrapers still packaged** + Playwright in Docker despite zero-scraper inference
7. **Fat controller:** `routes.py` ~600 LOC owns business workflow
8. **V4 vs V3 calendar:** `is_month_start` day==1 vs historical ≤3
9. **Frontend inflate fields** still sent
10. **CatBoost** pruned from serving blend (weight ~ 0); optional audit artifact only
11. **GiST indexes** exist; resolvers mostly bbox/haversine not KNN `<->`
12. **No model version** exposed on health/response
13. **Tests/docs** partially stale (`database_schema.md`)
14. **No CI**, weak production container story

---

## 21. Glossary

| Term | Meaning |
|------|---------|
| QSR | Quick-service restaurant |
| ONSPD | ONS Postcode Directory |
| OA / LSOA / MSOA | Census geographies |
| DZ | Scottish Data Zone |
| LAD | Local Authority District code |
| NaPTAN | UK transport access nodes |
| V4 ensemble | Meta-weighted blend of tree + TabNet models |
| UnitedResolver | Offline UK feature hub |
| app schema | Prediction cache / UI persistence |
| geo schema | National reference tables |
| DVC | Data Version Control for large files |
| Modular monolith | Single deployable backend with internal modules |

---

## 22. Appendix — key file index

| Path | Responsibility |
|------|----------------|
| `README.md` | Operator entry |
| `docs/COMPLETE_SYSTEM_OVERVIEW.md` | This document |
| `docs/database_design.md` | Current DB design |
| `docs/dvc_workflow.md` | DVC + Alembic ops |
| `docs/database_schema.md` | **Stale** SQLite-era |
| `src/location_analyzer/api/main.py` | App lifespan |
| `src/location_analyzer/api/routes.py` | Predict orchestration |
| `src/location_analyzer/api/schemas.py` | Contracts |
| `src/location_analyzer/pipeline/inference_pipeline.py` | Offline resolve |
| `src/location_analyzer/data/united_resolver.py` | Geo features |
| `src/location_analyzer/data/scotland_resolver.py` | Scotland |
| `src/location_analyzer/data/repository.py` | App cache CRUD |
| `src/location_analyzer/data/models.py` | ORM |
| `src/location_analyzer/data/database.py` | Engine |
| `src/location_analyzer/ml/predict.py` | V4 serving |
| `src/location_analyzer/ml/predict_v3.py` | Legacy |
| `src/location_analyzer/utils/brand_matcher.py` | Brands |
| `src/location_analyzer/utils/calendar_utils.py` | Temporal flags |
| `src/location_analyzer/config.py` | Settings |
| `frontend/src/App.jsx` | UI shell |
| `alembic/versions/*` | Schema migrations |
| `scripts/db/migrate_uk_master_to_postgres.py` | Geo ETL |
| `models/v4/prod_ensemble_weights.json` | Live weights |
| `docker-compose.yml` | Outdated compose |
| `pyproject.toml` | Package + deps |

---

## Diagram — full `/predict` sequence

```text
Client                FastAPI                 Postgres              Disk
  |                      |                        |                   |
  | POST /predict        |                        |                   |
  |--------------------->|                        |                   |
  |                      | R1 get features        |                   |
  |                      |----------------------->|                   |
  |                      | hit? -------------------|                   |
  |                      | miss: UnitedResolver   |                   |
  |                      |----------------------->| geo.*             |
  |                      | R3 save (optional)     |                   |
  |                      |----------------------->| app.*             |
  |                      | maturity lookup        |                   |
  |                      |----------------------->| branch_maturity   |
  |                      | for each day:          |                   |
  |                      |   CalendarUtility      |                   |
  |                      |   PredictionService ---------------------->| models/v4
  |                      | aggregate series       |                   |
  | PredictResponse      |                        |                   |
  |<---------------------|                        |                   |
```

---

*End of complete system overview. For operator quick-start see `README.md`. For DB-only detail see `docs/database_design.md`. For planned evolution (modular multi-container Compose → tests → CI/CD) see the scalable Compose roadmap plan in Cursor plans — not yet implemented as of this document.*
