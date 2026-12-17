import pandas as pd

MASTER_CSV = r'd:\Location-Analyzer-Prediction-\data\processed\v3_master_combined.csv'
AUDIT_FILE = r'D:\Location-Analyzer-Prediction-\Artifacts\lozells_merge_audit.md'

def generate_lozells_audit():
    print("=== LOZELLS MERGE AUDIT ===\n")
    df = pd.read_csv(MASTER_CSV, low_memory=False)
    
    name1 = "rio's piri piri lozells"
    name2 = "rios piri piri birmingham"
    
    df1 = df[df['Branch Name'] == name1].copy()
    df2 = df[df['Branch Name'] == name2].copy()
    
    # Ensure dates are strings for clean comparison
    df1['Date'] = df1['Date'].astype(str)
    df2['Date'] = df2['Date'].astype(str)
    
    print(f"Total Rows for '{name1}': {len(df1)}")
    print(f"Total Rows for '{name2}': {len(df2)}\n")
    
    # Find overlaps
    dates1 = set(df1['Date'])
    dates2 = set(df2['Date'])
    
    overlapping_dates = sorted(list(dates1.intersection(dates2)))
    exclusive_to_1 = sorted(list(dates1 - set(overlapping_dates)))
    exclusive_to_2 = sorted(list(dates2 - set(overlapping_dates)))
    
    print(f"Overlapping Dates Found: {len(overlapping_dates)}")
    
    # Compare overlapping data
    overlap_comparison = []
    identical_sales_count = 0
    conflicting_sales_count = 0
    
    if overlapping_dates:
        for date in overlapping_dates:
            sale1 = df1[df1['Date'] == date]['Total Sale'].iloc[0]
            sale2 = df2[df2['Date'] == date]['Total Sale'].iloc[0]
            
            match = "MATCH" if sale1 == sale2 else "CONFLICT"
            if match == "MATCH":
                identical_sales_count += 1
            else:
                conflicting_sales_count += 1
                
            overlap_comparison.append(f"| {date} | £{sale1:.2f} | £{sale2:.2f} | {match} |")
            
    # Write to Audit file
    with open(AUDIT_FILE, 'w', encoding='utf-8') as f:
        f.write(f"# Merge Audit: Lozells (B19 1HA)\n\n")
        f.write(f"Two branch names found for the same postcode, indicating a naming split:\n")
        f.write(f"- Branch A: `{name1}` ({len(df1)} rows)\n")
        f.write(f"- Branch B: `{name2}` ({len(df2)} rows)\n\n")
        
        f.write(f"## Data Overlap Summary\n")
        f.write(f"- **Total Overlapping Dates:** {len(overlapping_dates)}\n")
        f.write(f"- **Identical Sales overlap:** {identical_sales_count}\n")
        f.write(f"- **Conflicting Sales overlap:** {conflicting_sales_count}\n\n")
        
        if exclusive_to_1:
            f.write(f"- **Dates exclusive to Branch A:** {len(exclusive_to_1)} (e.g. {exclusive_to_1[0]} to {exclusive_to_1[-1]})\n")
        if exclusive_to_2:
            f.write(f"- **Dates exclusive to Branch B:** {len(exclusive_to_2)} (e.g. {exclusive_to_2[0]} to {exclusive_to_2[-1]})\n")
            
        if overlapping_dates:
            f.write(f"\n## Exact Conflicting Dates (Subset)\n")
            f.write(f"Showing conflicts where sales values differ (or all if under 20):\n\n")
            f.write(f"| Date | {name1} Sales | {name2} Sales | Status |\n")
            f.write(f"|---|---|---|---|\n")
            
            written_conflicts = 0
            for line in overlap_comparison:
                if "CONFLICT" in line or len(overlapping_dates) <= 20:
                    f.write(line + "\n")
                    written_conflicts += 1
                    
            if written_conflicts == 0 and len(overlapping_dates) > 20:
                f.write("> *All overlapping dates have perfectly matching sales data.*\n")

    print(f"\nAudit complete. Artifact saved to {AUDIT_FILE}")

if __name__ == "__main__":
    generate_lozells_audit()
