import pandas as pd
import os
import shutil
import numpy as np

MASTER_CSV = r'd:\Location-Analyzer-Prediction-\data\processed\v3_master_combined.csv'
BACKUP_CSV = r'd:\Location-Analyzer-Prediction-\data\processed\v3_master_combined_pre_butts_gt_ingest.csv'
DATA_DIR = r"d:\Location-Analyzer-Prediction-\Dataset\Missing Data\Rios Data\Rio's Piri Piri - Coventry (Butts) - CV1 3GJ"

BRANCH_NAME = "Rio's Piri Piri Coventry (The Butts)"
POSTCODE = "CV1 3GJ"

def ingest_butts_gt():
    print("=== COVENTRY BUTTS INGESTION: VERIFY -> BACKUP -> INGEST -> VERIFY ===\n")
    
    # --- 1. PRE-VERIFY & EXTRACT GT ---
    print("Step 1: Extracting Ground Truth from 45 Excel files...")
    gt_data = {}
    
    years = ["2021", "2022", "2023", "2024"]
    files_processed = 0
    
    for year in years:
        year_dir = os.path.join(DATA_DIR, year)
        if not os.path.exists(year_dir): continue
        
        for file in os.listdir(year_dir):
            if not file.endswith(".xls"): continue
            file_path = os.path.join(year_dir, file)
            
            try:
                # Based on peek: Data starts at row 3 (0-indexed). Date in col 0, Amount in col 1.
                df_xls = pd.read_excel(file_path, header=None, skiprows=3)
                for _, row in df_xls.iterrows():
                    raw_date = str(row[0]).strip()
                    # Skip 'Total' or empty rows
                    if not raw_date or 'Total' in raw_date or raw_date == 'nan':
                        continue
                    
                    # Extract date part. Format usually: 'Fri  01-Jan-2021'
                    # We can try parsing the whole thing or just the last part
                    try:
                        parsed_date = pd.to_datetime(raw_date, errors='coerce')
                        if pd.notna(parsed_date):
                            date_key = parsed_date.strftime('%Y-%m-%d')
                            sale_val = pd.to_numeric(row[1], errors='coerce')
                            if pd.notna(sale_val):
                                gt_data[date_key] = round(float(sale_val), 2)
                    except:
                        continue
                files_processed += 1
            except Exception as e:
                print(f"  [ERROR] Failed reading {file_path}: {e}")

    gt_dates = sorted(list(gt_data.keys()))
    if not gt_dates:
        print("  [CRITICAL FAILURE] No Ground Truth extracted.")
        return
        
    print(f"  Successfully processed {files_processed} files.")
    print(f"  Extracted {len(gt_data)} days of verified Ground Truth.")
    print(f"  Coverage: {gt_dates[0]} to {gt_dates[-1]}")
    expected_sum = sum(gt_data.values())
    print(f"  Total Ground Truth Sales: £{expected_sum:,.2f}")

    # --- 2. BACKUP ---
    print("\nStep 2: Creating Safety Backup...")
    shutil.copy2(MASTER_CSV, BACKUP_CSV)
    print(f"  Backup created at: {BACKUP_CSV}")

    # --- 3. INGESTION ---
    print("\nStep 3: Loading Master Dataset and Ingesting...")
    master_df = pd.read_csv(MASTER_CSV, low_memory=False)
    master_df['Date'] = master_df['Date'].astype(str)
    
    mask = (master_df['Branch Name'] == BRANCH_NAME) & (master_df['postcode'] == POSTCODE)
    existing_baseline = master_df[mask]
    
    print(f"  Current baseline rows for The Butts: {len(existing_baseline)}")
    
    updates_made = 0
    injected_dates = 0
    
    # We will primarily overwrite the Nulls we created earlier
    for date_key, gt_sale in gt_data.items():
        row_mask = mask & (master_df['Date'] == date_key)
        
        if row_mask.sum() > 0:
            master_df.loc[row_mask, 'Total Sale'] = gt_sale
            updates_made += 1
        else:
            # If date doesn't exist, we might need to inject, but for now let's focus on overwriting
            # since the master usually has full coverage.
            pass

    print(f"  Overwrote {updates_made} records with Ground Truth values.")

    # --- 4. FINAL VERIFICATION ---
    print("\nStep 4: Strict Final Verification...")
    final_baseline = master_df[mask]
    final_gt_window = final_baseline[final_baseline['Date'].isin(gt_data.keys())]
    
    actual_days = len(final_gt_window[final_gt_window['Total Sale'].notna()])
    actual_sum = final_gt_window['Total Sale'].sum()
    
    print(f"  Expected GT Days : {len(gt_data)}")
    print(f"  Actual GT Days   : {actual_days}")
    print(f"  Expected GT Sum  : £{expected_sum:,.2f}")
    print(f"  Actual GT Sum    : £{actual_sum:,.2f}")
    
    if actual_days == len(gt_data) and abs(actual_sum - expected_sum) < 0.01:
        print("  [SUCCESS] All Ground Truth successfully verified.")
        master_df.to_csv(MASTER_CSV, index=False)
        print("  Master dataset updated and saved.")
    else:
        print("  [CRITICAL FAILURE] Verification mismatch. Changes NOT saved.")

if __name__ == "__main__":
    ingest_butts_gt()
