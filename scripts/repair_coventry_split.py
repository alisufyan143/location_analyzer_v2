import pandas as pd
import os
import shutil
import numpy as np

MASTER_CSV = r'd:\Location-Analyzer-Prediction-\data\processed\v3_master_combined.csv'
BACKUP_CSV = r'd:\Location-Analyzer-Prediction-\data\processed\v3_master_combined_pre_coventry_butts_fix.csv'

TARGET_NAME_OLD = "rio's piri piri coventry"
TARGET_PC_BUTTS = "CV1 3GJ"
TARGET_NAME_NEW = "Rio's Piri Piri Coventry (The Butts)"

def repair_coventry_split():
    print("=== COVENTRY REPAIR: VERIFY -> BACKUP -> IMPLEMENT -> VERIFY ===\n")
    
    # 1. PRE-VERIFY
    print("Step 1: Pre-Verification...")
    if not os.path.exists(MASTER_CSV):
        print(f"Error: {MASTER_CSV} not found.")
        return
        
    df = pd.read_csv(MASTER_CSV, low_memory=False)
    
    butts_mask = (df['postcode'] == TARGET_PC_BUTTS) & (df['Branch Name'] == TARGET_NAME_OLD)
    other_mask = (df['postcode'] == 'CV6 5AU') & (df['Branch Name'] == TARGET_NAME_OLD)
    
    butts_count = butts_mask.sum()
    other_count = other_mask.sum()
    
    print(f"  Rows found for {TARGET_PC_BUTTS}: {butts_count}")
    print(f"  Rows found for CV6 5AU: {other_count}")
    
    if butts_count == 0:
        print("  [CRITICAL] No rows found for the target postcode/name combination. Aborting.")
        return

    # Check for identical sales (spot check)
    butts_sales = df[butts_mask]['Total Sale'].sum()
    other_sales = df[other_mask]['Total Sale'].sum()
    print(f"  Total Sales CV1 3GJ: {butts_sales:,.2f}")
    print(f"  Total Sales CV6 5AU: {other_sales:,.2f}")
    
    # 2. BACKUP
    print("\nStep 2: Creating Safety Backup...")
    shutil.copy2(MASTER_CSV, BACKUP_CSV)
    print(f"  Backup saved to: {BACKUP_CSV}")
    
    # 3. IMPLEMENT
    print("\nStep 3: Implementing Changes...")
    
    # Nullify sales
    df.loc[butts_mask, 'Total Sale'] = np.nan
    if 'Total_Sale_Normalized' in df.columns:
        df.loc[butts_mask, 'Total_Sale_Normalized'] = np.nan
        
    # Rename branch
    df.loc[butts_mask, 'Branch Name'] = TARGET_NAME_NEW
    
    # 4. SAVE & VERIFY
    print("\nStep 4: Post-Verification & Saving...")
    
    post_butts_mask = (df['postcode'] == TARGET_PC_BUTTS) & (df['Branch Name'] == TARGET_NAME_NEW)
    post_other_mask = (df['postcode'] == 'CV6 5AU') & (df['Branch Name'] == TARGET_NAME_OLD)
    
    final_butts_count = post_butts_mask.sum()
    final_butts_sales = df[post_butts_mask]['Total Sale'].isna().sum()
    final_other_sales = df[post_other_mask]['Total Sale'].notna().sum()
    
    print(f"  Final rows for '{TARGET_NAME_NEW}': {final_butts_count}")
    print(f"  Rows for '{TARGET_NAME_NEW}' with Null Sales: {final_butts_sales}")
    print(f"  Rows for CV6 5AU with Valid Sales: {final_other_sales}")

    if final_butts_count == butts_count and final_butts_sales == butts_count:
        print("\n  [SUCCESS] All conditions met. Saving to master.")
        df.to_csv(MASTER_CSV, index=False)
        print("  Master dataset updated successfully.")
    else:
        print("\n  [FAILURE] Verification failed. Changes not saved.")

if __name__ == "__main__":
    repair_coventry_split()
