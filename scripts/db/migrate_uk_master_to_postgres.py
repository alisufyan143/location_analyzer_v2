"""
Fast bulk-load of geo.* from uk_master.db using PostgreSQL COPY + limited parallelism.

Tuned for ~4 logical CPUs / 16GB RAM: 3 workers, leave headroom so the desktop stays responsive.
Shows a live overall progress bar + elapsed/remaining timer (tqdm).
"""
from __future__ import annotations

import io
import json
import os
import sqlite3
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import psycopg2
from tqdm import tqdm

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

SQLITE = str(ROOT / "data" / "uk_data" / "uk_master.db")
EXPECTED = Path(__file__).resolve().parent / "expected_counts.json"

MAX_WORKERS = max(1, min(3, (os.cpu_count() or 4) - 1))
COPY_ROWS = 50_000

SKIP = {
    "sqlite_sequence", "alembic_version",
    "postcodes", "postcode_area_demographics",
    "crystal_ethnicity", "crystal_restaurants", "crystal_pubs",
    "crystal_income", "crystal_transport", "crystal_occupation",
    "gmaps_universities", "google_maps_places", "sales_data", "branch_maturity",
}

TABLE_COLS: dict[str, list[str]] = {
    "postcode_index": [
        "postcode_clean", "pcds", "lad_code", "latitude", "longitude",
        "oa21", "lsoa21", "msoa21",
    ],
    "census_data": [
        "oa_code", "population", "households", "white_count", "total_eth",
        "muslim_count", "total_rel", "unemployed_count", "total_eco",
        "ab_count", "c1c2_count", "de_count", "nssec_total",
        "white", "non_white", "percent_muslim", "unemployment_rate",
        "working", "unemployed", "ab", "c1c2", "de",
    ],
    "census_occupation": [
        "geo_code", "managerial_professional", "intermediate",
        "routine_manual", "never_worked", "full_time_students",
    ],
    "imd_data": ["lsoa_code", "income_score", "employment_score"],
    "msoa_income": ["msoa_code", "total_annual_income"],
    "area_metrics": [
        "area_code", "rateable_value", "workplace_ratio", "diversity_index",
    ],
    "ni_census_data": [
        "dz_code", "population", "households", "white", "non_white", "muslim",
        "total_rel", "working", "unemployed", "total_eco", "ab", "c1c2", "de",
    ],
    "postcode_distances": [
        "postcode_clean", "distance_to_mcdonalds_kfc_mi", "distance_to_mosque_mi",
        "distance_to_university_mi", "distance_to_nearest_station_mi",
    ],
    "scot_postcode_index": ["postcode_clean", "dz2022", "dz11"],
    "scot_simd_indicators": [
        "data_zone", "total_population", "working_age_population",
        "income_rate", "employment_rate", "employment_count", "pt_retail", "pt_gp",
    ],
    "scot_simd_ranks": ["data_zone", "simd_rank", "country_decile"],
    "scot_income": ["data_zone", "weekly_median_income", "households"],
    "scot_census": [
        "dz2022", "pop", "white", "white_british", "white_irish", "indian",
        "pakistani", "bangladeshi", "chinese", "mixed", "arab",
        "rel_christian", "muslim", "rel_hindu", "rel_sikh", "rel_jewish",
        "rel_buddhist", "rel_none", "rel_ns",
        "age_20_39", "age_40_59", "age_60_79", "age_80_plus",
        "edu_degree", "edu_fe", "edu_upper", "edu_lower", "edu_none",
        "ab", "c1c2", "de", "t16", "occ_inter", "occ_routine",
        "occ_never", "occ_student",
    ],
    "transport_nodes": [
        "atco_code", "common_name", "latitude", "longitude", "stop_type",
    ],
    "amenities": ["id", "name", "type", "latitude", "longitude"],
    "poi_mcdonalds_kfc": ["latitude", "longitude", "name", "brand"],
    "poi_mosques": ["latitude", "longitude", "name"],
    "poi_universities": ["latitude", "longitude", "name"],
    "scot_stations": ["id", "lat", "lng", "type"],
}

PARALLEL_TABLES = [
    "msoa_income", "imd_data", "area_metrics", "census_occupation", "census_data",
    "ni_census_data", "scot_simd_indicators", "scot_simd_ranks", "scot_income",
    "scot_census", "scot_postcode_index", "scot_stations",
    "poi_mcdonalds_kfc", "poi_mosques", "poi_universities",
    "amenities", "transport_nodes",
]

SEQUENTIAL_TABLES = ["postcode_index", "postcode_distances"]

