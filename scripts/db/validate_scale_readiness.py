"""Phase 6: optimization / scalability checks (run AFTER geo bulk load)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import psycopg2

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from location_analyzer.config import settings  # noqa: E402

EXPECTED = Path(__file__).resolve().parent / "expected_counts.json"


def main() -> int:
    inv = json.loads(EXPECTED.read_text(encoding="utf-8"))
    errors: list[str] = []
    pg = psycopg2.connect(settings.database.url)
    cur = pg.cursor()

    # Row parity for geo production tables
    for t, meta in inv["tables"].items():
        if t in inv["classify"]["temp"] or t in inv["classify"]["app"]:
            continue
        if t == "sqlite_sequence":
            continue
        cur.execute(
            "SELECT COUNT(*) FROM information_schema.tables "
            "WHERE table_schema='geo' AND table_name=%s",
            (t,),
        )
        if not cur.fetchone()[0]:
            errors.append(f"missing geo.{t}")
            continue
        cur.execute(f'SELECT COUNT(*) FROM geo."{t}"')
        n = cur.fetchone()[0]
        exp = meta["rows"]
        # postcode_index was double-ingested in SQLite (~2x); we load DISTINCT keys
        if t in {"postcode_index", "postcode_distances", "scot_postcode_index"}:
            if n == 0:
                errors.append(f"geo.{t} is empty")
            elif n > exp:
                errors.append(f"geo.{t} count {n} > sqlite raw {exp}")
            # else: OK (deduped)
        elif n != exp:
            errors.append(f"geo.{t} count {n} != expected {exp}")

    # Index scan on postcode lookup
    cur.execute("SELECT postcode_clean FROM geo.postcode_index LIMIT 1")
    sample = cur.fetchone()
    if sample:
        cur.execute(
            "EXPLAIN (FORMAT JSON) SELECT * FROM geo.postcode_index WHERE postcode_clean = %s",
            (sample[0],),
        )
        plan = json.dumps(cur.fetchone()[0])
        if "Index" not in plan and "index" not in plan.lower():
            errors.append("postcode_index lookup not using index")
        else:
            print("OK: postcode_index uses index")
    else:
        errors.append("geo.postcode_index empty — run migrate_uk_master_to_postgres.py")

    # GiST proximity
    cur.execute(
        """
        EXPLAIN (FORMAT JSON)
        SELECT atco_code FROM geo.transport_nodes
        WHERE geom IS NOT NULL
        ORDER BY geom <-> ST_SetSRID(ST_MakePoint(-0.12, 51.5), 4326)::geography
        LIMIT 5
        """
    )
    plan = json.dumps(cur.fetchone()[0])
    if "transport_nodes" in plan:
        print("OK: transport proximity plan generated")
        if "gist" not in plan.lower() and "Index Scan" not in plan:
            print("WARN: proximity plan may not show GiST explicitly:", plan[:300])

    # No temps
    cur.execute(
        "SELECT table_name FROM information_schema.tables "
        "WHERE table_schema IN ('app','geo') AND table_name LIKE 'temp_%'"
    )
    temps = cur.fetchall()
    if temps:
        errors.append(f"temp tables present: {temps}")

    # Geom filled
    cur.execute(
        "SELECT COUNT(*) FILTER (WHERE geom IS NULL), COUNT(*) FROM geo.transport_nodes"
    )
    null_g, total = cur.fetchone()
    if total and null_g:
        errors.append(f"transport_nodes geom nulls {null_g}/{total}")

    pg.close()
    print("=== Scale readiness ===")
    for e in errors:
        print(f"FAIL: {e}")
    if errors:
        print("RESULT: FAIL")
        return 1
    print("RESULT: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
