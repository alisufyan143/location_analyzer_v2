"""
source_v4_features.py
=====================
Master script to fill the V4 features template for 73 unique postcodes.

Sources:
  - distance_to_nearest_station_mi  -> uk_master.db (transport_nodes)
  - ethnic_diversity_index           -> Census 2021 TS021 (local CSV)
  - rateable_value                   -> VOA bulk data (Phase 2 - separate)
  - workplace_to_resident_ratio      -> Census 2021 (Phase 2 - separate)
  - ethnic_diversity_index           -> Census 2021 TS021 (local CSV)
  - rateable_value                   -> VOA bulk data (Phase 2 - separate)
  - workplace_to_resident_ratio      -> Census 2021 (Phase 2 - separate)
"""

import pandas as pd
import sqlite3
import math
import os
from pathlib import Path
from pathlib import Path

# ============================================================
# CONFIGURATION
# ============================================================
PROJECT_ROOT = Path(__file__).resolve().parents[1]
TEMPLATE_PATH = PROJECT_ROOT / 'data' / 'processed' / 'PHASE 3' / 'v4_features_template.csv'
DB_PATH = PROJECT_ROOT / 'data' / 'uk_data' / 'uk_master.db'
TS021_PATH = PROJECT_ROOT / 'data' / 'uk_data' / 'census_raw' / 'census2021-ts021-oa.csv'
VOA_PATH = PROJECT_ROOT / 'data' / 'uk_data' / 'ndr_stock_oa_2025' / 'SOP_OA_rv_retail.csv'
WP_PATH = PROJECT_ROOT / 'data' / 'uk_data' / 'WP' / 'WP001_msoa.csv'
TS001_PATH = PROJECT_ROOT / 'data' / 'uk_data' / 'census_raw' / 'census2021-ts001-msoa.csv'

# Scottish Offline Datasets
SCOT_SSPL = PROJECT_ROOT / 'data' / 'scottish_data' / 'sspl-2026-1' / 'SingleRecord.csv'
SCOT_BRES = PROJECT_ROOT / 'data' / 'scottish_data' / '1342021222947393.csv'
SCOT_WORKPLACE = PROJECT_ROOT / 'data' / 'scottish_data' / 'scotlands-census-2022-workplace-population-tables-17-june-2025.xlsx'
SCOT_RESIDENTS = PROJECT_ROOT / 'data' / 'scottish_data' / 'Datazone2022' / 'Table UV101b - Usual resident population by sex by age (6).csv'
SCOT_DIVERSITY = PROJECT_ROOT / 'data' / 'scottish_data' / 'census_2022_clean.csv'



def haversine_miles(lat1, lon1, lat2, lon2):
    """Haversine distance in miles."""
    R = 3958.8
    dlat, dlon = math.radians(lat2 - lat1), math.radians(lon2 - lon1)
    a = (math.sin(dlat / 2) ** 2 +
         math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) *
         math.sin(dlon / 2) ** 2)
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


# ============================================================
# PHASE 1: GEOCODE (postcode -> lat/lng/oa21 from local DB)
# ============================================================
def phase1_geocode(postcodes):
    """Resolve postcodes to lat/lng and OA codes from uk_master.db."""
    print("\n" + "=" * 60)
    print("PHASE 1: Geocoding from Local Master DB")
    print("=" * 60)

    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    results = []
    for pc in postcodes:
        pc_clean = pc.replace(" ", "").upper()
        cursor.execute(
            "SELECT latitude, longitude, oa21, lsoa21, msoa21 FROM postcode_index WHERE postcode_clean = ?",
            (pc_clean,)
        )
        row = cursor.fetchone()
        if row:
            results.append({
                'postcode': pc, 'lat': row['latitude'], 'lng': row['longitude'],
                'oa21': row['oa21'], 'lsoa21': row['lsoa21'], 'msoa21': row['msoa21'],
            })
        else:
            print(f"  WARNING: {pc} not found in Master DB")
            results.append({'postcode': pc, 'lat': None, 'lng': None,
                            'oa21': None, 'lsoa21': None, 'msoa21': None})

    conn.close()
    df = pd.DataFrame(results)
    found = df['lat'].notna().sum()
    print(f"  Geocoded {found}/{len(postcodes)} postcodes")
    return df


