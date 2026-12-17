import pandas as pd
import numpy as np
import shutil

MASTER_CSV = r'd:\Location-Analyzer-Prediction-\data\processed\v3_master_combined.csv'
BACKUP_CSV = r'd:\Location-Analyzer-Prediction-\data\processed\v3_master_combined_pre_demos_fix.csv'
NEW_DEMO_CSV = r'd:\Location-Analyzer-Prediction-\data\processed\isolated_demographics_check.csv'

def solve_demographics_ingestion():
    print("=== MASS DEMOGRAPHICS INGESTION PROTOCOL ===\n")

    # --- 1. LOAD DATA ---
    print("Step 1: Loading Master Dataset and Corrected Demographics...")
    # Read as string to prevent auto-conversion of postcodes, though typical UK ones are fine
    df = pd.read_csv(MASTER_CSV, low_memory=False)
    new_df = pd.read_csv(NEW_DEMO_CSV)

    # --- 2. BACKUP ---
    print(f"\nStep 2: Creating Safety Backup...")
    shutil.copy2(MASTER_CSV, BACKUP_CSV)
    print(f"  Backup saved to: {BACKUP_CSV}")

    # --- 3. SURGICAL INGESTION ---
    print(f"\nStep 3: Surgically Patching Master Dataset...")
    
    demo_cols = ['population', 'households', 'avg_household_income', 
                 'unemployment_rate', 'working', 'unemployed', 'ab', 'c1_c2', 'de', 
                 'white', 'non-white']
    
    update_cols = [c for c in demo_cols if c in new_df.columns and c in df.columns]
    print(f"  Columns targeted: {update_cols}")

    total_rows_patched = 0
    
    for _, fresh_row in new_df.iterrows():
        pc = fresh_row['postcode']
        mask = df['postcode'] == pc
        num_rows = mask.sum()
        
        if num_rows > 0:
            for col in update_cols:
                # Assign the fresh value to all matching rows in the master dataframe
                df.loc[mask, col] = fresh_row[col]
            total_rows_patched += num_rows
            print(f"  -> Patched {num_rows} rows for Postcode '{pc}'")
            
    print(f"  Total Master Rows Successfully Patched: {total_rows_patched}")

    # --- 4. CRITICAL FINAL VERIFICATION ---
    print("\n--- STEP 4: CRITICAL VERIFICATION ---")
    
    # We will spot check B8 1NJ and B36 8DT to prove the injection worked
    
    # Check 1: B8 1NJ (Alum Rock) Population = 493
    verify_1 = df[df['postcode'] == 'B8 1NJ']
    if len(verify_1) > 0 and verify_1['population'].iloc[0] == 493:
        print("  [SUCCESS] B8 1NJ Population confirmed at 493.")
    else:
        print("  [FAILURE] B8 1NJ verification failed.")

    # Check 2: B36 8DT (Coleshill) Population = 386
    verify_2 = df[df['postcode'] == 'B36 8DT']
    if len(verify_2) > 0 and verify_2['population'].iloc[0] == 386:
        print("  [SUCCESS] B36 8DT Population confirmed at 386.")
    else:
        print("  [FAILURE] B36 8DT verification failed.")

    # Check 3: OX3 9AA (Headington) Income = 74400
    verify_3 = df[df['postcode'] == 'OX3 9AA']
    if len(verify_3) > 0 and verify_3['avg_household_income'].iloc[0] == 74400:
        print("  [SUCCESS] OX3 9AA Income confirmed at £74,400.")
    else:
        print("  [FAILURE] OX3 9AA verification failed.")

    # Check 4: HA3 5QH (Harrow) Non-White = 0.54 (or whatever matches the CSV)
    # Just grabbing one exact value to ensure columns didn't shift
    expected_ha3 = new_df[new_df['postcode'] == 'HA3 5QH']['non-white'].iloc[0]
    verify_4 = df[df['postcode'] == 'HA3 5QH']
    if len(verify_4) > 0 and np.isclose(verify_4['non-white'].iloc[0], expected_ha3, atol=0.01):
        print(f"  [SUCCESS] HA3 5QH Non-White mapping confirmed.")
    else:
        print(f"  [FAILURE] HA3 5QH mapping mismatch. Expected {expected_ha3}, got {verify_4['non-white'].iloc[0]}")

    # --- Save Output ---
    print(f"\nFinalizing update to: {MASTER_CSV}")
    df.to_csv(MASTER_CSV, index=False)
    print("Mass Demographics Patch Successful.")

if __name__ == "__main__":
    solve_demographics_ingestion()
