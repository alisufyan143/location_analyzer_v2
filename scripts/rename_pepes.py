import pandas as pd
import shutil

MASTER_CSV = r'd:\Location-Analyzer-Prediction-\data\processed\v3_master_combined.csv'
BACKUP_CSV = r'd:\Location-Analyzer-Prediction-\data\processed\v3_master_combined_pre_pepes_rename.csv'

def rename_pepes_branches():
    print("=== STANDARDIZING PEPE'S BRANCH NAMES ===\n")
    
    renames = {
        "pepe\\'s piri piri greenford": "pepes piri piri greenford", # Escaped apostrophe
        "pepe`s piri piri leicester": "pepes piri piri leicester",  # Backtick apostrophe
        "pepespiri piri wembley": "pepes piri piri wembley"         # Missing space
    }
    
    # 1. Load Data
    print("Step 1: Loading Master Dataset...")
    df = pd.read_csv(MASTER_CSV, low_memory=False)
    
    total_affected_rows = 0
    all_successful = True
    
    # 2. Audit & Patch
    print("\nStep 2: Auditing and Renaming...")
    for old_name, new_name in renames.items():
        # Using exact matching. 
        # Note: pandas read_csv un-escapes "pepe\'s" to "pepe's" automatically.
        # So we should also check for "pepe's piri piri greenford"
        if old_name == "pepe\\'s piri piri greenford":
            # Let's target both the literal escaped version and the unescaped version just in case
            mask_old_escaped = df['Branch Name'] == old_name
            mask_old_unescaped = df['Branch Name'] == "pepe's piri piri greenford"
            mask_old = mask_old_escaped | mask_old_unescaped
            rows_old = mask_old.sum()
            print(f"[{old_name} or unescaped] Found {rows_old} rows.")
        else:
            mask_old = df['Branch Name'] == old_name
            rows_old = mask_old.sum()
            print(f"[{old_name}] Found {rows_old} rows.")
        
        if rows_old > 0:
            df.loc[mask_old, 'Branch Name'] = new_name
            total_affected_rows += rows_old
            
            # Verify new_name increased by rows_old
            mask_new = df['Branch Name'] == new_name
            rows_new = mask_new.sum()
            
            if rows_new > 0:
                print(f"  -> Successfully renamed to '{new_name}' (Total now: {rows_new})")
            else:
                print(f"  -> [ERROR] Failed to find rows with '{new_name}' after rename.")
                all_successful = False
        else:
             print(f"  -> No action needed or already renamed.")

    if total_affected_rows > 0:
        if all_successful:
            # 3. Backup & Save
            print(f"\nStep 3: Creating backup...")
            shutil.copy2(MASTER_CSV, BACKUP_CSV)
            print(f"  Backup saved to: {BACKUP_CSV}")
            
            print(f"Finalizing update to: {MASTER_CSV}")
            df.to_csv(MASTER_CSV, index=False)
            print("Renaming Complete.")
        else:
             print("\n[FAILURE] Verification step failed. Aborting save.")
    else:
        print("\nNo rows required updating.")
        
if __name__ == "__main__":
    rename_pepes_branches()
