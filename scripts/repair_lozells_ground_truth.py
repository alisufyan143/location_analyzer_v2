import pandas as pd
import os
import shutil

MASTER_CSV = r'd:\Location-Analyzer-Prediction-\data\processed\v3_master_combined.csv'
BACKUP_CSV = r'd:\Location-Analyzer-Prediction-\data\processed\v3_master_combined_pre_lozells_gt.csv'

XLS_FILES = [
    r"d:\Location-Analyzer-Prediction-\Dataset\Missing Data\Rios Data\Rio's Piri Piri - Lozells - B19 1HA\2024\Oct.xls",
    r"d:\Location-Analyzer-Prediction-\Dataset\Missing Data\Rios Data\Rio's Piri Piri - Lozells - B19 1HA\2024\Nov.xls",
    r"d:\Location-Analyzer-Prediction-\Dataset\Missing Data\Rios Data\Rio's Piri Piri - Lozells - B19 1HA\2025\Feb.xls",
    r"d:\Location-Analyzer-Prediction-\Dataset\Missing Data\Rios Data\Rio's Piri Piri - Lozells - B19 1HA\2025\Mar.xls",
    r"d:\Location-Analyzer-Prediction-\Dataset\Missing Data\Rios Data\Rio's Piri Piri - Lozells - B19 1HA\2025\Apr.xls",
    r"d:\Location-Analyzer-Prediction-\Dataset\Missing Data\Rios Data\Rio's Piri Piri - Lozells - B19 1HA\2025\May.xls"
]

def inject_lozells_ground_truth():
    print("=== INJECTING LOZELLS GROUND TRUTH ===\n")
    
    # 1. Parse Ground Truth
    print("Step 1: Extracting Ground Truth from Excel...")
    gt_data = {}
    
    for file_path in XLS_FILES:
        if not os.path.exists(file_path):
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
                except Exception:
                    pass
        except Exception:
            pass

    print(f"Extracted {len(gt_data)} days of verified Ground Truth.\n")

    # 2. Master Backup
    print("Step 2: Creating Safety Backup...")
    shutil.copy2(MASTER_CSV, BACKUP_CSV)
    print(f"Backup created at: {BACKUP_CSV}\n")

    # 3. Load Master
    print("Step 3: Loading Master Dataset...")
    master_df = pd.read_csv(MASTER_CSV, low_memory=False)
    
    initial_rows = len(master_df)
    
    name_keep = "rio's piri piri lozells"
    name_drop = "rios piri piri birmingham"
    pc = "B19 1HA"

    # 4. Drop the corrupted ghost branch
    print(f"\nStep 4: Dropping corrupted '{name_drop}' rows...")
    drop_mask = (master_df['postcode'] == pc) & (master_df['Branch Name'] == name_drop)
    rows_to_drop = drop_mask.sum()
    master_df = master_df[~drop_mask].copy()
    print(f"Dropped {rows_to_drop} corrupted rows.")

    # 5. Inject Ground Truth into the retained branch
    print(f"\nStep 5: Injecting exact Ground Truth into '{name_keep}'...")
    updates_made = 0
    missing_dates_added = 0
    
    master_df['Date'] = master_df['Date'].astype(str)
    
    new_rows_list = []
    
    for date_key, gt_sale in gt_data.items():
        # Mask valid at the current state
        mask_keep = (master_df['postcode'] == pc) & (master_df['Branch Name'] == name_keep)
        row_mask = mask_keep & (master_df['Date'] == date_key)
        
        if row_mask.sum() > 0:
            # Overwrite the total sale with the EXACT TRUE SALE from Excel
            master_df.loc[row_mask, 'Total Sale'] = gt_sale
            updates_made += 1
        else:
            # Missing entirely
            clone_source = master_df[mask_keep].iloc[0].copy()
            clone_source['Date'] = date_key
            clone_source['Total Sale'] = gt_sale
            clone_source['Day_of_Week'] = pd.to_datetime(date_key).day_name()
            new_rows_list.append(clone_source)
            missing_dates_added += 1

    if new_rows_list:
        new_df = pd.DataFrame(new_rows_list)
        master_df = pd.concat([master_df, new_df], ignore_index=True)

    print(f"Overwrote {updates_made} existing rows with accurate Ground Truth sales.")
    print(f"Injected {missing_dates_added} missing dates.")

    # 6. Critical Verification Step
    print("\n--- STEP 6: CRITICAL FINAL VERIFICATION ---")
    verify_ghost = len(master_df[master_df['Branch Name'] == name_drop])
    if verify_ghost == 0:
        print(f"  [SUCCESS] '{name_drop}' completely removed (0 rows remain).")
    else:
        print(f"  [FAILURE] '{name_drop}' still has {verify_ghost} rows.")

    verify_lozells = len(master_df[(master_df['Branch Name'] == name_keep) & (master_df['postcode'] == pc)])
    print(f"  Total '{name_keep}' rows at {pc}: {verify_lozells}")

    # Spot check specifically verified Ground Truth Dates
    # Oct 4, 2024: GT was £1770.84
    # May 31, 2025: GT was £1687.21
    spot_check_1 = master_df[(master_df['Branch Name'] == name_keep) & (master_df['Date'] == '2024-10-04')]
    if not spot_check_1.empty and abs(spot_check_1['Total Sale'].iloc[0] - 1770.84) < 1.0:
        print("  [SUCCESS] Spot Check 1 (2024-10-04): Verified Ground Truth application.")
    else:
        print(f"  [FAILURE] Spot Check 1 (2024-10-04) failed. Found: {spot_check_1['Total Sale'].iloc[0] if not spot_check_1.empty else 'Missing'}")

    spot_check_2 = master_df[(master_df['Branch Name'] == name_keep) & (master_df['Date'] == '2025-05-31')]
    if not spot_check_2.empty and abs(spot_check_2['Total Sale'].iloc[0] - 1687.21) < 1.0:
        print("  [SUCCESS] Spot Check 2 (2025-05-31): Verified Ground Truth overwrite.")
    else:
        print(f"  [FAILURE] Spot Check 2 (2025-05-31) failed. Found: {spot_check_2['Total Sale'].iloc[0] if not spot_check_2.empty else 'Missing'}")

    # 7. Save
    print(f"\nFinal Row Count: {len(master_df)} (Original: {initial_rows})")
    master_df.to_csv(MASTER_CSV, index=False)
    print(f"Successfully saved verified and corrected dataset to {MASTER_CSV}")

if __name__ == "__main__":
    inject_lozells_ground_truth()
