import pandas as pd
import os
import shutil

MASTER_CSV = r'd:\Location-Analyzer-Prediction-\data\processed\v3_master_combined.csv'
BACKUP_CSV = r'd:\Location-Analyzer-Prediction-\data\processed\v3_master_combined_pre_coventry_cv6_ingest.csv'

BATCH = [
    {"file": r"d:\Location-Analyzer-Prediction-\Dataset\Missing Data\Rios Data\Rio's Piri Piri - Coventry - CV6 5AU\2025\Feb.xls", "name": "rio's piri piri coventry", "pc": "CV6 5AU"},
    {"file": r"d:\Location-Analyzer-Prediction-\Dataset\Missing Data\Rios Data\Rio's Piri Piri - Coventry - CV6 5AU\2025\Mar.xls", "name": "rio's piri piri coventry", "pc": "CV6 5AU"},
    {"file": r"d:\Location-Analyzer-Prediction-\Dataset\Missing Data\Rios Data\Rio's Piri Piri - Coventry - CV6 5AU\2025\Apr.xls", "name": "rio's piri piri coventry", "pc": "CV6 5AU"},
    {"file": r"d:\Location-Analyzer-Prediction-\Dataset\Missing Data\Rios Data\Rio's Piri Piri - Coventry - CV6 5AU\2025\May.xls", "name": "rio's piri piri coventry", "pc": "CV6 5AU"},
    {"file": r"d:\Location-Analyzer-Prediction-\Dataset\Missing Data\Rios Data\Rio's Piri Piri - Coventry - CV6 5AU\2025\Jun.xls", "name": "rio's piri piri coventry", "pc": "CV6 5AU"},
]

def ingest_coventry_cv6_gt():
    print("=== COVENTRY CV6 INGESTION: VERIFY -> BACKUP -> INGEST -> VERIFY ===\n")
    
    # --- 1. PRE-VERIFY & EXTRACT GT ---
    print("Step 1: Extracting Ground Truth from Excel files...")
    all_gt_data = [] # List of dicts
    total_expected_days = 0
    total_expected_sum = 0
    
    # Combined GT extraction logic
    gt_map = {} # date -> sale
    
    for item in BATCH:
        file_path = item['file']
        if not os.path.exists(file_path):
            print(f"  [ERROR] File not found: {os.path.basename(file_path)}")
            return
            
        try:
            # Most of these files have 3-4 header rows. We'll look for the 'Date' row or just parse all.
            df_xls = pd.read_excel(file_path, header=None)
            for index, row in df_xls.iterrows():
                date_str_raw = str(row[0]).strip()
                if pd.isna(row[0]) or 'Date' in date_str_raw or 'Total' in date_str_raw or 'Daily' in date_str_raw or date_str_raw == 'nan':
                    continue
                try:
                    parsed_date = pd.to_datetime(date_str_raw, errors='coerce')
                    if pd.notna(parsed_date):
                        date_key = parsed_date.strftime('%Y-%m-%d')
                        net_sales = pd.to_numeric(row[1], errors='coerce')
                        vat = pd.to_numeric(row[2], errors='coerce') if len(row) > 2 else 0.0
                        if pd.notna(net_sales):
                            sale_val = round(net_sales + (vat if pd.notna(vat) else 0.0), 2)
                            gt_map[date_key] = sale_val
                except Exception: pass
        except Exception as e:
            print(f"  [ERROR] Failed reading {file_path}: {e}")
            return
            
    total_expected_days = len(gt_map)
    total_expected_sum = sum(gt_map.values())
    
    if total_expected_days == 0:
        print("  [CRITICAL] No data extracted from Excel files.")
        return

    print(f"  Extraction done. Total {total_expected_days} days. Total Sum: £{total_expected_sum:,.2f}")

    print("\nStep 1.5: Loading Master Dataset...")
    master_df = pd.read_csv(MASTER_CSV, low_memory=False)
    master_df['Date'] = master_df['Date'].astype(str)
    initial_rows = len(master_df)

    # --- 2. BACKUP ---
    print("\nStep 2: Creating Safety Backup...")
    shutil.copy2(MASTER_CSV, BACKUP_CSV)
    print(f"  Backup created at: {BACKUP_CSV}\n")

    # --- 3. INGESTION ---
    print("Step 3: Ingesting Ground Truth...")
    
    target_name = "rio's piri piri coventry"
    target_pc = "CV6 5AU"
    
    mask = (master_df['Branch Name'] == target_name) & (master_df['postcode'] == target_pc)
    existing_branch = master_df[mask]
    
    if len(existing_branch) == 0:
        print(f"  [ERROR] No base rows found for {target_name} ({target_pc}) to clone demographics from.")
        return
        
    clone_base = existing_branch.iloc[-1].copy()
    
    updates_count = 0
    injections_count = 0
    new_rows = []
    
    for date_key, gt_sale in gt_map.items():
        row_mask = mask & (master_df['Date'] == date_key)
        
        if row_mask.sum() > 0:
            master_df.loc[row_mask, 'Total Sale'] = gt_sale
            # Nullify derived
            if 'Total_Sale_Normalized' in master_df.columns: master_df.loc[row_mask, 'Total_Sale_Normalized'] = pd.NA
            updates_count += 1
        else:
            new_row = clone_base.copy()
            new_row['Date'] = date_key
            new_row['Total Sale'] = gt_sale
            new_row['Day_of_Week'] = pd.to_datetime(date_key).day_name()
            
            # Nullify derived columns
            for col in ['Total_Sale_Normalized', 'is_payday_window', 'is_weekend', 'is_NYE']:
                if col in new_row: new_row[col] = pd.NA
                
            new_rows.append(new_row)
            injections_count += 1

    if new_rows:
        new_df = pd.DataFrame(new_rows)
        master_df = pd.concat([master_df, new_df], ignore_index=True)

    print(f"  Overwrote {updates_count} existing rows.")
    print(f"  Injected {injections_count} brand new dates.\n")

    # --- 4. FINAL VERIFICATION ---
    print("Step 4: Strict Final Verification...")
    
    final_mask = (master_df['Branch Name'] == target_name) & (master_df['postcode'] == target_pc)
    final_window = master_df[final_mask & master_df['Date'].isin(gt_map.keys())]
    
    actual_sum = final_window['Total Sale'].sum()
    actual_days = len(final_window)
    
    if actual_days == total_expected_days and abs(actual_sum - total_expected_sum) < 0.01:
        print(f"  [PASS] 100% Match | Expected: {total_expected_days} days, £{total_expected_sum:,.2f} | Actual: {actual_days} days, £{actual_sum:,.2f}")
        master_df.to_csv(MASTER_CSV, index=False)
        print(f"\nFinal Master length: {len(master_df)} (Original: {initial_rows})")
        print("  [SUCCESS] Master successfully updated and saved.")
    else:
        print(f"  [FAILURE] Mismatch! | Expected Sum: £{total_expected_sum:,.2f}, Actual: £{actual_sum:,.2f} | Expected Days: {total_expected_days}, Actual: {actual_days}")
        print("  Changes NOT saved to MASTER CSV.")

if __name__ == "__main__":
    ingest_coventry_cv6_gt()
