"""
Fix NI Religion Data — Map Muslim counts from SDZ-level 19-category Religion 
down to DZ-level using label-based DZ→SDZ mapping.

Root cause: NISRA 8-category Religion CSV groups Islam under 'Other religions'.
Fix: Use 19-category SDZ-level data which has 'Other Religions: Muslim' explicitly.
Mapping: DZ label 'Castle_Q3' → SDZ label 'Castle_Q' (strip trailing digit from DZ label).
Muslim % at SDZ level is applied to all child DZs proportionally.
"""
import pandas as pd
import sqlite3
import os

DB_PATH = r"d:\Location-Analyzer-Prediction-\data\uk_data\uk_master.db"
NI_RAW = r"d:\Location-Analyzer-Prediction-\data\uk_data\ni_raw"

def fix_religion():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # ─── 1. Build DZ code → DZ label mapping from Population XLSX ───
    print("Step 1: Building DZ code → label mapping...")
    df_pop = pd.read_excel(os.path.join(NI_RAW, "phase1", "census-2021-ms-a01.xlsx"),
                           sheet_name="DZ", skiprows=5)
    dz_map = df_pop[['Geography Code', 'Geography']].rename(
        columns={'Geography Code': 'dz_code', 'Geography': 'dz_label'})
    print(f"  DZ codes mapped: {len(dz_map)}")

    # ─── 2. Derive SDZ label from DZ label ───
    # DZ label: 'Castle_Q3' → SDZ label: 'Castle_Q' (strip trailing digits)
    print("Step 2: Deriving SDZ labels from DZ labels...")
    dz_map['sdz_label'] = dz_map['dz_label'].str.replace(r'\d+$', '', regex=True)
    print(f"  Sample mapping:")
    for _, r in dz_map.head(10).iterrows():
        print(f"    {r['dz_code']} ({r['dz_label']}) → SDZ: {r['sdz_label']}")

    # ─── 3. Load 19-category SDZ Religion CSV ───
    print("\nStep 3: Loading 19-category SDZ Religion CSV...")
    df_rel = pd.read_csv(os.path.join(NI_RAW, "religion_19cat_sdz.csv"))
    sdz_label_col = 'Census 2021 Super Data Zone Label'
    sdz_code_col = 'Census 2021 Super Data Zone Code'
    rel_label_col = 'Religion - 19 Categories Label'

    # Build SDZ label → SDZ code mapping
    sdz_label_to_code = df_rel[[sdz_code_col, sdz_label_col]].drop_duplicates()
    sdz_label_to_code = sdz_label_to_code.set_index(sdz_label_col)[sdz_code_col].to_dict()
    print(f"  SDZ unique zones: {len(sdz_label_to_code)}")

    # ─── 4. Extract Muslim counts per SDZ ───
    print("\nStep 4: Extracting Muslim counts per SDZ...")
    muslim_rows = df_rel[df_rel[rel_label_col] == 'Other Religions: Muslim']
    sdz_muslim = muslim_rows.set_index(sdz_code_col)['Count'].to_dict()
    print(f"  SDZs with Muslim data: {len(sdz_muslim)}")
    print(f"  SDZs with Muslim > 0: {sum(1 for v in sdz_muslim.values() if v > 0)}")

    # Total religion per SDZ (for percent calculation)
    sdz_total = df_rel.groupby(sdz_code_col)['Count'].sum().to_dict()

    # ─── 5. Map DZ → SDZ → Muslim count ───
    print("\nStep 5: Mapping DZ → SDZ → Muslim count...")
    # Join DZ label → SDZ label → SDZ code
    dz_map['sdz_code'] = dz_map['sdz_label'].map(sdz_label_to_code)
    
    # Check mapping success
    mapped = dz_map['sdz_code'].notna().sum()
    unmapped = dz_map['sdz_code'].isna().sum()
    print(f"  Mapped: {mapped}, Unmapped: {unmapped}")
    
    if unmapped > 0:
        unmapped_labels = dz_map[dz_map['sdz_code'].isna()]['sdz_label'].unique()
        print(f"  Unmapped SDZ labels (first 10): {unmapped_labels[:10]}")
    
    # For each DZ, get Muslim count from its parent SDZ
    # We'll use SDZ-level Muslim % × DZ population as the estimate
    dz_map['sdz_muslim'] = dz_map['sdz_code'].map(sdz_muslim).fillna(0).astype(int)
    dz_map['sdz_total'] = dz_map['sdz_code'].map(sdz_total).fillna(1).astype(int)
    dz_map['muslim_pct'] = dz_map['sdz_muslim'] / dz_map['sdz_total']

    # Get DZ population for proportional estimation
    dz_pop = dict(zip(df_pop['Geography Code'], df_pop['All usual residents']))
    dz_map['dz_pop'] = dz_map['dz_code'].map(dz_pop).fillna(0).astype(int)
    dz_map['estimated_muslim'] = (dz_map['muslim_pct'] * dz_map['dz_pop']).round(0).astype(int)

    print(f"\n  Sample results:")
    for _, r in dz_map[dz_map['estimated_muslim'] > 0].head(10).iterrows():
        print(f"    DZ {r['dz_code']} ({r['dz_label']}): Muslim≈{r['estimated_muslim']} "
              f"(SDZ {r['sdz_code']}: {r['sdz_muslim']}/{r['sdz_total']} = {r['muslim_pct']:.4f})")

    # ─── 6. Update ni_census_data ───
    print("\nStep 6: Updating ni_census_data...")
    update_count = 0
    for _, r in dz_map.iterrows():
        cursor.execute("UPDATE ni_census_data SET muslim = ? WHERE dz_code = ?",
                       (int(r['estimated_muslim']), r['dz_code']))
        if cursor.rowcount > 0:
            update_count += 1

    conn.commit()

    # ─── 7. Verify ───
    print(f"\nStep 7: Verification...")
    cursor.execute("SELECT COUNT(*) FROM ni_census_data WHERE muslim > 0")
    nonzero = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM ni_census_data WHERE muslim = 0")
    zero = cursor.fetchone()[0]
    print(f"  Muslim > 0: {nonzero}")
    print(f"  Muslim = 0: {zero}")
    
    # Check BT1 1AA (N20000855 = Castle_Q3)
    cursor.execute("SELECT muslim, total_rel FROM ni_census_data WHERE dz_code = 'N20000855'")
    row = cursor.fetchone()
    print(f"\n  BT1 1AA (N20000855): muslim={row[0]}, total_rel={row[1]}, "
          f"percent_muslim={row[0]/row[1]:.4f}")

    conn.close()
    print(f"\n✅ RELIGION FIX COMPLETE — Updated {update_count} Data Zones")

if __name__ == "__main__":
    fix_religion()
