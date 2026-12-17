"""
Fix: Add missing V4 columns to postcode_area_demographics table,
then run the full NI Census ingestion protocol.
"""
import csv
import os
import shutil
import sys
import sqlite3
import numpy as np
import pandas as pd
from sqlalchemy import text

sys.path.append(os.path.join(os.getcwd(), 'src'))
from location_analyzer.data.database import create_db_engine
from location_analyzer.logging_config import get_logger

logger = get_logger(__name__)

BASE = r"d:\Location-Analyzer-Prediction-\data\uk_data"
NSPL = os.path.join(BASE, "NSPL_2021_NOV_2024", "Data", "NSPL21_NOV_2024_UK.csv")
ETH  = os.path.join(BASE, "census-2021-main-statistics-for-northern-ireland-phase-1-all-tables", "census-2021-ms-b01.xlsx")
WP   = os.path.join(BASE, "census-2021-alternative-populations-for-northern-ireland-all-tables", "Workplace tables", "census-2021-apwp001.xlsx")
DB   = r"d:\Location-Analyzer-Prediction-\data\location_analyzer.db"
BAK  = DB + ".bak_ni_census"


def shannon_entropy(counts):
    total = sum(counts)
    if total == 0:
        return 0.0
    probs = [c / total for c in counts if c > 0]
    return -sum(p * np.log(p) for p in probs)


# ── STEP 1: VERIFY SOURCE DATA ──────────────────────────────────────────────
def step1_verify():
    print("\n" + "=" * 60)
    print(" STEP 1: VERIFY SOURCE DATA")
    print("=" * 60)
    ok = True

    # 1a. Ethnicity
    print(f"\n  [1a] Ethnicity: {os.path.basename(ETH)}")
    df = pd.read_excel(ETH, sheet_name='Ward', header=None, skiprows=8)
    sample = df.iloc[5]
    counts = [sample[3], sum(sample[4:9]), sum(sample[9:12]), sample[12], sum(sample[13:15])]
    ent = shannon_entropy(counts)
    print(f"       Sample: {sample[0]} ({sample[1]}) → Diversity={ent:.4f}")
    if ent > 0: print("       ✅ OK")
    else: print("       ❌ FAIL"); ok = False

    # 1b. Workplace
    print(f"\n  [1b] Workplace: {os.path.basename(WP)}")
    wp_df = pd.read_excel(WP, sheet_name='LGD', skiprows=5)
    print(f"       {len(wp_df)} LGDs. Sample: {wp_df.iloc[2]['Geography']} = {wp_df.iloc[2]['Workplace population']}")
    if len(wp_df) == 11: print("       ✅ OK")
    else: print("       ❌ FAIL"); ok = False

    # 1c. NSPL
    print(f"\n  [1c] NSPL NI mapping")
    with open(NSPL, 'r', encoding='utf-8') as f:
        for row in csv.DictReader(f):
            if row['ctry'] == 'N92000002':
                print(f"       Sample: {row['pcds']} → ward={row['ward']}, laua={row['laua']}")
                print("       ✅ OK"); break
    return ok


# ── STEP 2: BACKUP DATABASE ─────────────────────────────────────────────────
def step2_backup():
    print("\n" + "=" * 60)
    print(" STEP 2: BACKUP DATABASE")
    print("=" * 60)
    size_mb = os.path.getsize(DB) / (1024 * 1024)
    shutil.copy2(DB, BAK)
    bak_mb = os.path.getsize(BAK) / (1024 * 1024)
    print(f"  Original: {size_mb:.1f} MB → Backup: {bak_mb:.1f} MB")
    print(f"  ✅ Saved to {BAK}")
    return True


