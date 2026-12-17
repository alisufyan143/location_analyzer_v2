import pandas as pd
import os
import shutil

MASTER_CSV = r'd:\Location-Analyzer-Prediction-\data\processed\v3_master_combined.csv'
BACKUP_CSV = r'd:\Location-Analyzer-Prediction-\data\processed\v3_master_combined_pre_wolverhampton_gt.csv'

XLS_FILES = [
    r"d:\Location-Analyzer-Prediction-\Dataset\Missing Data\Rios Data\Rio's Piri Piri - Wolverhampton - WV1 1TQ\2024\Sep.xls",
    r"d:\Location-Analyzer-Prediction-\Dataset\Missing Data\Rios Data\Rio's Piri Piri - Wolverhampton - WV1 1TQ\2024\Oct.xls",
    r"d:\Location-Analyzer-Prediction-\Dataset\Missing Data\Rios Data\Rio's Piri Piri - Wolverhampton - WV1 1TQ\2024\Nov.xls",
    r"d:\Location-Analyzer-Prediction-\Dataset\Missing Data\Rios Data\Rio's Piri Piri - Wolverhampton - WV1 1TQ\2024\Dec.xls",
    r"d:\Location-Analyzer-Prediction-\Dataset\Missing Data\Rios Data\Rio's Piri Piri - Wolverhampton - WV1 1TQ\2025\Jan.xls",
    r"d:\Location-Analyzer-Prediction-\Dataset\Missing Data\Rios Data\Rio's Piri Piri - Wolverhampton - WV1 1TQ\2025\Feb.xls",
    r"d:\Location-Analyzer-Prediction-\Dataset\Missing Data\Rios Data\Rio's Piri Piri - Wolverhampton - WV1 1TQ\2025\Mar.xls",
    r"d:\Location-Analyzer-Prediction-\Dataset\Missing Data\Rios Data\Rio's Piri Piri - Wolverhampton - WV1 1TQ\2025\Apr.xls",
    r"d:\Location-Analyzer-Prediction-\Dataset\Missing Data\Rios Data\Rio's Piri Piri - Wolverhampton - WV1 1TQ\2025\May.xls",
    r"d:\Location-Analyzer-Prediction-\Dataset\Missing Data\Rios Data\Rio's Piri Piri - Wolverhampton - WV1 1TQ\2025\Jun.xls"
]

BRANCH_NAME = "rio's piri piri wolverhampton"
POSTCODE = "WV1 1TQ"

