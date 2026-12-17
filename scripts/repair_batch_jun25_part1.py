import pandas as pd
import os
import shutil

MASTER_CSV = r'd:\Location-Analyzer-Prediction-\data\processed\v3_master_combined.csv'
BACKUP_CSV = r'd:\Location-Analyzer-Prediction-\data\processed\v3_master_combined_pre_jun25_batch1.csv'

BATCH = [
    {"file": r"d:\Location-Analyzer-Prediction-\Dataset\Missing Data\Rios Data\Rio's Piri Piri - Weymouth - DT4 8NY\2025\Jun.xls", "name": "rio's piri piri weymouth", "pc": "DT4 8NY"},
    {"file": r"d:\Location-Analyzer-Prediction-\Dataset\Missing Data\Rios Data\Rio's Piri Piri - Wembley - HA9 9JS\2025\Jun.xls", "name": "rio's piri piri wembley", "pc": "HA9 9JS"},
    {"file": r"d:\Location-Analyzer-Prediction-\Dataset\Missing Data\Rios Data\Rio's Piri Piri - Watford - WD24 4FT\2025\Jun.xls", "name": "rio's piri piri watford", "pc": "WD24 4FT"},
    {"file": r"d:\Location-Analyzer-Prediction-\Dataset\Missing Data\Rios Data\Rio's Piri Piri - Warrington - WA1 2RU\2025\Jun.xls", "name": "rio's piri piri warrington", "pc": "WA1 2RU"},
    {"file": r"d:\Location-Analyzer-Prediction-\Dataset\Missing Data\Rios Data\Rio's Piri Piri - Stratford - B11 4AT\2025\Jun.xls", "name": "rio's piri piri stratford", "pc": "B11 4AT"},
    {"file": r"d:\Location-Analyzer-Prediction-\Dataset\Missing Data\Rios Data\Rio's Piri Piri - Stourbridge - DY8 1DE\2025\Jun.xls", "name": "rio's piri piri stourbridge", "pc": "DY8 1DE"},
    {"file": r"d:\Location-Analyzer-Prediction-\Dataset\Missing Data\Rios Data\Rio's Piri Piri - Southampton - SO17 2NG\2025\Jun.xls", "name": "rio's piri piri southampton", "pc": "SO17 2NG"}
]

def ingest_batch_ground_truth():
    print("=== BATCH INGESTION (JUNE 2025) ===\n")
    
    # --- 1. PRE-VERIFY & EXTRACT GT ---
    print("Step 1: Extracting Ground Truth from Excel files...")
    all_gt_data = [] # List of dicts
    
    for item in BATCH:
        file_path = item['file']
        branch_name = item['name']
        pc = item['pc']
        gt_data = {}
        
        if not os.path.exists(file_path):
            print(f"  [ERROR] File not found: {os.path.basename(file_path)}")
            return
            
        try:
            df_xls = pd.read_excel(file_path, header=None)
            for index, row in df_xls.iterrows():
                date_str_raw = str(row[0])
                if pd.isna(row[0]) or 'Total' in date_str_raw: continue
                try:
                    parsed_date = pd.to_datetime(date_str_raw, errors='coerce')
                    if pd.notna(parsed_date):
                        date_key = parsed_date.strftime('%Y-%m-%d')
                        net_sales = pd.to_numeric(row[1], errors='coerce')
                        vat = pd.to_numeric(row[2], errors='coerce') if len(row) > 2 else 0.0
                        if pd.notna(net_sales):
                            gt_data[date_key] = round(net_sales + (vat if pd.notna(vat) else 0.0), 2)
                except Exception: pass
        except Exception as e:
            print(f"  [ERROR] Failed reading {file_path}: {e}")
            return
            
        expected_sum = sum(gt_data.values())
        print(f"  {branch_name} ({pc}): Extracted {len(gt_data)} days. Sum: £{expected_sum:,.2f}")
        all_gt_data.append({"info": item, "data": gt_data, "expected_sum": expected_sum})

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
    new_rows_total = []
    updated_rows_count = 0
    injected_rows_count = 0
    
    for branch_gt in all_gt_data:
        b_name = branch_gt['info']['name']
        pc = branch_gt['info']['pc']
        data = branch_gt['data']
        
        mask = (master_df['Branch Name'] == b_name) & (master_df['postcode'] == pc)
        existing_branch = master_df[mask]
        
        if len(existing_branch) == 0:
            print(f"  [ERROR] No base rows found for {b_name} ({pc}) to clone demographics from.")
            return
            
        clone_base = existing_branch.iloc[-1].copy()
        
        for date_key, gt_sale in data.items():
            row_mask = mask & (master_df['Date'] == date_key)
            
            if row_mask.sum() > 0:
                master_df.loc[row_mask, 'Total Sale'] = gt_sale
                updated_rows_count += 1
            else:
                new_row = clone_base.copy()
                new_row['Date'] = date_key
                new_row['Total Sale'] = gt_sale
                new_row['Day_of_Week'] = pd.to_datetime(date_key).day_name()
                
                # Nullify derived columns for global script later
                if 'Total_Sale_Normalized' in new_row: new_row['Total_Sale_Normalized'] = pd.NA
                if 'is_payday_window' in new_row: new_row['is_payday_window'] = pd.NA
                if 'is_weekend' in new_row: new_row['is_weekend'] = pd.NA
                if 'is_NYE' in new_row: new_row['is_NYE'] = pd.NA
                
                new_rows_total.append(new_row)
                injected_rows_count += 1

    if new_rows_total:
        new_df = pd.DataFrame(new_rows_total)
        master_df = pd.concat([master_df, new_df], ignore_index=True)

    print(f"  Overwrote {updated_rows_count} existing rows.")
    print(f"  Injected {injected_rows_count} brand new dates.\n")

    # --- 4. FINAL VERIFICATION ---
    print("Step 4: Strict Final Verification...")
    all_passed = True
    
    for branch_gt in all_gt_data:
        b_name = branch_gt['info']['name']
        pc = branch_gt['info']['pc']
        expected_sum = branch_gt['expected_sum']
        expected_days = len(branch_gt['data'])
        gt_keys = list(branch_gt['data'].keys())
        
        final_branch = master_df[(master_df['Branch Name'] == b_name) & (master_df['postcode'] == pc)]
        final_window = final_branch[final_branch['Date'].isin(gt_keys)]
        
        actual_sum = final_window['Total Sale'].sum()
        actual_days = len(final_window)
        
        if actual_days != expected_days or abs(actual_sum - expected_sum) > 0.01:
            all_passed = False
            print(f"  [FAILURE] {b_name} mismatch | Expected Sum: £{expected_sum:,.2f}, Actual: £{actual_sum:,.2f} | Expected Days: {expected_days}, Actual: {actual_days}")
        else:
            print(f"  [PASS] {b_name:<30} | 100% Match (Sum: £{actual_sum:,.2f})")
            
    if all_passed:
        master_df.to_csv(MASTER_CSV, index=False)
        print(f"\nFinal Master length: {len(master_df)} (Original: {initial_rows})")
        print("  [SUCCESS] Master successfully updated and saved.")
    else:
        print("  [CRITICAL FAILURE] Verification failed. Changes NOT saved.")

if __name__ == "__main__":
    ingest_batch_ground_truth()
