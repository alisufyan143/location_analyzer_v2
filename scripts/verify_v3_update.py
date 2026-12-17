
import pandas as pd
from pathlib import Path

V3_PATH = Path('d:/Location-Analyzer-Prediction-/data/processed/PHASE 3/v3_master_combined.csv')
V4_TEMPLATE = Path('d:/Location-Analyzer-Prediction-/data/processed/PHASE 3/v4_features_template.csv')

def verify():
    print("Verifying V3 Master Update...")
    print("=" * 60)
    
    df = pd.read_csv(V3_PATH)
    v4 = pd.read_csv(V4_TEMPLATE)
    
    # 1. Column Check
    expected_cols = ['rateable_value', 'distance_to_nearest_station_mi', 'distance_to_mcdonalds_kfc_mi', 
                     'distance_to_mosque_mi', 'distance_to_university_mi', 'workplace_to_resident_ratio', 'ethnic_diversity_index']
    for col in expected_cols:
        if col not in df.columns:
            print(f"  ERROR: Missing column {col}")
            return
    print("  ✅ All V4 columns present.")

    # 2. Scottish Scaling Check (AB24 4RZ)
    scot_pc = "AB24 4RZ"
    original_rv = v4[v4['postcode'] == scot_pc]['rateable_value'].iloc[0]
    scaled_rv = df[df['postcode'] == scot_pc]['rateable_value'].iloc[0]
    
    print(f"  Scottish Check ({scot_pc}):")
    print(f"    Original RV: {original_rv}")
    print(f"    Expected Scaled RV (2.73x): {original_rv * 2.73:.2f}")
    print(f"    Actual RV in Master: {scaled_rv:.2f}")
    
    if abs(scaled_rv - (original_rv * 2.73)) < 0.01:
        print("  ✅ Scottish scaling verified.")
    else:
        print("  ❌ Scottish scaling mismatch!")

    # 3. English Value Check (Pick a truly English one)
    scot_prefixes = ('AB', 'G', 'IV', 'KA', 'EH', 'KY', 'DD', 'FK', 'KW', 'ZE', 'HS', 'PA', 'PH', 'ML')
    v4['is_scot'] = v4['postcode'].str.strip().str.upper().str.startswith(scot_prefixes)
    eng_pc = v4[~v4['is_scot']]['postcode'].iloc[0] 
    
    original_rv_eng = v4[v4['postcode'] == eng_pc]['rateable_value'].iloc[0]
    actual_rv_eng = df[df['postcode'] == eng_pc]['rateable_value'].iloc[0]
    
    print(f"  English Check ({eng_pc}):")
    print(f"    Template RV: {original_rv_eng}")
    print(f"    Master RV: {actual_rv_eng}")
    if abs(actual_rv_eng - original_rv_eng) < 0.01:
        print("  ✅ English value verified.")
    else:
        print("  ❌ English value mismatch!")

    # 4. Null Check
    nulls = df[expected_cols].isnull().sum().sum()
    print(f"  Total NaN values in new columns: {nulls}")
    if nulls == 0:
        print("  ✅ 100% data coverage.")
    else:
        print(f"  ⚠️ Warning: {nulls} missing values across {len(df)} rows.")

if __name__ == "__main__":
    verify()
