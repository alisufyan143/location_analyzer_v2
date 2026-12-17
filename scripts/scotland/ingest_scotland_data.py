"""
Script to safely ingest Scottish demographics into the master dataset.
Protocol: Verify -> Backup -> Ingest -> Verify
"""
import pandas as pd
import shutil
import os

# --- Paths ---
MASTER_CSV = r"d:\Location-Analyzer-Prediction-\data\processed\v3_master_combined.csv"
SCOTLAND_CSV = r"d:\Location-Analyzer-Prediction-\data\processed\scotland_master_demographics.csv"
BACKUP_CSV = r"d:\Location-Analyzer-Prediction-\data\processed\v3_master_combined_BACKUP_Pre_Scotland.csv"

def run_ingestion():
    print("--- INGESTION PROTOCOL: SCOTLAND ---")
    
    # 1. VERIFY (Pre)
    print("[1/4] VERIFY: Checking source files...")
    if not os.path.exists(MASTER_CSV):
        print(f"[ERR] Master file not found: {MASTER_CSV}")
        return
    if not os.path.exists(SCOTLAND_CSV):
        print(f"[ERR] Scotland demographics file not found: {SCOTLAND_CSV}")
        return
        
    master_df = pd.read_csv(MASTER_CSV)
    scotland_df = pd.read_csv(SCOTLAND_CSV)
    
    print(f"  - Master rows: {len(master_df)}")
    print(f"  - Scotland postcodes to ingest: {len(scotland_df)}")
    
    # 2. BACKUP
    print(f"[2/4] BACKUP: Creating {os.path.basename(BACKUP_CSV)}...")
    shutil.copy2(MASTER_CSV, BACKUP_CSV)
    if os.path.exists(BACKUP_CSV):
        print("  [OK] Backup created successfully.")
    else:
        print("  [ERR] Backup failed!")
        return

    # 3. INGEST
    print("[3/4] INGEST: Critically updating master records...")
    # Normalize postcodes for merging
    master_df['postcode_clean'] = master_df['postcode'].str.replace(' ', '').str.upper()
    scotland_df['postcode_clean'] = scotland_df['postcode'].str.replace(' ', '').str.upper()
    
    # Identify which columns to update
    update_cols = [
        "population", "households", "avg_household_income", "unemployment_rate",
        "working", "unemployed", "ab", "c1/c2", "de", "white", "non-white",
        "Distance_to_Nearest_Station", "Nearby_Station_Count", "Nearest_Station_Type",
        "Transport_Accessibility_Score", "percent_muslim"
    ]
    
    # We use scotland_df as the source of truth for these postcodes
    # Convert scotland_df to a dict for fast lookup: {pc: {col: val}}
    scot_lookup = scotland_df.set_index('postcode_clean')[update_cols].to_dict('index')
    
    updated_count = 0
    for idx, row in master_df.iterrows():
        pc = row['postcode_clean']
        if pc in scot_lookup:
            for col in update_cols:
                master_df.at[idx, col] = scot_lookup[pc][col]
            updated_count += 1
            
    # Cleanup and Save
    master_df.drop(columns=['postcode_clean'], inplace=True)
    master_df.to_csv(MASTER_CSV, index=False)
    print(f"  [OK] Updated {updated_count} rows in master dataset.")

    # 4. VERIFY (Post)
    print("[4/4] VERIFY: Validating final dataset...")
    final_df = pd.read_csv(MASTER_CSV)
    
    # Check a sample (AB24 4RZ or G1 1XW)
    sample_pc = scotland_df.iloc[0]['postcode']
    sample_row = final_df[final_df['postcode'] == sample_pc]
    
    if not sample_row.empty:
        val = sample_row.iloc[0]['avg_household_income']
        print(f"  - Verification Check ({sample_pc}): avg_household_income = {val}")
        if str(val) != "PENDING" and str(val) != "0":
            print("  [SUCCESS] Scotland demographics are correctly ingested.")
        else:
            print("  [FAILURE] Demographics still show PENDING/0.")
    else:
        print(f"  [ERR] Sample postcode {sample_pc} not found in master!")

    print(f"  - Final Master rows: {len(final_df)} (Original: {len(master_df)})")
    print("--- INGESTION COMPLETE ---")

if __name__ == "__main__":
    run_ingestion()
