
import pandas as pd
import sqlite3
from pathlib import Path

DB_PATH = Path('d:/Location-Analyzer-Prediction-/data/uk_data/uk_master.db')
RV_PATH = Path('d:/Location-Analyzer-Prediction-/data/uk_data/ndr_stock_oa_2025/SOP_OA_rv_retail.csv')

def fix_rv_lsoa():
    print("Starting Phase 1: Rateable Value Fix (LSOA propagation)...")
    print("=" * 70)
    
    # 1. Load RV Data
    print(f"  Loading {RV_PATH}...")
    df = pd.read_csv(RV_PATH)
    lsoa_df = df[df['geography'] == 'LSOA'].copy()
    lsoa_df['rv_2025'] = pd.to_numeric(lsoa_df['2025'], errors='coerce')
    
    # Create mapping dict {LSOA_CODE: RV}
    rv_map = lsoa_df.set_index('area_code')['rv_2025'].to_dict()
    print(f"  Mapped {len(rv_map)} LSOAs to 2025 Rateable Values.")
    
    # 2. Connect to DB
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # 3. Fetch OA to LSOA mapping from postcode_index
    # We only care about English/Welsh codes (starting with E or W)
    print("  Fetching OA-to-LSOA mapping from database...")
    cursor.execute("SELECT DISTINCT oa21, lsoa21 FROM postcode_index WHERE oa21 IS NOT NULL AND (oa21 LIKE 'E%' OR oa21 LIKE 'W%')")
    mapping = cursor.fetchall()
    
    # 4. Prepare Batch Update
    updates = []
    missing_lsoa = set()
    
    for oa, lsoa in mapping:
        rv = rv_map.get(lsoa)
        if rv is not None:
            updates.append((rv, oa))
        else:
            missing_lsoa.add(lsoa)
            
    print(f"  Prepared {len(updates)} OA-level updates.")
    if missing_lsoa:
        print(f"  Warning: {len(missing_lsoa)} LSOAs mentioned in postcode_index were not found in RV file.")
    
    # 5. Execute Update
    print("  Executing bulk update on area_metrics...")
    cursor.executemany("UPDATE area_metrics SET rateable_value = ? WHERE area_code = ?", updates)
    
    conn.commit()
    print("  ✅ Update Complete.")
    
    # 6. Verify Coverage for E/W
    cursor.execute("SELECT COUNT(*) FROM area_metrics WHERE (area_code LIKE 'E%' OR area_code LIKE 'W%') AND rateable_value IS NOT NULL")
    count = cursor.fetchone()[0]
    print(f"  Verification: {count} English/Welsh areas now have non-null Rateable Values.")
    
    conn.close()

if __name__ == "__main__":
    fix_rv_lsoa()
