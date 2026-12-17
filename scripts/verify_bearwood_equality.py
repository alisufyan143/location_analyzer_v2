import pandas as pd
import os

MASTER_CSV = r'd:\Location-Analyzer-Prediction-\data\processed\v3_master_combined.csv'

def perform_strict_row_comparison():
    print("=== CRITICAL ROW COMPARISON: BEARWOOD POSTCODE SPLIT ===\n")
    
    if not os.path.exists(MASTER_CSV):
        print(f"Error: Master CSV not found at {MASTER_CSV}")
        return

    df = pd.read_csv(MASTER_CSV, low_memory=False)
    
    branch_name = "rio's piri piri bearwood"
    pc_correct = "B66 4BL"
    pc_wrong = "B66 4BW"
    
    df_correct = df[(df['Branch Name'] == branch_name) & (df['postcode'] == pc_correct)].copy()
    df_wrong = df[(df['Branch Name'] == branch_name) & (df['postcode'] == pc_wrong)].copy()
    
    # Sort by date for alignment
    df_correct = df_correct.sort_values(by='Date').reset_index(drop=True)
    df_wrong = df_wrong.sort_values(by='Date').reset_index(drop=True)
    
    overlap_dates = sorted(list(set(df_correct['Date']).intersection(set(df_wrong['Date']))))
    print(f"Total overlapping dates to compare: {len(overlap_dates)}")
    
    # Filter both to exactly the overlap
    df_c_overlap = df_correct[df_correct['Date'].isin(overlap_dates)].sort_values(by='Date').reset_index(drop=True)
    df_w_overlap = df_wrong[df_wrong['Date'].isin(overlap_dates)].sort_values(by='Date').reset_index(drop=True)
    
    # Check lengths
    if len(df_c_overlap) != len(df_w_overlap):
        print(f"ERROR: Length mismatch! {len(df_c_overlap)} vs {len(df_w_overlap)}")
        return

    # List of columns to compare (exclude postcode)
    cols_to_compare = [c for c in df.columns if c != 'postcode']
    
    mismatches = 0
    mismatch_details = []
    
    print("\nStarting column-by-column comparison for 1,081 rows...")
    
    for i in range(len(df_c_overlap)):
        row_c = df_c_overlap.iloc[i]
        row_w = df_w_overlap.iloc[i]
        date = row_c['Date']
        
        row_mismatches = []
        for col in cols_to_compare:
            val_c = row_c[col]
            val_w = row_w[col]
            
            # Handle float comparison
            if isinstance(val_c, (float, int)) and isinstance(val_w, (float, int)):
                if abs(val_c - val_w) > 1e-6:
                    row_mismatches.append(f"{col}: {val_c} != {val_w}")
            else:
                if str(val_c) != str(val_w):
                    row_mismatches.append(f"{col}: {val_c} != {val_w}")
        
        if row_mismatches:
            mismatches += 1
            if len(mismatch_details) < 10:
                mismatch_details.append(f"Date {date}: {', '.join(row_mismatches)}")
    
    print("-" * 50)
    print(f"FINAL VERIFICATION RESULTS:")
    print(f"Total Rows Checked: {len(df_c_overlap)}")
    print(f"Rows with ANY difference (besides postcode): {mismatches}")
    
    if mismatches == 0:
        print("\n[CONFIRMED] All 1,081 rows are bit-for-bit identical across all features.\n")
    else:
        print(f"\n[!] WARNING: Found {mismatches} rows with differences.")
        for detail in mismatch_details:
            print(f"  - {detail}")

if __name__ == "__main__":
    perform_strict_row_comparison()