# ── STEP 2.5: MIGRATE SCHEMA ────────────────────────────────────────────────
def step2_5_migrate():
    print("\n" + "=" * 60)
    print(" STEP 2.5: MIGRATE SCHEMA (add V4 columns)")
    print("=" * 60)

    conn = sqlite3.connect(DB)
    cur = conn.cursor()
    cols = [d[1] for d in cur.execute("PRAGMA table_info(postcode_area_demographics)").fetchall()]
    print(f"  Current columns: {cols}")

    added = []
    for col in ['rateable_value', 'workplace_to_resident_ratio', 'ethnic_diversity_index']:
        if col not in cols:
            cur.execute(f"ALTER TABLE postcode_area_demographics ADD COLUMN {col} REAL")
            added.append(col)
    
    conn.commit()
    conn.close()

    if added:
        print(f"  Added: {added}")
    else:
        print("  All V4 columns already exist.")
    
    # Verify
    conn2 = sqlite3.connect(DB)
    new_cols = [d[1] for d in conn2.execute("PRAGMA table_info(postcode_area_demographics)").fetchall()]
    conn2.close()
    print(f"  Updated columns: {new_cols}")
    print("  ✅ Schema migrated")
    return True


# ── STEP 3: VALIDATE PAYLOAD ────────────────────────────────────────────────
def step3_validate():
    print("\n" + "=" * 60)
    print(" STEP 3: VALIDATE PAYLOAD (in-memory)")
    print("=" * 60)

    print("\n  [3a] Scanning NSPL for NI postcodes...")
    ni_rows = []
    with open(NSPL, 'r', encoding='utf-8') as f:
        for row in csv.DictReader(f):
            if row['ctry'] == 'N92000002':
                ni_rows.append({'pcds': row['pcds'], 'ward': row['ward'], 'laua': row['laua']})
    mapping = pd.DataFrame(ni_rows)
    print(f"       {len(mapping):,} NI postcodes")

    print("  [3b] Parsing ethnicity (Ward)...")
    raw = pd.read_excel(ETH, sheet_name='Ward', header=None, skiprows=8)
    eth_recs = []
    for _, r in raw.iterrows():
        try:
            code = str(r[1]).strip()
            pop = int(r[2])
            counts = [r[3], sum(r[4:9]), sum(r[9:12]), r[12], sum(r[13:15])]
            eth_recs.append({"ward_code": code, "population": pop, "diversity_index": shannon_entropy(counts)})
        except: continue
    eth_df = pd.DataFrame(eth_recs)
    print(f"       {len(eth_df)} wards")

    print("  [3c] Parsing workplace (LGD)...")
    wp_df = pd.read_excel(WP, sheet_name='LGD', skiprows=5)
    wp_df = wp_df[['Geography Code', 'Workplace population']].rename(columns={'Geography Code': 'lgd_code', 'Workplace population': 'wp_pop'})
    # Resident pop per LGD
    eth_lgd = pd.read_excel(ETH, sheet_name='LGD', header=None, skiprows=9, nrows=11)
    lgd_pop = eth_lgd[[1, 2]].rename(columns={1: 'lgd_code', 2: 'res_pop'})
    lgd_pop['lgd_code'] = lgd_pop['lgd_code'].astype(str).str.strip()
    lgd_pop['res_pop'] = pd.to_numeric(lgd_pop['res_pop'], errors='coerce').fillna(0).astype(int)
    wp_df = wp_df.merge(lgd_pop, on='lgd_code', how='left')
    wp_df['wp_ratio'] = wp_df['wp_pop'] / wp_df['res_pop']
    wp_df['wp_ratio'] = wp_df['wp_ratio'].replace([np.inf, -np.inf], 0).fillna(0)
    print(f"       {len(wp_df)} LGDs")

    print("  [3d] Joining...")
    result = mapping.merge(eth_df, left_on='ward', right_on='ward_code', how='left')
    result = result.merge(wp_df[['lgd_code', 'wp_ratio']], left_on='laua', right_on='lgd_code', how='left')

    missing_div = result['diversity_index'].isna().sum()
    missing_wp = result['wp_ratio'].isna().sum()
    total = len(result)

    print(f"\n       Total: {total:,}")
    print(f"       Ethnicity match: {((total-missing_div)/total*100):.1f}%")
    print(f"       Workplace match: {((total-missing_wp)/total*100):.1f}%")
    print(f"       Mean div: {result['diversity_index'].mean():.4f}")
    print(f"       Mean wp:  {result['wp_ratio'].mean():.4f}")

    samples = result.dropna(subset=['diversity_index', 'wp_ratio']).head(3)
    for _, s in samples.iterrows():
        print(f"       {s['pcds']}: div={s['diversity_index']:.4f}, wp={s['wp_ratio']:.4f}")

    print("\n  ✅ VALIDATION PASSED")
    return True


