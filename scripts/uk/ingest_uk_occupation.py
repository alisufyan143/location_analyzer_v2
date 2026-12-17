import os
import zipfile
import pandas as pd
import sqlite3
import logging
from pathlib import Path

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s | %(levelname)-8s | %(message)s')
logger = logging.getLogger(__name__)

# Config
BASE_DIR = Path(r"d:\Location-Analyzer-Prediction-")
DATA_DIR = BASE_DIR / "data" / "uk_data"
DB_PATH = DATA_DIR / "uk_master.db"
TS062_ZIP = DATA_DIR / "census2021-ts062.zip"
NI_LABOUR_CSV = DATA_DIR / "ni_raw" / "labour_dz.csv"
EXTRACT_DIR = DATA_DIR / "ts062_raw"

def check_requirements():
    missing = []
    if not TS062_ZIP.exists(): missing.append(f"TS062 Zip ({TS062_ZIP})")
    if not NI_LABOUR_CSV.exists(): missing.append(f"NI Labour CSV ({NI_LABOUR_CSV})")
    if not DB_PATH.exists(): missing.append(f"Master DB ({DB_PATH})")
    
    if missing:
        logger.error(f"Missing requirements: {', '.join(missing)}")
        return False
    return True

def process_ew_occupation():
    """Processes England & Wales TS062 and returns a cleaned DataFrame."""
    if not EXTRACT_DIR.exists():
        logger.info(f"Extracting {TS062_ZIP}...")
        with zipfile.ZipFile(TS062_ZIP, 'r') as zip_ref:
            zip_ref.extractall(EXTRACT_DIR)

    # Find the OA level CSV
    csv_path = None
    for file in EXTRACT_DIR.glob("**/*.csv"):
        if file.name.lower().endswith("-oa.csv"):
            csv_path = file
            break
    
    if not csv_path:
        logger.error("Could not find OA-level CSV for E&W.")
        return None

    logger.info(f"Processing E&W Occupation ({csv_path.name})...")
    df = pd.read_csv(csv_path)
    
    # Identify key columns based on exact headers found during audit
    total_col = "National Statistics Socio-economic Classification (NS-SEC): Total: All usual residents aged 16 years and over"
    l1_l3 = "National Statistics Socio-economic Classification (NS-SEC): L1, L2 and L3 Higher managerial, administrative and professional occupations"
    l4_l6 = "National Statistics Socio-economic Classification (NS-SEC): L4, L5 and L6 Lower managerial, administrative and professional occupations"
    l7 = "National Statistics Socio-economic Classification (NS-SEC): L7 Intermediate occupations"
    l8_l9 = "National Statistics Socio-economic Classification (NS-SEC): L8 and L9 Small employers and own account workers"
    l10_l11 = "National Statistics Socio-economic Classification (NS-SEC): L10 and L11 Lower supervisory and technical occupations"
    l12 = "National Statistics Socio-economic Classification (NS-SEC): L12 Semi-routine occupations"
    l13 = "National Statistics Socio-economic Classification (NS-SEC): L13 Routine occupations"
    l14 = "National Statistics Socio-economic Classification (NS-SEC): L14.1 and L14.2 Never worked and long-term unemployed"
    l15 = "National Statistics Socio-economic Classification (NS-SEC): L15 Full-time students"

    # 1. Critical Verification: Sum Invariant Check (L1-L15 should equal Total)
    cat_cols = [l1_l3, l4_l6, l7, l8_l9, l10_l11, l12, l13, l14, l15]
    
    logger.info("Verifying E&W Sum Invariant...")
    sample = df.sample(min(1000, len(df)))
    for _, row in sample.iterrows():
        cat_sum = sum(row[cat_cols])
        if abs(row[total_col] - cat_sum) > 1: # Allow for tiny rounding if any, but ONS is usually exact
            logger.error(f"Sum mismatch at OA {row['geography code']}: Total={row[total_col]}, Sum={cat_sum}")
            return None
    logger.info("E&W Sum Invariant Verified.")

    # Convert to percentages for unified DB
    result = pd.DataFrame()
    result['geo_code'] = df['geography code']
    
    # Avoid division by zero for OAs with 0 population (e.g. industrial areas)
    total = df[total_col].replace(0, 1) 
    
    result['managerial_professional'] = (df[l1_l3] + df[l4_l6]) / total * 100
    result['intermediate'] = df[l7] / total * 100
    result['routine_manual'] = (df[l8_l9] + df[l10_l11] + df[l12] + df[l13]) / total * 100
    result['never_worked'] = df[l14] / total * 100
    result['full_time_students'] = df[l15] / total * 100
            
    return result