def inject_wolverhampton_ground_truth():
    print("=== WOLVERHAMPTON PROTOCOL: VERIFY -> BACKUP -> INGEST -> VERIFY ===\n")
    
    # --- 1. INITIAL VERIFY & GT EXTRACTION ---
    print("Step 1: Extracting Ground Truth from Excel...")
    gt_data = {}
    
    for file_path in XLS_FILES:
        if not os.path.exists(file_path):
            print(f"  [WARNING] File not found: {os.path.basename(file_path)}")
            continue
        try:
            df_xls = pd.read_excel(file_path, header=None)
            for index, row in df_xls.iterrows():
                date_str_raw = str(row[0])
                if pd.isna(row[0]) or 'Total' in date_str_raw:
                    continue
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

    gt_dates = sorted(list(gt_data.keys()))
    if not gt_dates:
        print("  [CRITICAL FAILURE] No Ground Truth extracted.")
        return
        
    print(f"  Extracted {len(gt_data)} days of verified Ground Truth.")
    print(f"  Coverage: {gt_dates[0]} to {gt_dates[-1]}")
    expected_sum = sum(gt_data.values())
    print(f"  Total Ground Truth Sales Value: £{expected_sum:,.2f}\n")

    # Audit current master dataset
    print("Step 1.5: Auditing current Master Dataset state...")
    master_df = pd.read_csv(MASTER_CSV, low_memory=False)
    master_df['Date'] = master_df['Date'].astype(str)
    
    initial_rows = len(master_df)
    mask = (master_df['Branch Name'] == BRANCH_NAME) & (master_df['postcode'] == POSTCODE)
    
    existing_wlv = master_df[mask]
    print(f"  Current baseline rows for Wolverhampton: {len(existing_wlv)}")
    if len(existing_wlv) > 0:
        print(f"  Current baseline coverage: {existing_wlv['Date'].min()} to {existing_wlv['Date'].max()}")
    
    # Check for overlaps
    existing_dates = set(existing_wlv['Date'])
    gt_dates_set = set(gt_data.keys())
    overlap = existing_dates.intersection(gt_dates_set)
    print(f"  Overlapping Dates between GT and Master: {len(overlap)}\n")

    # --- 2. BACKUP ---
    print("Step 2: Creating Safety Backup...")
    shutil.copy2(MASTER_CSV, BACKUP_CSV)
    print(f"  Backup created at: {BACKUP_CSV}\n")

    # --- 3. INGESTION ---
    print("Step 3: Ingesting Ground Truth...")
    updates_made = 0
    missing_dates_added = 0
    new_rows_list = []
    
    # We need a clone source to copy base demographics from
    if len(existing_wlv) == 0:
        print("  [CRITICAL FAILURE] No clone source available for demographics. Branch does not exist.")
        return
        
    clone_base = existing_wlv.iloc[len(existing_wlv)-1].copy() # take last row as base
    
    for date_key, gt_sale in gt_data.items():
        row_mask = mask & (master_df['Date'] == date_key)
        
        if row_mask.sum() > 0:
            # Overwrite existing
            master_df.loc[row_mask, 'Total Sale'] = gt_sale
            updates_made += 1
        else:
            # Inject new row
            new_row = clone_base.copy()
            new_row['Date'] = date_key
            new_row['Total Sale'] = gt_sale
            new_row['Day_of_Week'] = pd.to_datetime(date_key).day_name()
            
            # Critical: Nullify derived columns that will need global feature recalculation
            # We don't guess these. The global script handles them.
            if 'Total_Sale_Normalized' in new_row: new_row['Total_Sale_Normalized'] = pd.NA
            if 'is_payday_window' in new_row: new_row['is_payday_window'] = pd.NA
            if 'is_weekend' in new_row: new_row['is_weekend'] = pd.NA
            if 'is_NYE' in new_row: new_row['is_NYE'] = pd.NA
            
            new_rows_list.append(new_row)
            missing_dates_added += 1

    if new_rows_list:
        new_df = pd.DataFrame(new_rows_list)
        master_df = pd.concat([master_df, new_df], ignore_index=True)

    print(f"  Overwrote {updates_made} existing rows.")
    print(f"  Injected {missing_dates_added} brand new dates.")

    # --- 4. FINAL VERIFICATION ---
    print("\nStep 4: Strict Final Verification...")
    final_wlv = master_df[(master_df['Branch Name'] == BRANCH_NAME) & (master_df['postcode'] == POSTCODE)]
    final_wlv_gt_window = final_wlv[final_wlv['Date'].isin(gt_data.keys())]
    
    actual_rows_in_window = len(final_wlv_gt_window)
    actual_sum_in_window = final_wlv_gt_window['Total Sale'].sum()
    
    print(f"  Expected GT Rows : {len(gt_data)}")
    print(f"  Actual GT Rows   : {actual_rows_in_window}")
    print(f"  Expected GT Sum  : £{expected_sum:,.2f}")
    print(f"  Actual GT Sum    : £{actual_sum_in_window:,.2f}")
    
    if actual_rows_in_window == len(gt_data) and abs(actual_sum_in_window - expected_sum) < 0.01:
        print("  [SUCCESS] All Ground Truth successfully verified bit-for-bit.")
        
        master_df.to_csv(MASTER_CSV, index=False)
        print(f"\nFinal Master length: {len(master_df)} (Original: {initial_rows})")
        print("Master successfully updated and saved.")
    else:
        print("  [CRITICAL FAILURE] Verification mismatch. Changes have NOT been saved.")

if __name__ == "__main__":
    inject_wolverhampton_ground_truth()