SPATIAL_GEOM = {
    "transport_nodes": ("longitude", "latitude"),
    "amenities": ("longitude", "latitude"),
    "poi_mcdonalds_kfc": ("longitude", "latitude"),
    "poi_mosques": ("longitude", "latitude"),
    "poi_universities": ("longitude", "latitude"),
    "scot_stations": ("lng", "lat"),
}

GIST_INDEXES = [
    ("idx_geo_transport_geom", "transport_nodes", "geom"),
    ("idx_geo_amenities_geom", "amenities", "geom"),
    ("idx_geo_poi_mcd_geom", "poi_mcdonalds_kfc", "geom"),
    ("idx_geo_poi_mosques_geom", "poi_mosques", "geom"),
    ("idx_geo_poi_uni_geom", "poi_universities", "geom"),
    ("idx_geo_scot_stations_geom", "scot_stations", "geom"),
]


def _database_url() -> str:
    from location_analyzer.config import settings
    return settings.database.url


def _pg():
    conn = psycopg2.connect(_database_url())
    conn.autocommit = False
    with conn.cursor() as cur:
        cur.execute("SET synchronous_commit = OFF")
        cur.execute("SET work_mem = '64MB'")
        cur.execute("SET maintenance_work_mem = '256MB'")
    conn.commit()
    return conn


# Columns that must be numeric in Postgres (bad SQLite junk → NULL)
_NUMERIC_SUFFIX = (
    "latitude", "longitude", "lat", "lng", "score", "rate", "ratio", "index",
    "income", "population", "households", "count", "rank", "decile", "mi",
    "value", "white", "non_white", "muslim", "working", "unemployed", "ab",
    "c1c2", "de", "pop", "t16",
)


def _is_numeric_col(col: str) -> bool:
    c = col.lower()
    if c in {
        "population", "households", "white", "non_white", "muslim", "working",
        "unemployed", "ab", "c1c2", "de", "pop", "t16", "id", "simd_rank",
        "country_decile", "employment_count", "total_population",
        "working_age_population", "total_eth", "total_rel", "total_eco",
        "nssec_total", "white_count", "muslim_count", "unemployed_count",
        "ab_count", "c1c2_count", "de_count", "rateable_value",
        "workplace_ratio", "diversity_index", "income_score", "employment_score",
        "total_annual_income", "weekly_median_income", "income_rate",
        "employment_rate", "pt_retail", "pt_gp", "managerial_professional",
        "intermediate", "routine_manual", "never_worked", "full_time_students",
        "distance_to_mcdonalds_kfc_mi", "distance_to_mosque_mi",
        "distance_to_university_mi", "distance_to_nearest_station_mi",
        "white_british", "white_irish", "indian", "pakistani", "bangladeshi",
        "chinese", "mixed", "arab", "rel_christian", "rel_hindu", "rel_sikh",
        "rel_jewish", "rel_buddhist", "rel_none", "rel_ns",
        "age_20_39", "age_40_59", "age_60_79", "age_80_plus",
        "edu_degree", "edu_fe", "edu_upper", "edu_lower", "edu_none",
        "occ_inter", "occ_routine", "occ_never", "occ_student",
        "percent_muslim", "unemployment_rate",
    }:
        return True
    return any(c.endswith(s) or s in c for s in ("_mi", "latitude", "longitude"))


def _fmt(v, col: str | None = None) -> str:
    if v is None:
        return r"\N"
    if col and _is_numeric_col(col):
        if isinstance(v, (int, float)):
            if isinstance(v, float) and v != v:
                return r"\N"
            return str(v)
        s = str(v).strip()
        if not s:
            return r"\N"
        try:
            float(s)
            return s
        except ValueError:
            return r"\N"  # e.g. "[z]" junk in SQLite
    if isinstance(v, float):
        return repr(v) if v == v else r"\N"
    s = str(v)
    return s.replace("\\", "\\\\").replace("\t", "\\t").replace("\n", "\\n").replace("\r", "\\r")


def _expected_rows() -> dict[str, int]:
    inv = json.loads(EXPECTED.read_text(encoding="utf-8"))
    return {t: inv["tables"][t]["rows"] for t in TABLE_COLS if t in inv["tables"]}


