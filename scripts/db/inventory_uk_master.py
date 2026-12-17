"""Phase 0: inventory uk_master.db and write expected_counts.json for parity checks."""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DB_PATH = ROOT / "data" / "uk_data" / "uk_master.db"
OUT = Path(__file__).resolve().parent / "expected_counts.json"

# Must not migrate into production geo
TEMP_PREFIXES = ("temp_",)
# App-domain tables that live (mistakenly) inside uk_master — backfill to app schema, not geo
APP_TABLES = {
    "alembic_version",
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
    "branch_maturity",
}


def main() -> None:
    if not DB_PATH.exists():
        raise SystemExit(f"Missing {DB_PATH}")

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    tables = [
        r[0]
        for r in cur.execute(
            "SELECT name FROM sqlite_master WHERE type='table' ORDER BY 1"
        )
    ]

    inventory: dict = {
        "source": str(DB_PATH),
        "size_mb": round(DB_PATH.stat().st_size / 1e6, 2),
        "tables": {},
        "classify": {"geo": [], "app": [], "temp": []},
    }

    for t in tables:
        n = cur.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0]
        cols = [
            {"name": r[1], "type": r[2], "notnull": bool(r[3]), "pk": bool(r[5])}
            for r in cur.execute(f'PRAGMA table_info("{t}")')
        ]
        idxs = [r[1] for r in cur.execute(f'PRAGMA index_list("{t}")')]
        inventory["tables"][t] = {"rows": n, "columns": cols, "indexes": idxs}

        if t.startswith(TEMP_PREFIXES) or t.startswith("temp"):
            inventory["classify"]["temp"].append(t)
        elif t in APP_TABLES:
            inventory["classify"]["app"].append(t)
        else:
            inventory["classify"]["geo"].append(t)

    conn.close()
    OUT.write_text(json.dumps(inventory, indent=2), encoding="utf-8")
    print(f"Wrote {OUT}")
    print(
        f"geo={len(inventory['classify']['geo'])} "
        f"app={len(inventory['classify']['app'])} "
        f"temp={len(inventory['classify']['temp'])} "
        f"size_mb={inventory['size_mb']}"
    )
    for kind in ("geo", "app", "temp"):
        print(f"\n[{kind}]")
        for t in inventory["classify"][kind]:
            print(f"  {t}: {inventory['tables'][t]['rows']:,}")


if __name__ == "__main__":
    main()
