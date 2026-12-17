"""
Full NI Data Audit — Compare every value in ni_census_data against raw source files.
Also discovers the DZ-to-SDZ mapping needed for religion fix.
"""
import pandas as pd
import sqlite3
import os

DB_PATH = r"d:\Location-Analyzer-Prediction-\data\uk_data\uk_master.db"
NI_RAW = r"d:\Location-Analyzer-Prediction-\data\uk_data\ni_raw"

def audit():
    conn = sqlite3.connect(DB_PATH)

    # ─── 1. DB Schema & Counts ───
    print("=" * 60)
    print("1. DATABASE STATE")
    print("=" * 60)
    cursor = conn.cursor()
    cursor.execute("PRAGMA table_info(ni_census_data)")
    print("ni_census_data columns:")
    for c in cursor.fetchall():
        print(f"  {c}")

    cursor.execute("SELECT COUNT(*) FROM ni_census_data")
    print(f"\nTotal rows: {cursor.fetchone()[0]}")

    cursor.execute("PRAGMA table_info(postcode_index)")
    print("\npostcode_index columns:")
    for c in cursor.fetchall():
        print(f"  {c}")

    # All tables in DB
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
    print(f"\nAll tables: {[t[0] for t in cursor.fetchall()]}")

    # ─── 2. Sample a DZ code and check every field ───
    print("\n" + "=" * 60)
    print("2. FIELD-BY-FIELD AUDIT FOR N20000855 (BT1 1AA)")
    print("=" * 60)
    test_dz = "N20000855"

    cursor.execute("SELECT * FROM ni_census_data WHERE dz_code = ?", (test_dz,))
    db_row = dict(zip([d[0] for d in cursor.description], cursor.fetchone()))
    print(f"\nDB values: {db_row}")

    # 2a. Population (XLSX)
    print("\n--- Population (XLSX DZ sheet) ---")
    df_pop = pd.read_excel(os.path.join(NI_RAW, "phase1", "census-2021-ms-a01.xlsx"),
                           sheet_name="DZ", skiprows=5)
    row = df_pop[df_pop['Geography Code'] == test_dz]
    raw_pop = int(row['All usual residents'].iloc[0])
    db_pop = db_row['population']
    match = "✅" if raw_pop == db_pop else "❌"
    print(f"  Raw: {raw_pop}, DB: {db_pop} {match}")

    # 2b. Households (XLSX)
    print("\n--- Households (XLSX DZ sheet) ---")
    df_hh = pd.read_excel(os.path.join(NI_RAW, "phase1", "census-2021-ms-e01.xlsx"),
                          sheet_name="DZ", skiprows=5)
    row = df_hh[df_hh['Geography code'] == test_dz]
    raw_hh = int(row['All households'].iloc[0])
    db_hh = db_row['households']
    match = "✅" if raw_hh == db_hh else "❌"
    print(f"  Raw: {raw_hh}, DB: {db_hh} {match}")

    # 2c. Ethnicity (CSV)
    print("\n--- Ethnicity (CSV) ---")
    df_eth = pd.read_csv(os.path.join(NI_RAW, "ethnicity_dz.csv"))
    eth_dz = df_eth[df_eth['Census 2021 Data Zone Code'] == test_dz]
    raw_white = int(eth_dz[eth_dz['Ethnic Group Label'] == 'White']['Count'].iloc[0])
    raw_nonwhite = int(eth_dz[eth_dz['Ethnic Group Label'] != 'White']['Count'].sum())
    db_white = db_row['white']
    db_nonwhite = db_row['non_white']
    match_w = "✅" if raw_white == db_white else "❌"
    match_nw = "✅" if raw_nonwhite == db_nonwhite else "❌"
    print(f"  Raw White: {raw_white}, DB: {db_white} {match_w}")
    print(f"  Raw Non-White: {raw_nonwhite}, DB: {db_nonwhite} {match_nw}")

    # 2d. Religion (8-cat CSV — this is the BROKEN one)
    print("\n--- Religion (8-cat CSV — KNOWN BROKEN) ---")
    df_rel = pd.read_csv(os.path.join(NI_RAW, "religion_dz.csv"))
    rel_dz = df_rel[df_rel['Census 2021 Data Zone Code'] == test_dz]
    print("  Available labels:")
    for _, r in rel_dz.iterrows():
        print(f"    {r['Religion - 8 Categories Label']}: {r['Count']}")
    print(f"  DB muslim: {db_row['muslim']} (EXPECTED 0 — no Muslim label in 8-cat)")
    print(f"  DB total_rel: {db_row['total_rel']}")

    # 2e. Religion (19-cat SDZ — the FIX)
    print("\n--- Religion (19-cat SDZ — THE FIX) ---")
    df_rel19 = pd.read_csv(os.path.join(NI_RAW, "religion_19cat_sdz.csv"))
    sdz_col = 'Census 2021 Super Data Zone Code'
    rel_label_col = 'Religion - 19 Categories Label'
    # Find which SDZ this DZ belongs to
    # DZ label convention: DZ 'N20000855' has label 'Castle_Q3'
    # SDZ label convention: SDZ 'N21000XXX' has label 'Castle_Q'
    # Need to find DZ→SDZ mapping
    print(f"  SDZ codes sample: {df_rel19[sdz_col].unique()[:5]}")
    print(f"  SDZ labels sample: {df_rel19['Census 2021 Super Data Zone Label'].unique()[:5]}")

    # 2f. Labour (CSV)
    print("\n--- Labour / Economic Activity (CSV) ---")
    df_lab = pd.read_csv(os.path.join(NI_RAW, "labour_dz.csv"))
    lab_dz = df_lab[df_lab['Census 2021 Data Zone Code'] == test_dz]
    raw_working = int(lab_dz[lab_dz['Economic Activity Label'].str.contains('In employment', na=False)]['Count'].sum())
    raw_unemployed = int(lab_dz[lab_dz['Economic Activity Label'].str.contains('Unemployed', na=False)]['Count'].sum())
    db_working = db_row['working']
    db_unemployed = db_row['unemployed']
    match_work = "✅" if raw_working == db_working else "❌"
    match_unemp = "✅" if raw_unemployed == db_unemployed else "❌"
    print(f"  Raw Working: {raw_working}, DB: {db_working} {match_work}")
    print(f"  Raw Unemployed: {raw_unemployed}, DB: {db_unemployed} {match_unemp}")
    print("  All raw categories:")
    for _, r in lab_dz.iterrows():
        print(f"    {r['Economic Activity Label']}: {r['Count']}")

    # 2g. Social Grade (CSV)
    print("\n--- Social Grade (CSV) ---")
    df_sg = pd.read_csv(os.path.join(NI_RAW, "social_grade_dz.csv"))
    sg_dz = df_sg[df_sg['Census 2021 Data Zone Code'] == test_dz]
    print("  All raw categories:")
    for _, r in sg_dz.iterrows():
        print(f"    {r['Approximated Social Grade Label']}: {r['Count']}")
    db_ab = db_row['ab']
    db_c1c2 = db_row['c1c2']
    db_de = db_row['de']
    print(f"  DB ab: {db_ab}, c1c2: {db_c1c2}, de: {db_de}")

    # ─── 3. GLOBAL AUDIT: Spot-check nulls and zeros ───
    print("\n" + "=" * 60)
    print("3. GLOBAL NULL/ZERO AUDIT")
    print("=" * 60)
    df_db = pd.read_sql("SELECT * FROM ni_census_data", conn)
    for col in ['population', 'households', 'white', 'non_white', 'muslim',
                'total_rel', 'working', 'unemployed', 'total_eco', 'ab', 'c1c2', 'de']:
        nulls = df_db[col].isna().sum()
        zeros = (df_db[col] == 0).sum()
        print(f"  {col:15s}: nulls={nulls}, zeros={zeros}, min={df_db[col].min()}, max={df_db[col].max()}")

    # ─── 4. DZ-to-SDZ Mapping Discovery ───
    print("\n" + "=" * 60)
    print("4. DZ-TO-SDZ MAPPING DISCOVERY")
    print("=" * 60)
    # Check the Population XLSX — SDZ sheet has SDZ codes
    df_sdz = pd.read_excel(os.path.join(NI_RAW, "phase1", "census-2021-ms-a01.xlsx"),
                           sheet_name="SDZ", skiprows=5, nrows=5)
    print(f"SDZ sheet columns: {list(df_sdz.columns)}")
    print(df_sdz[['Geography Code', 'Geography']].head())

    # Check if DZ labels encode their parent SDZ
    # e.g., DZ label 'Castle_Q3' → SDZ label 'Castle_Q'
    dz_labels = df_pop[['Geography Code', 'Geography']].head(10)
    print(f"\nDZ code→label samples:")
    print(dz_labels.to_string())

    conn.close()
    print("\n✅ AUDIT COMPLETE")

if __name__ == "__main__":
    audit()