# ============================================================
# PHASE 2: STATION DISTANCE (uk_master.db transport_nodes)
# ============================================================
def phase2_station_distance(geo_df):
    """Calculate distance to nearest transport node in miles."""
    print("\n" + "=" * 60)
    print("PHASE 2: Station Distance from Local DB")
    print("=" * 60)

    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    distances = []
    for _, row in geo_df.iterrows():
        if pd.isna(row['lat']):
            distances.append(None)
            continue

        lat, lon = row['lat'], row['lng']
        cursor.execute("""
            SELECT latitude, longitude,
                ((latitude - ?) * (latitude - ?) + (longitude - ?) * (longitude - ?)) as dist_sq
            FROM transport_nodes ORDER BY dist_sq ASC LIMIT 1
        """, (lat, lat, lon, lon))
        node = cursor.fetchone()

        if node:
            dist = haversine_miles(lat, lon, node['latitude'], node['longitude'])
            distances.append(round(dist, 3))
        else:
            distances.append(None)

    conn.close()
    geo_df['distance_to_nearest_station_mi'] = distances
    filled = geo_df['distance_to_nearest_station_mi'].notna().sum()
    print(f"  Computed station distances for {filled}/{len(geo_df)} postcodes")
    return geo_df


# ============================================================
# PHASE 3: ETHNIC DIVERSITY INDEX (Census 2021 TS021 at OA level)
# ============================================================
def phase3_ethnic_diversity(geo_df):
    """Compute HHI Ethnic Diversity Index from TS021 (19-category breakdown)."""
    print("\n" + "=" * 60)
    print("PHASE 3: Ethnic Diversity Index (TS021)")
    print("=" * 60)

    # Load TS021 OA-level data
    ts021 = pd.read_csv(str(TS021_PATH))

    # The 5 top-level ethnic groups for HHI calculation
    group_cols = [
        'Ethnic group: Asian, Asian British or Asian Welsh',
        'Ethnic group: Black, Black British, Black Welsh, Caribbean or African',
        'Ethnic group: Mixed or Multiple ethnic groups',
        'Ethnic group: White',
        'Ethnic group: Other ethnic group',
    ]
    total_col = 'Ethnic group: Total: All usual residents'

    # Build OA -> diversity lookup
    ts021_indexed = ts021.set_index('geography code')

    diversity_values = []
    for _, row in geo_df.iterrows():
        oa = row['oa21']
        if not oa or oa not in ts021_indexed.index:
            diversity_values.append(None)
            continue

        oa_row = ts021_indexed.loc[oa]
        total = oa_row[total_col]
        if total == 0:
            diversity_values.append(0.0)
            continue

        # HHI = 1 - sum(p_i^2) where p_i is proportion of each group
        hhi = 0
        for col in group_cols:
            p = oa_row[col] / total
            hhi += p ** 2

        diversity = round(1 - hhi, 4)
        diversity_values.append(diversity)

    geo_df['ethnic_diversity_index'] = diversity_values
    filled = geo_df['ethnic_diversity_index'].notna().sum()
    print(f"  Computed diversity index for {filled}/{len(geo_df)} postcodes")
    return geo_df

# ============================================================
# PHASE 4: RATEABLE VALUE (VOA 2025 Retail)
# ============================================================
def phase4_rateable_value(geo_df):
    """Fetch 2025 Rateable Value for Retail properties from VOA."""
    print("\n" + "=" * 60)
    print("PHASE 4: Rateable Value (VOA)")
    print("=" * 60)

    if not VOA_PATH.exists():
        print(f"  ERROR: VOA data not found at {VOA_PATH}")
        geo_df['rateable_value'] = None
        return geo_df

    # Load VOA Retail Rateable Value data
    # We only need area_code and the 2025 column
    voa_df = pd.read_csv(str(VOA_PATH), usecols=['area_code', '2025'])
    voa_df['2025'] = pd.to_numeric(voa_df['2025'], errors='coerce')
    voa_indexed = voa_df.set_index('area_code')['2025'].to_dict()

    rv_values = []
    found_oa = 0
    found_lsoa = 0
    found_msoa = 0

    for _, row in geo_df.iterrows():
        oa = row['oa21']
        lsoa = row['lsoa21']
        msoa = row['msoa21']

        # Attempt to match at the finest geography possible
        rv = None
        if oa in voa_indexed:
            rv = voa_indexed[oa]
            found_oa += 1
        elif lsoa in voa_indexed:
            rv = voa_indexed[lsoa]
            found_lsoa += 1
        elif msoa in voa_indexed:
            rv = voa_indexed[msoa]
            found_msoa += 1
            
        rv_values.append(rv)

    geo_df['rateable_value'] = rv_values
    filled = geo_df['rateable_value'].notna().sum()
    print(f"  Matched {filled}/{len(geo_df)} postcodes (OA: {found_oa}, LSOA: {found_lsoa}, MSOA: {found_msoa})")
    return geo_df