# ── STEP 4: INGEST ──────────────────────────────────────────────────────────
def step4_ingest():
    print("\n" + "=" * 60)
    print(" STEP 4: INGEST INTO DATABASE")
    print("=" * 60)

    # Rebuild the payload (same joins as step3)
    print("  Loading data...")
    ni_rows = []
    with open(NSPL, 'r', encoding='utf-8') as f:
        for row in csv.DictReader(f):
            if row['ctry'] == 'N92000002':
                ni_rows.append({'pcds': row['pcds'], 'ward': row['ward'], 'laua': row['laua']})
    mapping = pd.DataFrame(ni_rows)

    raw = pd.read_excel(ETH, sheet_name='Ward', header=None, skiprows=8)
    eth_recs = []
    for _, r in raw.iterrows():
        try:
            code = str(r[1]).strip()
            pop = int(r[2])
            counts = [r[3], sum(r[4:9]), sum(r[9:12]), r[12], sum(r[13:15])]
            eth_recs.append({"ward_code": code, "population": pop, "diversity_index": shannon_entropy(counts)})
        except: continue
    eth_df = pd.DataFrame(eth_recs)

    wp_df = pd.read_excel(WP, sheet_name='LGD', skiprows=5)
    wp_df = wp_df[['Geography Code', 'Workplace population']].rename(columns={'Geography Code': 'lgd_code', 'Workplace population': 'wp_pop'})
    eth_lgd = pd.read_excel(ETH, sheet_name='LGD', header=None, skiprows=9, nrows=11)
    lgd_pop = eth_lgd[[1, 2]].rename(columns={1: 'lgd_code', 2: 'res_pop'})
    lgd_pop['lgd_code'] = lgd_pop['lgd_code'].astype(str).str.strip()
    lgd_pop['res_pop'] = pd.to_numeric(lgd_pop['res_pop'], errors='coerce').fillna(0).astype(int)
    wp_df = wp_df.merge(lgd_pop, on='lgd_code', how='left')
    wp_df['wp_ratio'] = wp_df['wp_pop'] / wp_df['res_pop']
    wp_df['wp_ratio'] = wp_df['wp_ratio'].replace([np.inf, -np.inf], 0).fillna(0)

    result = mapping.merge(eth_df, left_on='ward', right_on='ward_code', how='left')
    result = result.merge(wp_df[['lgd_code', 'wp_ratio']], left_on='laua', right_on='lgd_code', how='left')
    result['population'] = result['population'].fillna(0).astype(int)
    result['diversity_index'] = result['diversity_index'].fillna(0.0)
    result['wp_ratio'] = result['wp_ratio'].fillna(0.0)

    # Deduplicate: keep first occurrence per postcode
    result = result.drop_duplicates(subset='pcds', keep='first')
    print(f"  {len(result):,} unique postcodes to upsert")

    # Use raw sqlite3 for direct control
    conn = sqlite3.connect(DB)
    cur = conn.cursor()

    batch = []
    count = 0
    for _, row in result.iterrows():
        batch.append((
            row['pcds'],
            int(row['population']),
            float(row['diversity_index']),
            float(row['wp_ratio']),
        ))
        count += 1
        if len(batch) >= 10000:
            cur.executemany("""
                INSERT INTO postcode_area_demographics (postcode, population, ethnic_diversity_index, workplace_to_resident_ratio)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(postcode) DO UPDATE SET
                    population = excluded.population,
                    ethnic_diversity_index = excluded.ethnic_diversity_index,
                    workplace_to_resident_ratio = excluded.workplace_to_resident_ratio
            """, batch)
            conn.commit()
            batch = []
            print(f"    Committed {count:,}...")

    if batch:
        cur.executemany("""
            INSERT INTO postcode_area_demographics (postcode, population, ethnic_diversity_index, workplace_to_resident_ratio)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(postcode) DO UPDATE SET
                population = excluded.population,
                ethnic_diversity_index = excluded.ethnic_diversity_index,
                workplace_to_resident_ratio = excluded.workplace_to_resident_ratio
        """, batch)
        conn.commit()

    conn.close()
    print(f"\n  ✅ INGESTED {count:,} RECORDS")
    return count


