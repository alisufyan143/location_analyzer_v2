"""
Legacy SQLite schema sync for the app DB (V4 POI + demographics columns).

Prefer Alembic for PostgreSQL:
    conda activate location_analyzer_v3
    alembic upgrade head

This script remains for local SQLite `data/location_analyzer.db` maintenance.
"""

from __future__ import annotations

import os
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DB_PATH = ROOT / "data" / "location_analyzer.db"


def sync_schema(db_path: Path = DB_PATH) -> None:
    if not db_path.exists():
        print(f"Database not found at {db_path}")
        return

    conn = sqlite3.connect(str(db_path))
    cursor = conn.cursor()

    try:
        cursor.execute("PRAGMA table_info(postcode_area_demographics)")
        demo_columns = [row[1] for row in cursor.fetchall()]
        for col in (
            "percent_muslim",
            "rateable_value",
            "workplace_to_resident_ratio",
            "ethnic_diversity_index",
        ):
            if col not in demo_columns:
                print(f"Adding {col} to postcode_area_demographics...")
                cursor.execute(
                    f"ALTER TABLE postcode_area_demographics ADD COLUMN {col} FLOAT"
                )

        cursor.execute("PRAGMA table_info(postcodes)")
        pc_columns = [row[1] for row in cursor.fetchall()]
        v4_pc_cols = {
            "dist_station": "FLOAT",
            "dist_mcd_kfc": "FLOAT",
            "dist_mosque": "FLOAT",
            "dist_uni": "FLOAT",
            "latitude": "FLOAT",
            "longitude": "FLOAT",
        }
        for col, col_type in v4_pc_cols.items():
            if col not in pc_columns:
                print(f"Adding {col} to postcodes...")
                cursor.execute(f"ALTER TABLE postcodes ADD COLUMN {col} {col_type}")

        conn.commit()
        print("Schema sync complete.")
    except Exception as e:
        print(f"Error syncing schema: {e}")
        raise
    finally:
        conn.close()


if __name__ == "__main__":
    sync_schema()
