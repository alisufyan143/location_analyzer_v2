"""Phase 4: migration compatibility checks (exit 0 = ready for bulk geo load)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import psycopg2

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from location_analyzer.config import settings  # noqa: E402

EXPECTED = Path(__file__).resolve().parent / "expected_counts.json"

EXCLUDE = {"sqlite_sequence", "alembic_version"}
TEMP_PREFIX = "temp_"


def main() -> int:
    inv = json.loads(EXPECTED.read_text(encoding="utf-8"))
    errors: list[str] = []
    warnings: list[str] = []

    pg = psycopg2.connect(settings.database.url)
    cur = pg.cursor()

    # Schemas
    cur.execute("SELECT schema_name FROM information_schema.schemata")
    schemas = {r[0] for r in cur.fetchall()}
    for s in ("app", "geo", "public"):
        if s not in schemas:
            errors.append(f"missing schema {s}")

    # App tables present
    cur.execute(
        "SELECT table_name FROM information_schema.tables WHERE table_schema='app'"
    )
    app_tables = {r[0] for r in cur.fetchall()}
    for t in inv["classify"]["app"]:
        if t == "alembic_version":
            continue
        if t not in app_tables:
            errors.append(f"app missing table {t}")

    # Geo tables present for every geo classify (except sqlite_sequence)
    cur.execute(
        "SELECT table_name FROM information_schema.tables WHERE table_schema='geo'"
    )
    geo_tables = {r[0] for r in cur.fetchall()}
    for t in inv["classify"]["geo"]:
        if t in EXCLUDE:
            continue
        if t not in geo_tables:
            errors.append(f"geo missing table {t}")

    # Temps must NOT be in postgres
    for t in inv["classify"]["temp"]:
        if t in geo_tables or t in app_tables:
            errors.append(f"temp table leaked into postgres: {t}")

    # PostGIS
    cur.execute("SELECT extname FROM pg_extension WHERE extname='postgis'")
    if not cur.fetchone():
        errors.append("postgis extension missing")

    # GiST indexes on spatial tables (migrator drops+rebuilds them; warn only)
    for tbl in ("transport_nodes", "amenities", "poi_mcdonalds_kfc", "scot_stations"):
        cur.execute(
            """
            SELECT 1 FROM pg_indexes
            WHERE schemaname='geo' AND tablename=%s AND indexdef ILIKE '%%gist%%'
            """,
            (tbl,),
        )
        if not cur.fetchone():
            warnings.append(
                f"geo.{tbl} missing GiST index (OK if about to migrate — script rebuilds)"
            )

    # Maturity unique
    cur.execute(
        """
        SELECT 1 FROM pg_indexes
        WHERE schemaname='app' AND tablename='branch_maturity'
          AND indexdef ILIKE '%%UNIQUE%%'
          AND indexdef ILIKE '%%brand_key%%'
        """
    )
    if not cur.fetchone():
        # also check constraints
        cur.execute(
            """
            SELECT 1 FROM information_schema.table_constraints
            WHERE table_schema='app' AND table_name='branch_maturity'
              AND constraint_type='UNIQUE'
            """
        )
        if not cur.fetchone():
            errors.append("app.branch_maturity missing UNIQUE(brand_key, postcode)")

    # Name clash: same table in app and geo
    clash = app_tables & geo_tables
    if clash:
        errors.append(f"unqualified name clash app∩geo: {sorted(clash)}")

    # App backfill sanity
    cur.execute("SELECT COUNT(*) FROM app.branch_maturity")
    bm = cur.fetchone()[0]
    expected_bm = inv["tables"]["branch_maturity"]["rows"]
    if bm < expected_bm:
        warnings.append(f"branch_maturity rows {bm} < sqlite {expected_bm} (backfill?)")
    elif bm == 0:
        errors.append("app.branch_maturity empty — run backfill_app_from_sqlite.py")

    # Dry-run: insertable columns for postcode_index
    cur.execute(
        """
        SELECT column_name FROM information_schema.columns
        WHERE table_schema='geo' AND table_name='postcode_index'
        ORDER BY ordinal_position
        """
    )
    cols = [r[0] for r in cur.fetchall()]
    if "postcode_clean" not in cols:
        errors.append("geo.postcode_index missing postcode_clean PK")
    if "geom" in cols:
        warnings.append("postcode_index has geom (unexpected but ok)")

    pg.close()

    print("=== Migration compatibility ===")
    for w in warnings:
        print(f"WARN: {w}")
    for e in errors:
        print(f"FAIL: {e}")
    if errors:
        print(f"RESULT: FAIL ({len(errors)} errors)")
        return 1
    print("RESULT: PASS — safe to bulk-load geo")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
