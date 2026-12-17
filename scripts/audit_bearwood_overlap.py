import pandas as pd
import os

MASTER_CSV = r'd:\Location-Analyzer-Prediction-\data\processed\v3_master_combined.csv'
AUDIT_FILE = r'D:\Location-Analyzer-Prediction-\Artifacts\bearwood_merge_audit.md'

def generate_bearwood_audit():
    print("=== BEARWOOD MERGE AUDIT (B66 4BL vs B66 4BW) ===\n")
    
    if not os.path.exists(MASTER_CSV):
        print(f"Error: Master CSV not found at {MASTER_CSV}")
        return

    df = pd.read_csv(MASTER_CSV, low_memory=False)
    
    branch_name = "rio's piri piri bearwood"
    pc_correct = "B66 4BL"
    pc_wrong = "B66 4BW"
    
    df_correct = df[(df['Branch Name'] == branch_name) & (df['postcode'] == pc_correct)].copy()
    df_wrong = df[(df['Branch Name'] == branch_name) & (df['postcode'] == pc_wrong)].copy()
    
    df_correct['Date'] = df_correct['Date'].astype(str)
    df_wrong['Date'] = df_wrong['Date'].astype(str)
    
    print(f"Rows for '{pc_correct}': {len(df_correct)}")
    print(f"Rows for '{pc_wrong}': {len(df_wrong)}\n")
    
    dates_correct = set(df_correct['Date'])
    dates_wrong = set(df_wrong['Date'])
    
    overlapping_dates = sorted(list(dates_correct.intersection(dates_wrong)))
    exclusive_to_correct = sorted(list(dates_correct - dates_wrong))
    exclusive_to_wrong = sorted(list(dates_wrong - dates_correct))
    
    print(f"Overlapping Dates Found: {len(overlapping_dates)}")
    
    overlap_comparison = []
    matches = 0
    conflicts = 0
    
    for date in overlapping_dates:
        row_c = df_correct[df_correct['Date'] == date].iloc[0]
        row_w = df_wrong[df_wrong['Date'] == date].iloc[0]
        
        sale_c = row_c['Total Sale']
        sale_w = row_w['Total Sale']
        
        # Check for numeric match with tolerance
        is_match = abs(sale_c - sale_w) < 0.01
        
        status = "MATCH" if is_match else "CONFLICT"
        if is_match:
            matches += 1
        else:
            conflicts += 1
            
        if not is_match or len(overlapping_dates) <= 20:
            overlap_comparison.append(f"| {date} | £{sale_c:.2f} | £{sale_w:.2f} | {status} |")
            
    # Write Audit Report
    with open(AUDIT_FILE, 'w', encoding='utf-8') as f:
        f.write(f"# Merge Audit: Rio's Piri Piri Bearwood (B66 4BL vs B66 4BW)\n\n")
        f.write(f"This report compares the data for the Bearwood branch across two postcodes.\n")
        f.write(f"- **Correct Postcode:** `{pc_correct}` ({len(df_correct)} rows)\n")
        f.write(f"- **Incorrect Postcode:** `{pc_wrong}` ({len(df_wrong)} rows)\n\n")
        
        f.write(f"## Overlap Summary\n")
        f.write(f"- **Total Overlapping Dates:** {len(overlapping_dates)}\n")
        f.write(f"- **Identical Sales Matches:** {matches}\n")
        f.write(f"- **Conflicting Sales Values:** {conflicts}\n\n")
        
        if exclusive_to_correct:
            f.write(f"- **Dates exclusive to {pc_correct}:** {len(exclusive_to_correct)} (e.g., {exclusive_to_correct[0]} to {exclusive_to_correct[-1]})\n")
        if exclusive_to_wrong:
            f.write(f"- **Dates exclusive to {pc_wrong}:** {len(exclusive_to_wrong)} (e.g., {exclusive_to_wrong[0]} to {exclusive_to_wrong[-1]})\n")
            
        if overlapping_dates:
            f.write(f"\n## Data Comparison (Sample/Conflicts)\n")
            f.write(f"| Date | {pc_correct} Sales | {pc_wrong} Sales | Status |\n")
            f.write(f"|---|---|---|---|\n")
            if not overlap_comparison:
                f.write("| ALL | MATCH | MATCH | SUCCESS |\n")
            else:
                for line in overlap_comparison[:50]: # Show up to 50
                    f.write(line + "\n")
                if len(overlap_comparison) > 50:
                    f.write(f"| ... | ... | ... | ... |\n")
                    
        f.write(f"\n## Conclusion & Recommendation\n")
        if conflicts == 0 and len(exclusive_to_wrong) == 0:
            f.write(f"**Safe Delete:** All rows in `{pc_wrong}` are identical duplicates of `{pc_correct}`. We can safely drop all `{pc_wrong}` rows.\n")
        elif conflicts == 0 and len(exclusive_to_wrong) > 0:
            f.write(f"**Safe Merge:** Data matches where it overlaps. We should update `{pc_wrong}` rows to `{pc_correct}` and keep the exclusive dates.\n")
        else:
            f.write(f"**CRITICAL CONFLICT:** There are {conflicts} dates where sales values differ. We need ground truth or a logical tie-break rule (e.g., keeping the highest value or the one from the correct postcode).\n")

    print(f"\nAudit complete. Report saved to: {AUDIT_FILE}")

if __name__ == "__main__":
    generate_bearwood_audit()
