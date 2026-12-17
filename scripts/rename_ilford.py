import pandas as pd
import shutil

MASTER_CSV = r'd:\Location-Analyzer-Prediction-\data\processed\v3_master_combined.csv'
BACKUP_CSV = r'd:\Location-Analyzer-Prediction-\data\processed\v3_master_combined_pre_ilford_rename.csv'

def rename_ilford():
    print("=== RENAMING 'rios piri piri ilford' ===\n")
    
    # 1. Load Data
    print("Step 1: Loading Master Dataset...")
    df = pd.read_csv(MASTER_CSV, low_memory=False)
    
    # 2. Audit Existing State
    old_name = "rios piri piri ilford"
    new_name = "rio's piri piri ilford"
    
    mask_old = df['Branch Name'] == old_name
    mask_new = df['Branch Name'] == new_name
    
    rows_old = mask_old.sum()
    rows_new = mask_new.sum()
    
    print(f"Current rows with '{old_name}': {rows_old}")
    print(f"Current rows with '{new_name}': {rows_new}")
    
    if rows_old == 0:
        print(f"\nNo rows found with the name '{old_name}'. Exiting.")
        return
        
    # 3. Backup
    print("\nStep 2: Creating Safety Backup...")
    shutil.copy2(MASTER_CSV, BACKUP_CSV)
    print(f"  Backup saved to: {BACKUP_CSV}")
    
    # 4. Patch
    print("\nStep 3: Renaming branch...")
    df.loc[mask_old, 'Branch Name'] = new_name
    
    # 5. Verify Patch
    print("\nStep 4: Verifying Change...")
    verify_old = (df['Branch Name'] == old_name).sum()
    verify_new = (df['Branch Name'] == new_name).sum()
    
    print(f"Post-update rows with '{old_name}': {verify_old}")
    print(f"Post-update rows with '{new_name}': {verify_new}")
    
    if verify_old == 0 and verify_new == (rows_old + rows_new):
        print("\n[SUCCESS] Rename verified perfectly.")
        
        # Save Output
        print(f"Finalizing update to: {MASTER_CSV}")
        df.to_csv(MASTER_CSV, index=False)
        print("Rename Complete.")
    else:
        print("\n[FAILURE] Row counts do not match expected sum. Aborting save.")

if __name__ == "__main__":
    rename_ilford()
