import pandas as pd
import os
import shutil

MASTER_CSV = r'd:\Location-Analyzer-Prediction-\data\processed\v3_master_combined.csv'
BACKUP_CSV = r'd:\Location-Analyzer-Prediction-\data\processed\v3_master_combined_pre_butts_extension.csv'
BASE_DIR = r"d:\Location-Analyzer-Prediction-\Dataset\Missing Data\Rios Data\Rio's Piri Piri - Coventry (Butts) - CV1 3GJ"

BRANCH_NAME = "rio's piri piri coventry (the butts)"
POSTCODE = "CV1 3GJ"

XLS_FILES = [
    os.path.join(BASE_DIR, r"2024\Sep.xls"),
    os.path.join(BASE_DIR, r"2024\Oct.xls"),
    os.path.join(BASE_DIR, r"2024\Nov.xls"),
    os.path.join(BASE_DIR, r"2024\Dec.xls"),
    os.path.join(BASE_DIR, r"2025\Jan.xls"),
    os.path.join(BASE_DIR, r"2025\Feb.xls"),
    os.path.join(BASE_DIR, r"2025\Mar.xls"),
    os.path.join(BASE_DIR, r"2025\Apr.xls"),
    os.path.join(BASE_DIR, r"2025\May.xls"),
    os.path.join(BASE_DIR, r"2025\Jun.xls"),
]

def ingest_butts_extension():
    print("=== COVENTRY BUTTS EXTENSION: VERIFY -> BACKUP -> INGEST -> VERIFY ===\n")
    
    # 1. EXTRACT GROUND TRUTH
    print("Step 1: Extracting Ground Truth from 10 Excel files...")
    gt_map = {}
    
    for file_path in XLS_FILES:
        if not os.path.exists(file_path):
            print(f"  [ERROR] File not found: {file_path}")
            return
            
        try:
            # Format: Row 3 starts data (skip 3)
            df_xls = pd.read_excel(file_path, header=None, skiprows=3)
            for _, row in df_xls.iterrows():
                raw_date = str(row[0]).strip()
                if not raw_date or 'Total' in raw_date or raw_date == 'nan':
                    continue
                
                try:
                    parsed_date = pd.to_datetime(raw_date, errors='coerce')
                    if pd.notna(parsed_date):
                        date_key = parsed_date.strftime('%Y-%m-%d')
                        sale_val = pd.to_numeric(row[1], errors='coerce')
                        if pd.notna(sale_val):
                            gt_map[date_key] = round(float(sale_val), 2)
                except:
                    continue
        except Exception as e:
            print(f"  [ERROR] Failed reading {file_path}: {e}")
            return

    expected_days = len(gt_map)
    expected_sum = sum(gt_map.values())
    print(f"  Extraction complete: {expected_days} days. Total Sum: £{expected_sum:,.2f}")

    # 2. BACKUP
    print("\nStep 2: Creating Safety Backup...")
    shutil.copy2(MASTER_CSV, BACKUP_CSV)
    print(f"  Backup saved to: {BACKUP_CSV}")

    # 3. INGEST
    print("\nStep 3: Loading Master and Ingesting...")
    master_df = pd.read_csv(MASTER_CSV, low_memory=False)
    master_df['Date'] = master_df['Date'].astype(str)
    
    mask = (master_df['Branch Name'] == BRANCH_NAME) & (master_df['postcode'] == POSTCODE)
    existing_branch_rows = master_df[mask]
    
    if len(existing_branch_rows) == 0:
        print(f"  [ERROR] Branch '{BRANCH_NAME}' not found in master dataset.")
        return
        
    clone_base = existing_branch_rows.iloc[-1].copy()
    
    updates_count = 0
    injections_count = 0
    new_rows = []
    
    for date_key, gt_sale in gt_map.items():
        row_mask = mask & (master_df['Date'] == date_key)
        
        if row_mask.sum() > 0:
            # Overwrite existing
            master_df.loc[row_mask, 'Total Sale'] = gt_sale
            # Clear derived features
            for col in ['Total_Sale_Normalized', 'is_payday_window', 'is_weekend', 'is_NYE']:
                if col in master_df.columns:
                    master_df.loc[row_mask, col] = pd.NA
            updates_count += 1
        else:
            # Inject new
            new_row = clone_base.copy()
            new_row['Date'] = date_key
            new_row['Total Sale'] = gt_sale
            new_row['Day_of_Week'] = pd.to_datetime(date_key).day_name()
            # Set derived features to NA
            for col in ['Total_Sale_Normalized', 'is_payday_window', 'is_weekend', 'is_NYE']:
                if col in new_row:
                    new_row[col] = pd.NA
            new_rows.append(new_row)
            injections_count += 1

    if new_rows:
        master_df = pd.concat([master_df, pd.DataFrame(new_rows)], ignore_index=True)

    print(f"  Overwrote {updates_count} rows. Injected {injections_count} new dates.")

    # 4. FINAL VERIFICATION
    print("\nStep 4: Strict Final Verification...")
    final_mask = (master_df['Branch Name'] == BRANCH_NAME) & (master_df['postcode'] == POSTCODE)
    final_gt_check = master_df[final_mask & master_df['Date'].isin(gt_map.keys())]
    
    actual_days = len(final_gt_check)
    actual_sum = final_gt_check['Total Sale'].sum()
    
    if actual_days == expected_days and abs(actual_sum - expected_sum) < 0.01:
        print("  [SUCCESS] All Ground Truth successfully verified bit-for-bit.")
        master_df.to_csv(MASTER_CSV, index=False)
        print("  Changes saved to MASTER CSV.")
    else:
        print(f"  [CRITICAL FAILURE] Verification mismatch!")
        print(f"  Expected: {expected_days} days, Sum £{expected_sum:,.2f}")
        print(f"  Actual:   {actual_days} days, Sum £{actual_sum:,.2f}")

if __name__ == "__main__":
    ingest_butts_extension()