def copy_table(
    table: str,
    show_pbar: bool = False,
    overall: tqdm | None = None,
) -> tuple[str, int, float]:
    """TRUNCATE + COPY one table. Returns (table, rows, seconds)."""
    t0 = time.time()
    cols_wanted = TABLE_COLS[table]
    expected = _expected_rows().get(table, 0)

    sq = sqlite3.connect(f"file:{SQLITE}?mode=ro", uri=True)
    sq_cols = {r[1] for r in sq.execute(f'PRAGMA table_info("{table}")')}
    use_cols = [c for c in cols_wanted if c in sq_cols]
    if not use_cols:
        sq.close()
        return table, 0, time.time() - t0

    select_sql = f'SELECT {", ".join(use_cols)} FROM "{table}"'
    pg = _pg()
    pbar = None
    try:
        with pg.cursor() as cur:
            cur.execute(f'TRUNCATE geo."{table}" RESTART IDENTITY CASCADE')
        pg.commit()

        total = 0
        cur_sq = sq.execute(select_sql)
        col_list = ", ".join(use_cols)
        copy_sql = f'COPY geo."{table}" ({col_list}) FROM STDIN'

        if show_pbar:
            pbar = tqdm(
                total=expected or None,
                desc=f"  {table}",
                unit="rows",
                unit_scale=True,
                dynamic_ncols=True,
                mininterval=0.3,
                leave=True,
                bar_format=(
                    "{l_bar}{bar}| {n_fmt}/{total_fmt} "
                    "[{elapsed}<{remaining}, {rate_fmt}]"
                ),
            )

        # ONSPD etc. can contain duplicate postcode_clean — keep first, skip rest
        dedupe_pk = (
            "postcode_clean"
            if table in {"postcode_index", "postcode_distances", "scot_postcode_index"}
            and "postcode_clean" in use_cols
            else None
        )
        pk_i = use_cols.index(dedupe_pk) if dedupe_pk else None
        seen: set | None = set() if pk_i is not None else None
        skipped_dupes = 0

        buf = io.StringIO()
        rows_in_buf = 0
        with pg.cursor() as cur:
            while True:
                batch = cur_sq.fetchmany(COPY_ROWS)
                if not batch:
                    break
                for row in batch:
                    if seen is not None:
                        key = row[pk_i]
                        if key in seen:
                            skipped_dupes += 1
                            continue
                        seen.add(key)
                    buf.write("\t".join(_fmt(v, c) for v, c in zip(row, use_cols)))
                    buf.write("\n")
                    rows_in_buf += 1
                if rows_in_buf >= COPY_ROWS:
                    buf.seek(0)
                    cur.copy_expert(copy_sql, buf)
                    pg.commit()
                    total += rows_in_buf
                    if pbar is not None:
                        pbar.update(rows_in_buf)
                    if overall is not None:
                        overall.update(rows_in_buf)
                    buf = io.StringIO()
                    rows_in_buf = 0
            if rows_in_buf:
                buf.seek(0)
                cur.copy_expert(copy_sql, buf)
                pg.commit()
                total += rows_in_buf
                if pbar is not None:
                    pbar.update(rows_in_buf)
                if overall is not None:
                    overall.update(rows_in_buf)
    finally:
        if pbar is not None:
            pbar.close()
        pg.close()
        sq.close()
    if skipped_dupes:
        tqdm.write(f"  note: {table} skipped {skipped_dupes:,} duplicate keys")
    return table, total, time.time() - t0


def drop_gist(pg) -> None:
    with pg.cursor() as cur:
        for name, _, _ in GIST_INDEXES:
            cur.execute(f'DROP INDEX IF EXISTS geo."{name}"')
    pg.commit()


def rebuild_gist(pg, overall: tqdm) -> None:
    with pg.cursor() as cur:
        for name, table, col in GIST_INDEXES:
            cur.execute(
                f'CREATE INDEX IF NOT EXISTS "{name}" ON geo."{table}" USING GIST ({col})'
            )
            overall.set_postfix_str(f"GiST {table}")
    pg.commit()


def build_geom(pg, overall: tqdm) -> None:
    with pg.cursor() as cur:
        for table, (lon, lat) in SPATIAL_GEOM.items():
            overall.set_postfix_str(f"geom {table}")
            cur.execute(
                f"""
                UPDATE geo."{table}"
                SET geom = ST_SetSRID(ST_MakePoint({lon}, {lat}), 4326)::geography
                WHERE {lat} IS NOT NULL AND {lon} IS NOT NULL
                """
            )
    pg.commit()


def analyze_all(pg) -> None:
    with pg.cursor() as cur:
        for t in PARALLEL_TABLES + SEQUENTIAL_TABLES:
            cur.execute(f'ANALYZE geo."{t}"')
    pg.commit()


