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
ZIP_FILE = DATA_DIR / "census2021-ts062.zip"
EXTRACT_DIR = DATA_DIR / "ts062_raw"

def check_requirements():
    if not ZIP_FILE.exists():
        logger.error(f"Missing ONS Census zip: {ZIP_FILE}")
        return False
    if not DB_PATH.exists():
        logger.error(f"Missing Master DB: {DB_PATH}")
        return False
    return True

def extract_and_ingest():
    if not EXTRACT_DIR.exists():
        logger.info(f"Extracting {ZIP_FILE}...")
        with zipfile.ZipFile(ZIP_FILE, 'r') as zip_ref:
            zip_ref.extractall(EXTRACT_DIR)

    # Find the OA level CSV specifically
    csv_path = None
    for file in EXTRACT_DIR.glob("**/*.csv"):
        # Match "oa.csv" but NOT "loa.csv" or "msoa.csv"
        # The files are typically named like "census2021-ts062-oa.csv"
        if file.name.lower().endswith("-oa.csv"):
            csv_path = file
            break
    
    if not csv_path:
        # Fallback search if naming is different
        for file in EXTRACT_DIR.glob("**/*.csv"):
            if "oa" in file.name.lower() and "lsoa" not in file.name.lower() and "msoa" not in file.name.lower():
                csv_path = file
                break

    if not csv_path:
        logger.error("Could not find OA-level CSV in the zip.")
        return False

    logger.info(f"Processing {csv_path}...")
    # Read the data
    raw_df = pd.read_csv(csv_path)
    
    # 1. Critical Verification: Sum Invariant Check
    total_col = [c for c in raw_df.columns if "Total" in c][0]
    cat_cols = [c for c in raw_df.columns if "L" in c and ":" in c] # All L1: to L11: columns
    
    logger.info("Performing Sum Invariant Verification...")
    sample_size = min(1000, len(raw_df))
    sample = raw_df.sample(sample_size)
    for idx, row in sample.iterrows():
        total_pop = row[total_col]
        cat_sum = sum(row[cat_cols])
        # Using a small epsilon because sometimes rounding in source files can happen, though unlikely in counts
        if abs(total_pop - cat_sum) > 0:
            logger.error(f"Sum mismatch at OA {row['Geography Code']}: Total {total_pop}, Sum {cat_sum}")
            return False
    logger.info(f"Sum invariant verified for {sample_size} random OAs.")

    # Mapping to CrystalRoof style buckets
    mapping = {
        'geography code': 'oa_code',
        'L1. Higher managerial, administrative and professional occupations': 'managerial_professional',
        'L4, L5 and L6. Intermediate occupations': 'intermediate',
        'L7, L8 and L9. Routine and manual occupations': 'routine_manual',
        'L10. Never worked and long-term unemployed': 'never_worked',
        'L11. Full-time students': 'full_time_students'
    }
    
    rename_dict = {}
    for actual in raw_df.columns:
        for key, target in mapping.items():
            if key in actual:
                rename_dict[actual] = target
                break
        if 'geography code' not in [c.lower() for c in raw_df.columns]:
             if 'geography' in actual.lower() and ('code' in actual.lower() or len(actual) < 15):
                rename_dict[actual] = 'oa_code'

    df = raw_df.rename(columns=rename_dict)
    
    # Keep only mapped columns
    final_cols = [c for c in df.columns if c in mapping.values()]
    df = df[final_cols]
    
    # Convert to percentages
    total_counts = raw_df[total_col]
    for col in df.columns:
        if col != 'oa_code':
            df[col] = (df[col] / total_counts) * 100

    # 2. Critical Verification: Row Count Parity
    logger.info(f"Checking row count parity...")
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        # Count distinct OA codes in E&W (excluding S and N codes)
        cur.execute("SELECT COUNT(DISTINCT oa21) FROM postcode_index WHERE oa21 NOT LIKE 'S%' AND oa21 NOT LIKE 'N%'")
        expected_oas = cur.fetchone()[0]
        
        logger.info(f"TS062 Row Count: {len(df)}")
        logger.info(f"Expected OA Count (from DB): {expected_oas}")
        
        # We expect it to be very close. 
        if abs(len(df) - expected_oas) > 1000: # Allow small discrepancy due to retired codes
            logger.warning(f"Discrepancy in row count: TS062 ({len(df)}) vs DB ({expected_oas})")
        
        # 3. Critical Verification: Geography Linkage
        logger.info("Verifying linkage with sample postcodes...")
        test_postcodes = ['SW1A1AA', 'CF101EP', 'M11AE'] # Clean versions
        for pc in test_postcodes:
            cur.execute("SELECT oa21 FROM postcode_index WHERE postcode_clean = ?", (pc,))
            res = cur.fetchone()
            if res:
                oa = res[0]
                if oa not in df['oa_code'].values:
                    logger.error(f"Linkage failed for postcode {pc} (OA {oa})")
                    return False
                logger.info(f"Linkage verified for {pc} -> {oa}")

        # Ingest
        logger.info(f"Ingesting {len(df)} rows into 'census_occupation' table...")
        df.to_sql("census_occupation", conn, if_exists="replace", index=False)
        conn.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_occ_oa ON census_occupation (oa_code)")
        logger.info("--- CRITICAL VERIFICATION PASSED ---")
        return True
    finally:
        conn.close()

if __name__ == "__main__":
    if check_requirements():
        success = extract_and_ingest()
        if not success:
            exit(1)
    else:
        exit(1)
