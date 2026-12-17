# Location Analyzer — Architecture (module map)

**Style:** Modular monolith (FastAPI) + React SPA. PostgreSQL (`app` + `geo` + PostGIS).

## Package map

```text
src/location_analyzer/
├── api/                 # HTTP adapters only
│   ├── main.py          # Lifespan, CORS allowlist, API key + request-ID middleware
│   ├── deps.py          # FastAPI Depends: session factory, model, PredictService
│   ├── routes.py        # Thin /predict + /export-plot
│   └── schemas.py       # Pydantic request/response
├── application/         # Use-case orchestration
│   └── predict_service.py   # R1–R5: cache → offline resolve → persist → V4 infer
├── pipeline/            # Offline feature assembly (UnitedResolver)
├── data/                # One SQLAlchemy engine/pool for app + geo
│   ├── database.py      # Engine, sessions, get_raw_connection() for resolvers
│   ├── repository.py    # app.* ORM cache
│   ├── united_resolver.py / scotland_resolver.py  # geo.* via shared pool
│   └── models.py
├── ml/predict.py        # V4 ensemble + model_version
├── utils/               # BrandMatcher, CalendarUtility
├── scrapers/            # LEGACY — not on /predict hot path
└── config.py            # Settings (DATABASE_URL, API_CORS_ORIGINS, API_KEY, …)
```

## /predict path

```text
POST /predict
  → deps.get_predict_service
  → PredictService
       R1  app cache (PostcodeRepository)
       R2  miss → InferencePipeline → UnitedResolver (geo via SQLAlchemy pool)
       R3  persist validated features to app.*
       R5  maturity + calendar rows → PredictionService (V4) → PredictResponse
            source: database_cache | offline_resolve
            model_version: stable hash of prod_ensemble_weights.json
```

## Schema ownership

- **Alembic only** in production. `Base.metadata.create_all` runs solely when `DATABASE_DEV_CREATE_ALL=true`.
- Resolvers must not open long-lived ad-hoc `psycopg2.connect` — use `database.get_raw_connection()`.

## Security (Phase 1)

- CORS from `API_CORS_ORIGINS` (default localhost Vite/CRA).
- Optional `API_KEY` → require `X-API-Key`.
- Every response includes `X-Request-ID`.