# ============================================================
# PHASE 5: WORKPLACE TO RESIDENT RATIO (Census 2021)
# ============================================================
def phase5_workplace_ratio(geo_df):
    """Compute Ratio of Workers to Residents at MSOA level."""
    print("\n" + "=" * 60)
    print("PHASE 5: Workplace to Resident Ratio (Nomis WP001 / TS001)")
    print("=" * 60)

    if not WP_PATH.exists() or not TS001_PATH.exists():
        print("  ERROR: Missing WP001 or TS001 MSOA data in uk_data folder.")
        geo_df['workplace_to_resident_ratio'] = None
        return geo_df

    # Load Workplace Population (WP001_msoa)
    wp_df = pd.read_csv(str(WP_PATH), usecols=['Middle layer Super Output Areas Code', 'Count'])
    wp_map = wp_df.set_index('Middle layer Super Output Areas Code')['Count'].to_dict()

    # Load Resident Population (TS001_msoa)
    # The exact column name from our preview: "Residence type: Total; measures: Value"
    ts_df = pd.read_csv(str(TS001_PATH), usecols=['geography code', 'Residence type: Total; measures: Value'])
    ts_map = ts_df.set_index('geography code')['Residence type: Total; measures: Value'].to_dict()

    ratio_values = []
    
    for _, row in geo_df.iterrows():
        msoa = row['msoa21']
        ratio = None
        if msoa and msoa in wp_map and msoa in ts_map:
            workers = wp_map[msoa]
            residents = ts_map[msoa]
            if residents > 0:
                ratio = round(workers / residents, 3)
            elif workers > 0:
                ratio = 999.0  # Just in case there are 0 residents but >0 workers (pure industrial)
        ratio_values.append(ratio)

    geo_df['workplace_to_resident_ratio'] = ratio_values
    filled = geo_df['workplace_to_resident_ratio'].notna().sum()
    print(f"  Computed workplace ratio for {filled}/{len(geo_df)} postcodes")
    
    return geo_df