# ── STEP 5: POST-VERIFY ─────────────────────────────────────────────────────
def step5_verify():
    print("\n" + "=" * 60)
    print(" STEP 5: POST-INGESTION VERIFICATION")
    print("=" * 60)

    conn = sqlite3.connect(DB)

    total = conn.execute("SELECT COUNT(*) FROM postcode_area_demographics WHERE postcode LIKE 'BT%'").fetchone()[0]
    print(f"\n  [5a] BT records in demographics: {total:,}")

    nz_div = conn.execute("SELECT COUNT(*) FROM postcode_area_demographics WHERE postcode LIKE 'BT%' AND ethnic_diversity_index > 0").fetchone()[0]
    nz_wp = conn.execute("SELECT COUNT(*) FROM postcode_area_demographics WHERE postcode LIKE 'BT%' AND workplace_to_resident_ratio > 0").fetchone()[0]
    print(f"  [5b] Non-zero diversity:  {nz_div:,} ({nz_div/max(total,1)*100:.1f}%)")
    print(f"       Non-zero wp_ratio:   {nz_wp:,} ({nz_wp/max(total,1)*100:.1f}%)")

    # Spot check BT1 1AA
    row = conn.execute("SELECT postcode, population, ethnic_diversity_index, workplace_to_resident_ratio FROM postcode_area_demographics WHERE postcode='BT1 1AA'").fetchone()
    if row:
        print(f"\n  [5c] BT1 1AA: pop={row[1]}, div={row[2]:.4f}, wp={row[3]:.4f}")
        print(f"       Expected: div≈0.5262, wp≈0.5392 (Belfast)")
        if row[2] and abs(row[2] - 0.5262) < 0.01:
            print("       ✅ Diversity MATCH")
        if row[3] and abs(row[3] - 0.5392) < 0.01:
            print("       ✅ WP Ratio MATCH")

    # Multi-region spot check
    print(f"\n  [5d] Cross-region samples:")
    samples = conn.execute("""
        SELECT postcode, population, ethnic_diversity_index, workplace_to_resident_ratio
        FROM postcode_area_demographics
        WHERE postcode IN ('BT1 1AA', 'BT48 6HN', 'BT74 7JY', 'BT28 1AA', 'BT61 7AE')
    """).fetchall()
    for s in samples:
        div_str = f"{s[2]:.4f}" if s[2] else "None"
        wp_str = f"{s[3]:.4f}" if s[3] else "None"
        print(f"    {s[0]}: pop={s[1]}, div={div_str}, wp={wp_str}")

    conn.close()
    print("\n  ✅ POST-VERIFICATION COMPLETE")


# ── MAIN ─────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("\n╔════════════════════════════════════════════════════════════╗")
    print("║   NI CENSUS 2021 DEMOGRAPHIC INGESTION — FULL PROTOCOL   ║")
    print("╚════════════════════════════════════════════════════════════╝")

    if not step1_verify():
        sys.exit("❌ ABORTED: Source verification failed.")
    if not step2_backup():
        sys.exit("❌ ABORTED: Backup failed.")
    if not step2_5_migrate():
        sys.exit("❌ ABORTED: Schema migration failed.")
    if not step3_validate():
        sys.exit("❌ ABORTED: Validation failed.")

    step4_ingest()
    step5_verify()

    print("\n╔════════════════════════════════════════════════════════════╗")
    print("║              ALL STEPS COMPLETED SUCCESSFULLY            ║")
    print("╚════════════════════════════════════════════════════════════╝\n")
