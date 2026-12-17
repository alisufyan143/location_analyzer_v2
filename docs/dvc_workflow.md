# DVC + Database Workflow

## Environment

```bash
conda activate location_analyzer_v3
```

All DVC and Alembic commands below assume this env.

## Pull large artifacts

```bash
dvc pull
```

Tracked outs include:

- `data/uk_data/uk_master.db` — offline UK feature backbone (SQLite)
- `data/location_analyzer.db` — local app SQLite snapshot (legacy / fallback)
- `data/processed/PHASE 3/v3_master_combined.csv` — training master
- `models/v3/`, `models/v4/` — full ensembles (including zero-weight V4 members)
- `notebooks/models/` — notebook retrain intermediates
- `Dataset/` — sales Excel sources
- Raw rebuild zips under `data/uk_data/` + `data/scottish_data/`

Remote (local): `D:\dvc-storage\location-analyzer`

## Boot the API

```bash
conda activate location_analyzer_v3
dvc pull
python -m uvicorn src.location_analyzer.api.main:app --host 127.0.0.1 --port 8000 --reload
```

Frontend:

```bash
cd frontend
npm run dev -- --host
```

## PostgreSQL (app database)

SQLAlchemy already supports Postgres via `DATABASE_URL`.

1. Set in `.env` (never commit):

```env
DATABASE_URL=postgresql://user:password@localhost:5432/location_analyzer
```

2. Apply schema (fresh DB):

```bash
alembic upgrade head
```

Baseline revision: `alembic/versions/20260417_baseline_v4_app_schema.py`  
(App tables only — does **not** manage `uk_master.db`.)

3. Snapshot for DVC after meaningful data/schema changes:

```powershell
$env:DATABASE_URL = "postgresql://..."
.\scripts\db\dump_postgres.ps1
dvc add data/dumps/location_analyzer_YYYYMMDD.dump
dvc push
```

Existing SQLite app DBs can still be patched with:

```bash
python scripts/db/sync_schema_v4.py
```

## After changing tracked data

```bash
dvc add <path>
dvc push
git add <path>.dvc .gitignore
git commit -m "data: update <path> via DVC"
```