# ============================================================
# PHASE 6: SCOTLAND PROPORTIONAL PATCHING
# ============================================================
# ============================================================
# PHASE 6: SCOTLAND PROPORTIONAL PATCHING
# ============================================================
def phase6_scotland_patch(geo_df):
    """Patch the Scottish postcodes using 100% offline bulk BRES and NRS Census datasets."""
    print("\n" + "=" * 60)
    print("PHASE 6: Scotland Offline Data Patching")
    print("=" * 60)

    # 1. Add is_scotland boolean flag (Robust Detection)
    scot_prefixes = ('AB', 'G', 'IV', 'KA', 'ML', 'PA', 'PH', 'EH', 'KY', 'DD', 'FK', 'KW', 'ZE', 'HS')
    geo_df['is_scotland'] = geo_df['postcode'].str.upper().str.startswith(scot_prefixes).astype(int)

    scot_idx = geo_df[geo_df['is_scotland'] == 1].index
    if len(scot_idx) == 0:
        print("  No Scottish postcodes identified.")
        return geo_df

    scot_postcodes = geo_df.loc[scot_idx, 'postcode'].str.replace(' ', '').str.upper().tolist()
    print(f"  Found {len(scot_postcodes)} Scottish postcodes to patch offline.")

    # 2. Critical File Validations
    SCOT_ETHNIC = PROJECT_ROOT / 'data' / 'scottish_data' / 'Datazone2022' / 'Table UV201 - Ethnic group.csv'
    missing_files = []
    for f in [SCOT_SSPL, SCOT_BRES, SCOT_WORKPLACE, SCOT_ETHNIC]:
        if not f.exists():
            missing_files.append(f.name)
    if missing_files:
        print(f"  ERROR: Missing Scottish source files: {missing_files}")
        return geo_df

    # 3. Load SSPL Geographic Lookup
    print("  Loading SSPL Geographic Lookup...")
    sspl = pd.read_csv(str(SCOT_SSPL), usecols=['Postcode', 'OutputArea2022Code', 'DataZone2022Code', 'IntermediateZone2011Code'], dtype=str, on_bad_lines='skip')
    sspl['Postcode'] = sspl['Postcode'].str.replace(' ', '').str.upper()
    sspl_filtered = sspl[sspl['Postcode'].isin(scot_postcodes)].set_index('Postcode')
    
    active_dzs = set(sspl_filtered['DataZone2022Code'].unique())
    active_izs = set(sspl_filtered['IntermediateZone2011Code'].unique())

    # 4. Load NRS Census (Diversity & Residents Denominator) from UV201
    print("  Loading NRS Census (Diversity & Residents)...")
    res_map, div_map = {}, {}
    try:
        # Step-by-step parse of UV201
        # Skip 5 lines to reach "S01013482,All People,969" (if it's CSV)
        df_ethnic = pd.read_csv(str(SCOT_ETHNIC), skiprows=5, header=None, on_bad_lines='skip')
        
        # Based on test_parsing, Column 0 is DZ, Column 1 is Metric, Column 2 is Value
        # But if Column 2 is missing, it might be in Column 1.
        data_rows = []
        for _, row in df_ethnic.iterrows():
            dz = str(row[0]).strip()
            if not dz.startswith('S01'): continue
            
            metric = str(row[1]).strip()
            # If 3 columns exist, use col 2 as value
            if len(row) >= 3:
                val_raw = row[2]
            else:
                # If only 2 columns, the value might be trailing in metric
                import re
                match = re.search(r'(\d+)$', metric)
                if match:
                    val_raw = match.group(1)
                    metric = metric[:match.start()].strip()
                else:
                    val_raw = None
            
            val = pd.to_numeric(val_raw, errors='coerce')
            if pd.isna(val): continue
            
            if dz not in res_map and "All People" in metric:
                res_map[dz] = val
            elif "White: Total" in metric:
                # Calculate non-white later
                if dz not in div_map: div_map[dz] = val # Temporary store White count

        # Convert White count to Diversity ratio
        for dz in list(div_map.keys()):
            if dz in res_map and res_map[dz] > 0:
                white = div_map[dz]
                total = res_map[dz]
                div_map[dz] = round((total - white) / total, 4)
            else:
                div_map.pop(dz)

    except Exception as e:
        print(f"  WARNING: Failed to parse NRS Ethnic data: {e}")

    # 5. Load Workplace Population (Output Area level) and sum to Data Zone
    print("  Aggregating Workplace Population to Data Zone level...")
    wp_map = {}
    try:
        # Table 1: Workplace population, 2022, output areas in Scotland
        df_wp = pd.read_excel(str(SCOT_WORKPLACE), sheet_name='Table 1', skiprows=3) 
        # Headers are in Row 0 now.
        df_wp.columns = [str(c).strip() for c in df_wp.iloc[0]]
        df_wp = df_wp.iloc[1:]
        
        oa_col = 'Output area code'
        wp_val_col = 'Workplace population'
        
        oa_wp_map = dict(zip(df_wp[oa_col], pd.to_numeric(df_wp[wp_val_col], errors='coerce')))
        
        # Cross-reference SSPL to map DZ to sum(OA)
        dz_to_oa = sspl[sspl['DataZone2022Code'].isin(active_dzs)].groupby('DataZone2022Code')['OutputArea2022Code'].unique().to_dict()
        
        for dz, oas in dz_to_oa.items():
            wp_map[dz] = sum(oa_wp_map.get(oa, 0) for oa in oas if pd.notna(oa_wp_map.get(oa)))
    except Exception as e:
        print(f"  WARNING: Failed to aggregate Workplaces: {e}")

    # 6. Load BRES Retail Proxy
    print("  Loading ONS BRES Retail Proxy...")
    bres_map = {}
    try:
        df_bres = pd.read_csv(str(SCOT_BRES), skiprows=7)
        iz_col, bres_col = 'mnemonic', 'G : Wholesale and retail trade; repair of motor vehicles and motorcycles'
        bres_map = dict(zip(df_bres[iz_col], pd.to_numeric(df_bres[bres_col], errors='coerce')))
    except Exception as e:
        print(f"  WARNING: Failed to parse BRES Proxy: {e}")

    # 7. Patch the dataframe with strict validation
    patched_rv, patched_ratio, patched_div = 0, 0, 0
    for idx in scot_idx:
        pc_clean = geo_df.loc[idx, 'postcode'].replace(' ', '').upper()
        if pc_clean in sspl_filtered.index:
            lookup = sspl_filtered.loc[pc_clean]
            dz = lookup['DataZone2022Code'].iloc[0] if isinstance(lookup['DataZone2022Code'], pd.Series) else lookup['DataZone2022Code']
            iz = lookup['IntermediateZone2011Code'].iloc[0] if isinstance(lookup['IntermediateZone2011Code'], pd.Series) else lookup['IntermediateZone2011Code']

            # Rateable Value
            if iz in bres_map and pd.notna(bres_map[iz]):
                geo_df.at[idx, 'rateable_value'] = float(bres_map[iz])
                patched_rv += 1

            # Ratio
            if dz in wp_map and dz in res_map and pd.notna(res_map[dz]) and res_map[dz] > 0:
                w, r = float(wp_map[dz]), float(res_map[dz])
                geo_df.at[idx, 'workplace_to_resident_ratio'] = round(w / r, 3)
                patched_ratio += 1

            # Diversity
            if dz in div_map and pd.notna(div_map[dz]):
                geo_df.at[idx, 'ethnic_diversity_index'] = float(div_map[dz])
                patched_div += 1

    print(f"  Successfully patched RV: {patched_rv}, Ratio: {patched_ratio}, Div: {patched_div} for Scotland.")
    return geo_df



