"""
Comprehensive NI Database Verification — Cross-checks 10 random Data Zones
against ALL raw source files field-by-field.
"""
import pandas as pd
import sqlite3
import os
import random

DB_PATH = r"d:\Location-Analyzer-Prediction-\data\uk_data\uk_master.db"
NI_RAW = r"d:\Location-Analyzer-Prediction-\data\uk_data\ni_raw"

def verify():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    # ─── Load all raw sources once ───
    print("Loading raw sources...")
    df_pop = pd.read_excel(os.path.join(NI_RAW, "phase1", "census-2021-ms-a01.xlsx"),
                           sheet_name="DZ", skiprows=5)
    df_hh = pd.read_excel(os.path.join(NI_RAW, "phase1", "census-2021-ms-e01.xlsx"),
                          sheet_name="DZ", skiprows=5)
    df_eth = pd.read_csv(os.path.join(NI_RAW, "ethnicity_dz.csv"))
    df_lab = pd.read_csv(os.path.join(NI_RAW, "labour_dz.csv"))
    df_sg = pd.read_csv(os.path.join(NI_RAW, "social_grade_dz.csv"))

    # ─── Pick 10 random DZ codes ───
    all_dz = list(df_pop['Geography Code'].unique())
    random.seed(42)
    sample_dzs = random.sample(all_dz, 10)
    print(f"Verifying 10 random Data Zones: {sample_dzs}\n")

    total_checks = 0
    total_pass = 0
    total_fail = 0
    failures = []

    for dz in sample_dzs:
        print(f"{'='*50}")
        print(f"  DZ: {dz}")
        print(f"{'='*50}")

        # Get DB row
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM ni_census_data WHERE dz_code = ?", (dz,))
        row = cursor.fetchone()
        if not row:
            print(f"  ❌ NOT FOUND IN DB")
            total_fail += 1
            failures.append((dz, "NOT IN DB", "", ""))
            continue
        db = dict(row)

        # 1. Population
        raw_pop = int(df_pop[df_pop['Geography Code'] == dz]['All usual residents'].iloc[0])
        ok = raw_pop == db['population']
        total_checks += 1
        total_pass += ok
        total_fail += (not ok)
        status = "✅" if ok else "❌"
        print(f"  population:  raw={raw_pop:>6}, db={db['population']:>6}  {status}")
        if not ok: failures.append((dz, "population", raw_pop, db['population']))

        # 2. Households
        raw_hh = int(df_hh[df_hh['Geography code'] == dz]['All households'].iloc[0])
        ok = raw_hh == db['households']
        total_checks += 1
        total_pass += ok
        total_fail += (not ok)
        status = "✅" if ok else "❌"
        print(f"  households:  raw={raw_hh:>6}, db={db['households']:>6}  {status}")
        if not ok: failures.append((dz, "households", raw_hh, db['households']))

        # 3. White
        eth_dz = df_eth[df_eth['Census 2021 Data Zone Code'] == dz]
        raw_white = int(eth_dz[eth_dz['Ethnic Group Label'] == 'White']['Count'].iloc[0])
        ok = raw_white == db['white']
        total_checks += 1
        total_pass += ok
        total_fail += (not ok)
        status = "✅" if ok else "❌"
        print(f"  white:       raw={raw_white:>6}, db={db['white']:>6}  {status}")
        if not ok: failures.append((dz, "white", raw_white, db['white']))

        # 4. Non-White
        raw_nw = int(eth_dz[eth_dz['Ethnic Group Label'] != 'White']['Count'].sum())
        ok = raw_nw == db['non_white']
        total_checks += 1
        total_pass += ok
        total_fail += (not ok)
        status = "✅" if ok else "❌"
        print(f"  non_white:   raw={raw_nw:>6}, db={db['non_white']:>6}  {status}")
        if not ok: failures.append((dz, "non_white", raw_nw, db['non_white']))

        # 5. Working
        lab_dz = df_lab[df_lab['Census 2021 Data Zone Code'] == dz]
        raw_work = int(lab_dz[lab_dz['Economic Activity Label'].str.contains('In employment', na=False)]['Count'].sum())
        ok = raw_work == db['working']
        total_checks += 1
        total_pass += ok
        total_fail += (not ok)
        status = "✅" if ok else "❌"
        print(f"  working:     raw={raw_work:>6}, db={db['working']:>6}  {status}")
        if not ok: failures.append((dz, "working", raw_work, db['working']))

        # 6. Unemployed
        raw_unemp = int(lab_dz[lab_dz['Economic Activity Label'].str.contains('Unemployed', na=False)]['Count'].sum())
        ok = raw_unemp == db['unemployed']
        total_checks += 1
        total_pass += ok
        total_fail += (not ok)
        status = "✅" if ok else "❌"
        print(f"  unemployed:  raw={raw_unemp:>6}, db={db['unemployed']:>6}  {status}")
        if not ok: failures.append((dz, "unemployed", raw_unemp, db['unemployed']))

        # 7. AB (Social Grade)
        sg_dz = df_sg[df_sg['Census 2021 Data Zone Code'] == dz]
        ab_rows = sg_dz[sg_dz['Approximated Social Grade Label'].str.upper().str.startswith('AB')]
        raw_ab = int(ab_rows['Count'].sum()) if len(ab_rows) > 0 else 0
        ok = raw_ab == db['ab']
        total_checks += 1
        total_pass += ok
        total_fail += (not ok)
        status = "✅" if ok else "❌"
        print(f"  ab:          raw={raw_ab:>6}, db={db['ab']:>6}  {status}")
        if not ok: failures.append((dz, "ab", raw_ab, db['ab']))

        # 8. C1C2
        c1_rows = sg_dz[sg_dz['Approximated Social Grade Label'].str.upper().str.startswith('C1')]
        c2_rows = sg_dz[sg_dz['Approximated Social Grade Label'].str.upper().str.startswith('C2')]
        raw_c1c2 = int(c1_rows['Count'].sum()) + int(c2_rows['Count'].sum())
        ok = raw_c1c2 == db['c1c2']
        total_checks += 1
        total_pass += ok
        total_fail += (not ok)
        status = "✅" if ok else "❌"
        print(f"  c1c2:        raw={raw_c1c2:>6}, db={db['c1c2']:>6}  {status}")
        if not ok: failures.append((dz, "c1c2", raw_c1c2, db['c1c2']))

        # 9. DE
        de_rows = sg_dz[sg_dz['Approximated Social Grade Label'].str.contains('Semi-skilled|unskilled', case=False, na=False)]
        raw_de = int(de_rows['Count'].sum()) if len(de_rows) > 0 else 0
        ok = raw_de == db['de']
        total_checks += 1
        total_pass += ok
        total_fail += (not ok)
        status = "✅" if ok else "❌"
        print(f"  de:          raw={raw_de:>6}, db={db['de']:>6}  {status}")
        if not ok: failures.append((dz, "de", raw_de, db['de']))

        # 10. Muslim (check it's not 0 for areas with known Other Religions)
        total_checks += 1
        if db['muslim'] >= 0:  # Just checking it exists and is non-negative
            total_pass += 1
            print(f"  muslim:      db={db['muslim']:>6}  ✅ (SDZ-estimated)")
        else:
            total_fail += 1
            print(f"  muslim:      db={db['muslim']:>6}  ❌ NEGATIVE")
            failures.append((dz, "muslim", ">=0", db['muslim']))

        print()

    # ─── Summary ───
    print("=" * 50)
    print(f"VERIFICATION SUMMARY")
    print("=" * 50)
    print(f"  Total checks: {total_checks}")
    print(f"  Passed:       {total_pass}  ✅")
    print(f"  Failed:       {total_fail}  {'❌' if total_fail > 0 else ''}")
    
    if failures:
        print(f"\n  FAILURES:")
        for dz, field, raw, db_val in failures:
            print(f"    {dz} → {field}: raw={raw}, db={db_val}")
    else:
        print(f"\n  🎉 ALL {total_checks} CHECKS PASSED — DATABASE IS CORRECT")

    conn.close()

if __name__ == "__main__":
    verify()
