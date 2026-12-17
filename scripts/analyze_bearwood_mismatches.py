import pandas as pd
import os

MASTER_CSV = r'd:\Location-Analyzer-Prediction-\data\processed\v3_master_combined.csv'

def find_mismatch_columns():
    df = pd.read_csv(MASTER_CSV, low_memory=False)
    branch_name = "rio's piri piri bearwood"
    pc_correct = "B66 4BL"
    pc_wrong = "B66 4BW"
    
    df_c = df[(df['Branch Name'] == branch_name) & (df['postcode'] == pc_correct)].copy()
    df_w = df[(df['Branch Name'] == branch_name) & (df['postcode'] == pc_wrong)].copy()
    
    overlap_dates = sorted(list(set(df_c['Date']).intersection(set(df_w['Date']))))
    
    df_c = df_c[df_c['Date'].isin(overlap_dates)].sort_values(by='Date').reset_index(drop=True)
    df_w = df_w[df_w['Date'].isin(overlap_dates)].sort_values(by='Date').reset_index(drop=True)
    
    cols = [c for c in df.columns if c != 'postcode']
    mismatch_counts = {}
    
    for col in cols:
        vals_c = df_c[col]
        vals_w = df_w[col]
        
        # Count differences
        diff = (vals_c != vals_w).sum()
        if diff > 0:
            mismatch_counts[col] = diff
            
    print("\n--- COLUMN MISMATCH SUMMARY (Out of 1081 rows) ---")
    for col, count in sorted(mismatch_counts.items(), key=lambda x: x[1], reverse=True):
        print(f"{col:<30}: {count} mismatches")
        sample_c = df_c[col].iloc[0]
        sample_w = df_w[col].iloc[0]
        print(f"  Example: {pc_correct} value: {sample_c} | {pc_wrong} value: {sample_w}")

if __name__ == "__main__":
    find_mismatch_columns()
