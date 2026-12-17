# Database design — app + geo on PostgreSQL

## Layout

Single database `location_analyzer`:

| Schema | Purpose |
|--------|---------|
| `app` | Predictions cache, crystal/gmaps panels, sales, branch maturity |
| `geo` | ONSPD, census, transport, amenities, Scotland/NI (read-heavy) |
| `public` / `topology` | PostGIS |

`DATABASE_URL=postgresql://.../location_analyzer`  
`search_path=app,geo,public`

## Status (done)

1. Alembic `20260417_schemas` — `app` + `geo`, PostGIS GiST  
2. App hardened + backfilled from SQLite  
3. Geo bulk-loaded via `migrate_uk_master_to_postgres.py` (COPY, 3 workers, progress bar)  
4. `postcode_index` deduped (SQLite had ~2× duplicate ONSPD rows → **2,720,556** unique)  
5. Resolvers (`UnitedResolver` / `ScotlandResolver`) read **Postgres** `geo` / `app`  
6. Validators: `validate_migration_compat.py`, `validate_scale_readiness.py`

Re-run load if needed:

```bash
conda activate location_analyzer_v3
$env:PYTHONPATH = "D:\Location-Analyzer-Prediction-\src"
python scripts/db/migrate_uk_master_to_postgres.py
```

## Runtime: no SQLite

API, ORM, and resolvers use **only** `DATABASE_URL` → PostgreSQL.  
`uk_master.db` is optional legacy (DVC / one-shot re-migrate scripts under `scripts/db/`).  
Ingest scripts under `scripts/uk/` may still write SQLite until retargeted — not on the app hot path.

## Excluded from geo migrate

- `temp_*` scratch tables  
- App tables duplicated inside SQLite (already in `app`)  
- `sqlite_sequence`