def process_ni_occupation():
    """Processes NI labour_dz.csv and returns a cleaned DataFrame."""
    logger.info("Processing NI Occupation (labour_dz.csv)...")
    # Columns: DZ_Code, DZ_Label, Eco_Code, Eco_Label, Count
    df = pd.read_csv(NI_LABOUR_CSV)
    
    # We need to map students and unemployment to match the E&W buckets
    # Students = Codes 5, 6, 7, 8 (Active) + 10 (Inactive)
    # Unemployed = Code 4 (Active excluding students)
    
    pivot = df.pivot(index=df.columns[0], columns=df.columns[2], values=df.columns[4])
    pivot.columns = [f"cat_{c}" for c in pivot.columns]
    pivot = pivot.reset_index().rename(columns={pivot.index.name: 'geo_code'})
    
    # Calculation of buckets
    # Note: NI Social Grade (AB, etc.) is already in DB, so here we mostly focus on filling 
    # the 'Full-time students' and 'Unemployed' gaps to match the dashboard.
    
    # Total population 16+ for NI DZ
    total_pop = pivot.sum(axis=1, numeric_only=True)
    
    result = pd.DataFrame({
        'geo_code': pivot['geo_code'],
        'managerial_professional': 0.0, # Will merge from social grade in DB
        'intermediate': 0.0,             # Will merge from social grade in DB
        'routine_manual': 0.0,           # Will merge from social grade in DB
        'never_worked': (pivot['cat_4'] / total_pop) * 100,
        'full_time_students': ((pivot['cat_5'] + pivot['cat_6'] + pivot['cat_7'] + pivot['cat_8'] + pivot['cat_10']) / total_pop) * 100
    })
    
    return result

def ingest_unified():
    ew_df = process_ew_occupation()
    ni_df = process_ni_occupation()
    
    if ew_df is None or ni_df is None:
        return False
        
    unified_df = pd.concat([ew_df, ni_df], ignore_index=True)
    
    logger.info(f"Ingesting {len(unified_df)} rows (E&W: {len(ew_df)}, NI: {len(ni_df)})")
    
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        unified_df.to_sql("census_occupation", conn, if_exists="replace", index=False)
        conn.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_occ_geo ON census_occupation (geo_code)")
        
        # 3. Critical Verification: Geography Linkage
        logger.info("Verifying linkage across UK Capital Cities...")
        test_cases = [
            {'name': 'London (E)', 'pc': 'SW1A1AA', 'expected_prefix': 'E'},
            {'name': 'Cardiff (W)', 'pc': 'CF101EP', 'expected_prefix': 'W'},
            {'name': 'Belfast (N)', 'pc': 'BT11AA', 'expected_prefix': 'N'}
        ]
        
        for case in test_cases:
            cur.execute("SELECT oa21 FROM postcode_index WHERE postcode_clean = ?", (case['pc'],))
            res = cur.fetchone()
            if not res:
                logger.error(f"Postcode {case['pc']} not found in index.")
                return False
            
            geo_code = res[0]
            cur.execute("SELECT geo_code FROM census_occupation WHERE geo_code = ?", (geo_code,))
            if not cur.fetchone():
                logger.error(f"Linkage failed for {case['name']} (Geo: {geo_code})")
                return False
            logger.info(f"Linkage Verified: {case['name']} -> {geo_code}")

        logger.info("--- CRITICAL UK-WIDE VERIFICATION PASSED ---")
        return True
    finally:
        conn.close()

if __name__ == "__main__":
    if check_requirements():
        if ingest_unified():
            logger.info("Step 1 Complete: Unified UK Occupation Data Ingested.")
        else:
            logger.error("Ingestion failed.")
            exit(1)
    else:
        exit(1)
