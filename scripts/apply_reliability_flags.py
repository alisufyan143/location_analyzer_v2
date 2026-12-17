import pandas as pd
import shutil
import os

MASTER_CSV = r'd:\Location-Analyzer-Prediction-\data\processed\v3_master_combined.csv'
BACKUP_CSV = r'd:\Location-Analyzer-Prediction-\data\processed\v3_master_combined_pre_reliability_fix.csv'

def apply_reliability_fixes():
    print("=== DATA RELIABILITY & DEMOGRAPHIC PATCH ===\n")
    
    if not os.path.exists(MASTER_CSV):
        print(f"Error: {MASTER_CSV} not found.")
        return

    # 1. Backup
    print("Step 1: Backup...")
    shutil.copy2(MASTER_CSV, BACKUP_CSV)
    print(f"  Backup created: {BACKUP_CSV}")

    # 2. Load
    print("Step 2: Loading Master Dataset...")
    df = pd.read_csv(MASTER_CSV, low_memory=False)
    initial_rows = len(df)

    # 3. Patch Small Heath (B10 0UT)
    print("Step 3: Patching Small Heath (B10 0UT) demographics...")
    sh_mask = df['postcode'] == 'B10 0UT'
    # Patch Transport Accessibility Score to 0 if NaN
    df.loc[sh_mask, 'Transport_Accessibility_Score'] = df.loc[sh_mask, 'Transport_Accessibility_Score'].fillna(0)
    print(f"  Updated Transport Score for {sh_mask.sum()} rows in Small Heath.")

    # 4. Enforce Reliability Flags
    print("Step 4: Enforcing is_data_reliable flags...")
    
    # Reset all to 1 (Reliable) first
    df['is_data_reliable'] = 1
    
    # Identify Unreliable (0)
    unreliable_pcs = ["WD17 1DY", "AB24 4RZ"]
    unreliable_mask = df['postcode'].isin(unreliable_pcs)
    
    df.loc[unreliable_mask, 'is_data_reliable'] = 0
    
    print(f"  Tagged {unreliable_mask.sum()} rows as UNRELIABLE (WD17 1DY, AB24 4RZ).")
    print(f"  Tagged {len(df) - unreliable_mask.sum()} rows as RELIABLE.")

    # 5. Save
    print("Step 5: Saving Master Dataset...")
    df.to_csv(MASTER_CSV, index=False)
    print(f"  Successfully saved {len(df)} rows.")

    # 6. Final Audit Check
    print("\n--- FINAL AUDIT CHECK ---")
    nan_transport = df['Transport_Accessibility_Score'].isna().sum()
    reliability_breakdown = df.groupby(['Branch Name', 'postcode', 'is_data_reliable']).size()
    
    print(f"NaNs in Transport Score: {nan_transport}")
    print("\nReliability Breakdown (Branch Level):")
    # Only show the unreliable ones to be concise
    print(df[df['is_data_reliable'] == 0].groupby(['Branch Name', 'postcode']).size())
    
    if nan_transport == 0:
        print("\n[SUCCESS] Demographic gaps resolved.")
    else:
        print("\n[WARNING] Some demographic gaps remain.")

if __name__ == "__main__":
    apply_reliability_fixes()
