import pandas as pd
import numpy as np
import shutil

RESCRAPE_CSV = r'd:\Location-Analyzer-Prediction-\data\processed\bloated_demographics_rescrape.csv'
MASTER_CSV = r'd:\Location-Analyzer-Prediction-\data\processed\v3_master_combined.csv'
BACKUP_CSV = r'd:\Location-Analyzer-Prediction-\data\processed\v3_master_combined_pre_oa_fix.csv'

def patch_aberdeen_and_merge():
    print("=== HYPER-LOCAL STANDARDIZATION MERGE ===\n")
    
    # --- 1. Patch Aberdeen (AB24 4RZ) in the rescrape dataset ---
    print("Step 1: Injecting manual ground truth for Aberdeen (AB24 4RZ)...")
    rescrape_df = pd.read_csv(RESCRAPE_CSV)
    
    # We use midpoints from the user's web search
    aberdeen_data = {
        'population': 42.0,
        'households': 20.0,
        'white': 0.845,
        'non-white': 0.155,
        'working': 0.64,
        'unemployed': 0.035,
        'unemployment_rate': 0.027,
        'ab': 0.205,
        'c1_c2': 0.535,
        'de': 0.26,
        'avg_household_income': 36000.0
    }
    
    mask_aberdeen = rescrape_df['postcode'] == 'AB24 4RZ'
    if mask_aberdeen.any():
        for k, v in aberdeen_data.items():
            if k in rescrape_df.columns:
                rescrape_df.loc[mask_aberdeen, k] = v
        
        # Save Aberdeen patch back to the rescrape CSV
        rescrape_df.to_csv(RESCRAPE_CSV, index=False)
        print("  [SUCCESS] Aberdeen successfully patched in holding dataset.")
    else:
        print("  [WARNING] Aberdeen (AB24 4RZ) not found in holding dataset.")
    
    # --- 2. Master Dataset Backup ---
    print("\nStep 2: Creating Safety Backup of Master Dataset...")
    shutil.copy2(MASTER_CSV, BACKUP_CSV)
    print(f"  Backup saved to: {BACKUP_CSV}")
    
    # --- 3. Surgically Patching Master Dataset ---
    print("\nStep 3: Surgically Patching Master Dataset with Standardized OA numbers...")
    master_df = pd.read_csv(MASTER_CSV, low_memory=False)
    
    update_cols = [c for c in rescrape_df.columns if c in master_df.columns and c != 'postcode']
    print(f"  Columns targeted: {update_cols}")
    
    total_patched_rows = 0
    scraped_postcodes = rescrape_df['postcode'].unique()
    
    for pc in scraped_postcodes:
        fresh_row_df = rescrape_df[rescrape_df['postcode'] == pc]
        if fresh_row_df.empty:
            continue
            
        fresh_row = fresh_row_df.iloc[0]
        
        master_mask = master_df['postcode'] == pc
        num_rows = master_mask.sum()
        
        if num_rows > 0:
            for col in update_cols:
                # Assign the fresh Output Area value to all matching rows in the master dataframe
                master_df.loc[master_mask, col] = fresh_row[col]
            total_patched_rows += num_rows
            
    print(f"  Total Master Rows Successfully Standardized: {total_patched_rows}")

    # --- 4. Critical Final Verification ---
    print("\n--- STEP 4: CRITICAL VERIFICATION ---")
    
    # Spot check Croydon (CR0 1YB)
    verify_1 = master_df[master_df['postcode'] == 'CR0 1YB']
    expected_cr0 = rescrape_df[rescrape_df['postcode'] == 'CR0 1YB']['population'].iloc[0]
    if len(verify_1) > 0 and verify_1['population'].iloc[0] == expected_cr0:
        print(f"  [SUCCESS] CR0 1YB (Croydon) Population standardized to {expected_cr0}.")
    else:
        print(f"  [FAILURE] CR0 1YB standardization failed.")

    # Spot check Coventry (CV6 5JW)
    verify_2 = master_df[master_df['postcode'] == 'CV6 5JW']
    expected_cv6 = rescrape_df[rescrape_df['postcode'] == 'CV6 5JW']['population'].iloc[0]
    if len(verify_2) > 0 and verify_2['population'].iloc[0] == expected_cv6:
        print(f"  [SUCCESS] CV6 5JW (Coventry) Population standardized to {expected_cv6}.")
    else:
        print(f"  [FAILURE] CV6 5JW standardization failed.")

    # Spot check Aberdeen (AB24 4RZ)
    verify_3 = master_df[master_df['postcode'] == 'AB24 4RZ']
    if len(verify_3) > 0 and verify_3['population'].iloc[0] == 42.0:
        print(f"  [SUCCESS] AB24 4RZ (Aberdeen) Manual Ground Truth patched to 42.0.")
    else:
        print(f"  [FAILURE] AB24 4RZ patch failed.")
        
    print(f"\nFinalizing update to: {MASTER_CSV}")
    master_df.to_csv(MASTER_CSV, index=False)
    print("Master Demographic Standardization Complete.")

if __name__ == "__main__":
    patch_aberdeen_and_merge()
