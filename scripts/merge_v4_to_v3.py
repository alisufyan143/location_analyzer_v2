
import pandas as pd
from pathlib import Path

V4_PATH = Path('d:/Location-Analyzer-Prediction-/data/processed/PHASE 3/v4_features_template.csv')
V3_PATH = Path('d:/Location-Analyzer-Prediction-/data/processed/PHASE 3/v3_master_combined.csv')
SCALING_FACTOR = 2.73

def merge_v4_to_v3():
    print("Starting V4 -> V3 Merge...")
    print("=" * 60)
    
    # 1. Load Data
    v4 = pd.read_csv(V4_PATH)
    v3 = pd.read_csv(V3_PATH)
    
    initial_rows = len(v3)
    print(f"  Loaded V3 Master: {initial_rows} rows.")
    print(f"  Loaded V4 Template: {len(v4)} postcodes.")
    
    # 2. Rescale Scotland in Template
    scot_prefixes = ('AB', 'G', 'IV', 'KA', 'EH', 'KY', 'DD', 'FK', 'KW', 'ZE', 'HS', 'PA', 'PH', 'ML')
    v4['rateable_value'] = v4['rateable_value'].astype(float)
    is_scot = v4['postcode'].str.strip().str.upper().str.startswith(scot_prefixes)
    v4.loc[is_scot, 'rateable_value'] *= SCALING_FACTOR
    print(f"  Applied {SCALING_FACTOR}x scaling to {is_scot.sum()} Scottish postcodes in template.")
    
    # 3. Normalize Keys for 100% Match
    v4['pc_norm'] = v4['postcode'].str.replace(' ', '').str.upper()
    v3['pc_norm'] = v3['postcode'].str.replace(' ', '').str.upper()
    
    # 4. Perform Left Join
    # We drop the original 'postcode' from v4 to avoid duplicates (v3 already has it)
    v4_subset = v4.drop(columns=['postcode'])
    
    updated_v3 = pd.merge(v3, v4_subset, on='pc_norm', how='left')
    
    # 5. Clean up
    updated_v3 = updated_v3.drop(columns=['pc_norm'])
    
    # 6. Validation
    final_rows = len(updated_v3)
    if final_rows != initial_rows:
        print(f"  ERROR: Row count mismatch! Initial: {initial_rows}, Final: {final_rows}")
        return
    
    print(f"  Merge Successful. Updated {initial_rows} rows.")
    
    # Check for new columns
    new_cols = [c for c in v4_subset.columns if c != 'pc_norm']
    print(f"  New columns added: {new_cols}")
    
    # 7. Save
    updated_v3.to_csv(V3_PATH, index=False)
    print(f"  Saved updated master to: {V3_PATH}")

if __name__ == "__main__":
    merge_v4_to_v3()
