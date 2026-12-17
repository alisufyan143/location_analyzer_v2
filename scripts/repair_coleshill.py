import pandas as pd
import os
import shutil

# Configuration
MASTER_CSV = r'd:\Location-Analyzer-Prediction-\data\processed\v3_master_combined.csv'
BACKUP_CSV = r'd:\Location-Analyzer-Prediction-\data\processed\v3_master_combined_pre_coleshill_fix.csv'

# Target Identity
TARGET_NAME = "rio's piri piri coleshill"
TARGET_PC = "B36 8DT"

# Variation to Fix
ALT_NAME = "rios piri piri coleshill"
ALT_PC = "B36 8AB"

def solve_coleshill_correction():
    print("=== COLESHILL (B36 8DT) CORRECTION & UNIFICATION ===\n")

    # --- 1. LOAD DATA ---
    print("Step 1: Loading Master Dataset...")
    df = pd.read_csv(MASTER_CSV, low_memory=False)
    df['Date'] = pd.to_datetime(df['Date'], errors='coerce')

    # --- 2. BACKUP ---
    print(f"\nStep 2: Creating Safety Backup...")
    shutil.copy2(MASTER_CSV, BACKUP_CSV)
    print(f"  Backup saved to: {BACKUP_CSV}")

    # --- 3. POSTCODE CORRECTION & STANDARDIZATION ---
    print(f"\nStep 3: Correcting Postcode and Unifying Name...")
    
    # Identify the specific variation rows
    mask_fix = (df['Branch Name'] == ALT_NAME) & (df['postcode'] == ALT_PC)
    count_fix = mask_fix.sum()
    
    df.loc[mask_fix, 'postcode'] = TARGET_PC
    df.loc[mask_fix, 'Branch Name'] = TARGET_NAME
    print(f"  Fixed {count_fix} rows from '{ALT_NAME}' at '{ALT_PC}' -> '{TARGET_NAME}' at '{TARGET_PC}'.")

    # --- 4. DEDUPLICATION (The 20 matching Oct 2024 days) ---
    print(f"\nStep 4: Executing Deduplication for Unified Branch...")
    
    mask_unified = (df['Branch Name'] == TARGET_NAME) & (df['postcode'] == TARGET_PC)
    initial_count = mask_unified.sum()
    
    # Sort and drop duplicates on Date
    unified_df = df[mask_unified].sort_values('Date').drop_duplicates(subset=['Date'], keep='first')
    
    # Reconstruct
    df_others = df[~mask_unified]
    df_final = pd.concat([df_others, unified_df], ignore_index=True)
    
    final_mask = (df_final['Branch Name'] == TARGET_NAME) & (df_final['postcode'] == TARGET_PC)
    final_count = final_mask.sum()
    rows_removed = initial_count - final_count
    
    print(f"  Initial rows after rename: {initial_count}")
    print(f"  Final rows after deduplication: {final_count}")
    print(f"  Redundant rows removed: {rows_removed} (Expected 20)")

    # --- 5. CRITICAL FINAL AUDIT ---
    print("\n--- STEP 5: CRITICAL FINAL AUDIT ---")
    
    # Check for legacy postcode leakage
    leakage = df_final[df_final['postcode'] == ALT_PC]
    if len(leakage) == 0:
        print(f"  [SUCCESS] No rows remain with incorrect postcode '{ALT_PC}'.")
    else:
        print(f"  [FAILURE] {len(leakage)} rows still have incorrect postcode '{ALT_PC}'.")
        # Detail leakage
        print(leakage[['Branch Name', 'Date', 'postcode']].head())

    # Check November 2024 (The 25 days)
    nov_rows = df_final[final_mask & (df_final['Date'].dt.month == 11) & (df_final['Date'].dt.year == 2024)]
    print(f"  November 2024 Rows: {len(nov_rows)} (Expected 25)")
    
    if len(nov_rows) == 25:
        print("  [SUCCESS] November Data Preserved.")
    else:
        print(f"  [CRITICAL FAILURE] November Data count mismatch: {len(nov_rows)} != 25")
        return

    # Save
    print(f"\nFinalizing update to: {MASTER_CSV}")
    df_final.to_csv(MASTER_CSV, index=False)
    print("Coleshill Mission Successful.")

if __name__ == "__main__":
    solve_coleshill_correction()