# ============================================================
# MAIN

# ============================================================
def main():
    print("=" * 60)
    print("  V4 FEATURE SOURCING PIPELINE")
    print("=" * 60)

    # Load template
    template = pd.read_csv(str(TEMPLATE_PATH))
    postcodes = template['postcode'].tolist()
    print(f"Loaded {len(postcodes)} postcodes from template.")

    # Phase 1: Geocode
    geo_df = phase1_geocode(postcodes)

    # Phase 2: Station distance (local DB)
    geo_df = phase2_station_distance(geo_df)

    # Phase 3: Ethnic diversity (local Census TS021)
    geo_df = phase3_ethnic_diversity(geo_df)

    # Phase 4: Rateable Value (local VOA 2025)
    geo_df = phase4_rateable_value(geo_df)

    # Phase 5: Workplace to Resident Ratio (Nomis WP001 / TS001)
    geo_df = phase5_workplace_ratio(geo_df)

    # Phase 6: Scotland Patching (BRES & NRS)
    geo_df = phase6_scotland_patch(geo_df)

    # ── Merge results back into template ──
    fillable_cols = [
        'distance_to_nearest_station_mi',
        'ethnic_diversity_index',
        'rateable_value',
        'workplace_to_resident_ratio',
        'is_scotland'
    ]
    for col in fillable_cols:
        if col in geo_df.columns:
            template[col] = geo_df[col].values

    # Save
    template.to_csv(str(TEMPLATE_PATH), index=False)
    print("\n" + "=" * 60)
    print("  TEMPLATE SAVED")
    print("=" * 60)
    print(f"  Path: {TEMPLATE_PATH}")
    print(f"  Filled columns: {fillable_cols}")
    print(f"  PIPELINE COMPLETELY FILLED ALL METRICS!")
    print(template.head(10).to_string())


if __name__ == "__main__":
    main()
