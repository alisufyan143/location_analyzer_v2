import pandas as pd
import os

MASTER_CSV = r'd:\Location-Analyzer-Prediction-\data\processed\v3_master_combined.csv'
XLS_FILES = [
    r"d:\Location-Analyzer-Prediction-\Dataset\Missing Data\Rios Data\Rio's Piri Piri - Lozells - B19 1HA\2024\Oct.xls",
    r"d:\Location-Analyzer-Prediction-\Dataset\Missing Data\Rios Data\Rio's Piri Piri - Lozells - B19 1HA\2024\Nov.xls",
    r"d:\Location-Analyzer-Prediction-\Dataset\Missing Data\Rios Data\Rio's Piri Piri - Lozells - B19 1HA\2025\Feb.xls",
    r"d:\Location-Analyzer-Prediction-\Dataset\Missing Data\Rios Data\Rio's Piri Piri - Lozells - B19 1HA\2025\Mar.xls",
    r"d:\Location-Analyzer-Prediction-\Dataset\Missing Data\Rios Data\Rio's Piri Piri - Lozells - B19 1HA\2025\Apr.xls",
    r"d:\Location-Analyzer-Prediction-\Dataset\Missing Data\Rios Data\Rio's Piri Piri - Lozells - B19 1HA\2025\May.xls"
]

def cross_verify_ground_truth():
    print("=== STRICT CROSS-VERIFICATION: MASTER VS GROUND TRUTH ===\n")
    
    # Extract Ground Truth
    gt_data = {}
    for file_path in XLS_FILES:
        if not os.path.exists(file_path): continue
        try:
            df_xls = pd.read_excel(file_path, header=None)
            for _, row in df_xls.iterrows():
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
        except Exception: pass

    # Load Master
    master_df = pd.read_csv(MASTER_CSV, low_memory=False)
    name_keep = "rio's piri piri lozells"
    pc = "B19 1HA"
    master_b19 = master_df[(master_df['postcode'] == pc) & (master_df['Branch Name'] == name_keep)].copy()
    master_b19['Date'] = master_b19['Date'].astype(str)
    
    perfect_matches = 0
    mismatches = 0
    
    print(f"{'Date':<15} | {'Ground Truth':<15} | {'Master Dataset':<15} | {'Status'}")
    print("-" * 65)
    
    for date_key, gt_sale in sorted(gt_data.items()):
        row = master_b19[master_b19['Date'] == date_key]
        if row.empty:
            master_sale = "Missing"
            status = "MISMATCH"
            mismatches += 1
        else:
            master_sale = row['Total Sale'].iloc[0]
            if abs(master_sale - gt_sale) < 0.01:
                master_sale = f"£{master_sale:.2f}"
                status = "PERFECT MATCH"
                perfect_matches += 1
            else:
                master_sale = f"£{master_sale:.2f}"
                status = "MISMATCH"
                mismatches += 1
                
        # Print a subset to avoid overwhelming the log, but print all mismatches
        if status == "MISMATCH" or perfect_matches <= 10 or perfect_matches >= len(gt_data) - 5:
             print(f"{date_key:<15} | £{gt_sale:<14.2f} | {master_sale:<15} | {status}")
        elif perfect_matches == 11:
             print(f"... (Printing suppressed for {len(gt_data) - 16} perfect matches) ...")

    print(f"\nVerification Results:")
    print(f"Total Ground Truth Days Checked: {len(gt_data)}")
    print(f"Perfect Matches in Master Dataset: {perfect_matches}")
    print(f"Mismatches / Errors: {mismatches}")
    
    if mismatches == 0:
        print("\n[SUCCESS] The master dataset is 100% aligned with the verified Ground Truth.")
    else:
        print("\n[FAILURE] The master dataset contains discrepancies.")

if __name__ == "__main__":
    cross_verify_ground_truth()
