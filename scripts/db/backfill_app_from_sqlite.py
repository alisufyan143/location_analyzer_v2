"""Backfill app.* tables from uk_master.db (where app cache was mistakenly stored)."""
from __future__ import annotations

import json
import sqlite3
import sys
from pathlib import Path

import psycopg2
from psycopg2.extras import Json, execute_batch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from location_analyzer.config import settings  # noqa: E402
from location_analyzer.utils.brand_matcher import BrandMatcher  # noqa: E402

SQLITE = ROOT / "data" / "uk_data" / "uk_master.db"

# table -> (columns to copy, has json cols)
TABLES = {
    "postcodes": [
        "postcode", "outercode", "radius", "address", "prediction",
        "min_prediction", "max_prediction", "latitude", "longitude",
        "dist_station", "dist_mcd_kfc", "dist_mosque", "dist_uni",
        "created_at", "updated_at",
    ],
    "postcode_area_demographics": [
        "id", "postcode", "population", "households", "avg_household_income",
        "unemployment_rate", "working", "unemployed", "ab", "c1_c2", "de",
        "white", "non_white", "rateable_value", "workplace_to_resident_ratio",
        "ethnic_diversity_index", "percent_muslim",
    ],
    "crystal_ethnicity": ["postcode", "ethnicity"],
    "crystal_restaurants": ["id", "postcode", "restaurants"],
    "crystal_pubs": ["id", "postcode", "pubs"],
    "crystal_income": ["postcode", "income"],
    "crystal_transport": ["postcode", "transport"],
    "crystal_occupation": ["postcode", "occupation"],
    "gmaps_universities": ["postcode", "universities"],
    "google_maps_places": [
        "id", "postcode", "name", "address", "website", "phone_number",
        "reviews_count", "reviews_average", "latitude", "longitude", "url", "place_type",
    ],
    "sales_data": [
        "id", "branch_name", "postcode", "outercode", "source", "shopname",
        "date", "day_of_week", "total_sale",
    ],
}

JSON_COLS = {
    "crystal_ethnicity": {"ethnicity"},
    "crystal_restaurants": {"restaurants"},
    "crystal_pubs": {"pubs"},
    "crystal_income": {"income"},
    "crystal_transport": {"transport"},
    "crystal_occupation": {"occupation"},
    "gmaps_universities": {"universities"},
}


def pg_connect():
    url = settings.database.url
    # postgresql://user:pass@host:port/db
    assert url.startswith("postgresql"), url
    return psycopg2.connect(url)


def copy_table(sqlite_cur, pg, table: str, cols: list[str]) -> int:
    rows = sqlite_cur.execute(
        f'SELECT {", ".join(cols)} FROM "{table}"'
    ).fetchall()
    if not rows:
        return 0

    json_cols = JSON_COLS.get(table, set())
    prepared = []
    for row in rows:
        vals = []
        for c, v in zip(cols, row):
            if c in json_cols and isinstance(v, str):
                try:
                    vals.append(Json(json.loads(v)))
                except Exception:
                    vals.append(Json(v) if v is not None else None)
            elif c in json_cols and v is not None:
                vals.append(Json(v))
            else:
                vals.append(v)
        prepared.append(tuple(vals))

    placeholders = ", ".join(["%s"] * len(cols))
    col_list = ", ".join(cols)
    sql = (
        f'INSERT INTO app."{table}" ({col_list}) VALUES ({placeholders}) '
        f"ON CONFLICT DO NOTHING"
    )
    with pg.cursor() as cur:
        execute_batch(cur, sql, prepared, page_size=500)
    return len(prepared)


def backfill_maturity(sqlite_cur, pg) -> int:
    rows = sqlite_cur.execute(
        "SELECT branch_name, postcode, last_known_date, base_days_since_open "
        "FROM branch_maturity"
    ).fetchall()
    prepared = []
    for branch_name, postcode, last_known_date, base_days in rows:
        brand_key = BrandMatcher.get_brand_id(branch_name or "")
        prepared.append((branch_name, brand_key, postcode, last_known_date, base_days))

    sql = (
        "INSERT INTO app.branch_maturity "
        "(branch_name, brand_key, postcode, last_known_date, base_days_since_open) "
        "VALUES (%s, %s, %s, %s, %s) "
        "ON CONFLICT (brand_key, postcode) DO UPDATE SET "
        "branch_name = EXCLUDED.branch_name, "
        "last_known_date = EXCLUDED.last_known_date, "
        "base_days_since_open = EXCLUDED.base_days_since_open"
    )
    with pg.cursor() as cur:
        execute_batch(cur, sql, prepared, page_size=200)
    return len(prepared)


def main() -> None:
    if not SQLITE.exists():
        raise SystemExit(f"Missing {SQLITE}")

    sq = sqlite3.connect(SQLITE)
    sq.row_factory = sqlite3.Row
    scur = sq.cursor()
    pg = pg_connect()
    try:
        # postcodes first (FK parent)
        for table in [
            "postcodes",
            "postcode_area_demographics",
            "crystal_ethnicity",
            "crystal_restaurants",
            "crystal_pubs",
            "crystal_income",
            "crystal_transport",
            "crystal_occupation",
            "gmaps_universities",
            "google_maps_places",
            "sales_data",
        ]:
            n = copy_table(scur, pg, table, TABLES[table])
            print(f"app.{table}: {n} rows")

        n = backfill_maturity(scur, pg)
        print(f"app.branch_maturity: {n} rows")
        pg.commit()
        print("Backfill complete.")
    except Exception:
        pg.rollback()
        raise
    finally:
        pg.close()
        sq.close()


if __name__ == "__main__":
    main()
