import pandas as pd
import shutil
import os

MASTER_CSV = r'd:\Location-Analyzer-Prediction-\data\processed\v3_master_combined.csv'
BACKUP_CSV = r'd:\Location-Analyzer-Prediction-\data\processed\v3_master_combined_pre_bearwood_fix.csv'

def repair_bearwood():
    print("=== REPAIRING BEARWOOD POSTCODE SPLIT ===\n")
    
    # 1. Verification (Implicitly already done, but let's re-check row counts)
    df = pd.read_csv(MASTER_CSV, low_memory=False)
    initial_count = len(df)
    
    branch_name = "rio's piri piri bearwood"
    pc_correct = "B66 4BL"
    pc_wrong = "B66 4BW"
    
    rows_correct = len(df[(df['Branch Name'] == branch_name) & (df['postcode'] == pc_correct)])
    rows_wrong = len(df[(df['Branch Name'] == branch_name) & (df['postcode'] == pc_wrong)])
    
    print(f"Initial state:")
    print(f"  Rows at {pc_correct}: {rows_correct}")
    print(f"  Rows at {pc_wrong}: {rows_wrong}")
    
    if rows_wrong == 0:
        print("\n[!] No rows found for the incorrect postcode. Patch might already be applied. Exiting safely.")
        return

    # 2. Backup
    print(f"\nCreating safety backup at: {BACKUP_CSV}...")
    shutil.copy2(MASTER_CSV, BACKUP_CSV)
    
    # 3. Standardize (Drop the wrong rows)
    print(f"Dropping {rows_wrong} rows with postcode {pc_wrong}...")
    df_fixed = df[~((df['Branch Name'] == branch_name) & (df['postcode'] == pc_wrong))].copy()
    
    # 4. Final Verification
    print("\n--- FINAL VERIFICATION ---")
    final_count = len(df_fixed)
    final_rows_correct = len(df_fixed[(df_fixed['Branch Name'] == branch_name) & (df_fixed['postcode'] == pc_correct)])
    final_rows_wrong = len(df_fixed[(df_fixed['Branch Name'] == branch_name) & (df_fixed['postcode'] == pc_wrong)])
    
    print(f"  Rows dropped: {initial_count - final_count}")
    print(f"  Rows remaining at {pc_correct}: {final_rows_correct}")
    print(f"  Rows remaining at {pc_wrong}: {final_rows_wrong}")
    
    if final_rows_wrong == 0 and final_rows_correct == rows_correct:
         print("  [SUCCESS] Split resolved perfectly.")
         
         # 5. Save
         print(f"\nSaving corrected dataset to {MASTER_CSV}...")
         df_fixed.to_csv(MASTER_CSV, index=False)
         print("Save complete.")
    else:
         print("  [ERROR] Verification failed. Patch aborted, file not saved.")

if __name__ == "__main__":
    repair_bearwood()