def _sqlite_expected(table: str, fallback: int) -> int:
    """Unique-key aware expected count for tables we dedupe on load."""
    if table in {"postcode_index", "postcode_distances", "scot_postcode_index"}:
        sq = sqlite3.connect(f"file:{SQLITE}?mode=ro", uri=True)
        try:
            n = sq.execute(
                f'SELECT COUNT(DISTINCT postcode_clean) FROM "{table}"'
            ).fetchone()[0]
            return int(n)
        finally:
            sq.close()
    return fallback


def count_parity() -> list[str]:
    inv = json.loads(EXPECTED.read_text(encoding="utf-8"))
    pg = _pg()
    errs = []
    try:
        with pg.cursor() as cur:
            for t in TABLE_COLS:
                exp = _sqlite_expected(t, inv["tables"][t]["rows"])
                cur.execute(f'SELECT COUNT(*) FROM geo."{t}"')
                n = cur.fetchone()[0]
                if n != exp:
                    errs.append(f"{t}: got {n:,}, expected {exp:,}")
                else:
                    tqdm.write(f"  PARITY OK {t}: {n:,}")
    finally:
        pg.close()
    return errs


def main() -> int:
    exp = _expected_rows()
    total_rows = sum(exp[t] for t in PARALLEL_TABLES + SEQUENTIAL_TABLES)
    wall0 = time.time()

    tqdm.write(f"Workers={MAX_WORKERS}  COPY_ROWS={COPY_ROWS}  CPUs={os.cpu_count()}")
    tqdm.write(f"Planned rows≈{total_rows:,} across {len(PARALLEL_TABLES)+len(SEQUENTIAL_TABLES)} tables")
    tqdm.write("=== PRE: compat validation ===")
    import subprocess
    rc = subprocess.call(
        [sys.executable, str(Path(__file__).resolve().parent / "validate_migration_compat.py")],
        cwd=str(ROOT),
    )
    if rc != 0:
        tqdm.write("PRE validation failed — aborting load")
        return rc
    tqdm.write("PRE validation: PASS")

    pg = _pg()
    try:
        drop_gist(pg)
    finally:
        pg.close()

    overall = tqdm(
        total=total_rows,
        desc="Overall",
        unit="rows",
        unit_scale=True,
        dynamic_ncols=True,
        mininterval=0.25,
        bar_format=(
            "{l_bar}{bar}| {n_fmt}/{total_fmt} "
            "[{elapsed}<{remaining}, {rate_fmt}] {postfix}"
        ),
    )
    overall.set_postfix_str("starting")

    try:
        # Parallel medium tables — progress jumps by full table when each finishes
        overall.set_postfix_str(f"parallel x{MAX_WORKERS}")
        with ProcessPoolExecutor(max_workers=MAX_WORKERS) as ex:
            futs = {ex.submit(copy_table, t, False): t for t in PARALLEL_TABLES}
            for fut in as_completed(futs):
                table, n, dt = fut.result()
                overall.update(exp.get(table, n))
                overall.set_postfix_str(f"done {table} ({dt:.0f}s)")
                tqdm.write(f"  ✓ {table}: {n:,} rows in {dt:.1f}s")

        # Huge tables — live per-table bar + live overall timer
        for t in SEQUENTIAL_TABLES:
            overall.set_postfix_str(f"loading {t}")
            table, n, dt = copy_table(t, show_pbar=True, overall=overall)
            tqdm.write(f"  ✓ {table}: {n:,} rows in {dt:.1f}s ({n/max(dt,0.1):,.0f} rows/s)")

        pg = _pg()
        try:
            overall.set_postfix_str("building geom")
            build_geom(pg, overall)
            overall.set_postfix_str("rebuilding GiST")
            rebuild_gist(pg, overall)
            overall.set_postfix_str("ANALYZE")
            analyze_all(pg)
        finally:
            pg.close()

        overall.set_postfix_str("complete")
        overall.n = overall.total
        overall.refresh()
    finally:
        overall.close()

    elapsed = time.time() - wall0
    tqdm.write(f"Load wall time: {elapsed/60:.1f} min ({elapsed:.0f}s)")
    tqdm.write("=== POST: row parity ===")
    errs = count_parity()
    if errs:
        for e in errs:
            tqdm.write(f"FAIL: {e}")
        tqdm.write("POST parity: FAIL")
        return 1
    tqdm.write("POST parity: PASS")

    tqdm.write("=== POST: scale readiness ===")
    rc2 = subprocess.call(
        [sys.executable, str(Path(__file__).resolve().parent / "validate_scale_readiness.py")],
        cwd=str(ROOT),
    )
    return rc2


if __name__ == "__main__":
    import multiprocessing as mp
    mp.freeze_support()
    raise SystemExit(main())
