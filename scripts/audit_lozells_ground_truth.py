import pandas as pd
import os

MASTER_CSV = r'd:\Location-Analyzer-Prediction-\data\processed\v3_master_combined.csv'
AUDIT_FILE = r'D:\Location-Analyzer-Prediction-\Artifacts\lozells_merge_audit.md'
XLS_FILES = [
    r"d:\Location-Analyzer-Prediction-\Dataset\Missing Data\Rios Data\Rio's Piri Piri - Lozells - B19 1HA\2024\Oct.xls",
    r"d:\Location-Analyzer-Prediction-\Dataset\Missing Data\Rios Data\Rio's Piri Piri - Lozells - B19 1HA\2024\Nov.xls",
    r"d:\Location-Analyzer-Prediction-\Dataset\Missing Data\Rios Data\Rio's Piri Piri - Lozells - B19 1HA\2025\Feb.xls",
    r"d:\Location-Analyzer-Prediction-\Dataset\Missing Data\Rios Data\Rio's Piri Piri - Lozells - B19 1HA\2025\Mar.xls",
    r"d:\Location-Analyzer-Prediction-\Dataset\Missing Data\Rios Data\Rio's Piri Piri - Lozells - B19 1HA\2025\Apr.xls",
    r"d:\Location-Analyzer-Prediction-\Dataset\Missing Data\Rios Data\Rio's Piri Piri - Lozells - B19 1HA\2025\May.xls"
]

def generate_strict_audit():
    print("=== PARSING GROUND TRUTH & UPDATING AUDIT ===\n")
    
    gt_data = {}
    
    for file_path in XLS_FILES:
        if not os.path.exists(file_path):
            continue
            
        try:
            # Read without headers since they are missing/corrupted
            df_xls = pd.read_excel(file_path, header=None)
            
            for index, row in df_xls.iterrows():
                date_str_raw = str(row[0])
                if pd.isna(row[0]) or 'Total' in date_str_raw:
                    continue
                    
                # Try to parse date
                try:
                    parsed_date = pd.to_datetime(date_str_raw, errors='coerce')
                    if pd.notna(parsed_date):
                        date_key = parsed_date.strftime('%Y-%m-%d')
                        
                        net_sales = pd.to_numeric(row[1], errors='coerce')
                        vat = pd.to_numeric(row[2], errors='coerce') if len(row) > 2 else 0.0
                        
                        if pd.notna(net_sales):
                            total_sale = net_sales + (vat if pd.notna(vat) else 0.0)
                            gt_data[date_key] = total_sale
                except Exception:
                    pass
        except Exception as e:
            print(f"Error reading {file_path}: {e}")

    print(f"Successfully extracted {len(gt_data)} days of Ground Truth.\n")

    # Load master
    master_df = pd.read_csv(MASTER_CSV, low_memory=False)
    name1 = "rio's piri piri lozells"
    name2 = "rios piri piri birmingham"
    
    master_b19 = master_df[master_df['postcode'] == 'B19 1HA'].copy()
    master_b19['Date'] = master_b19['Date'].astype(str)
    
    dates1 = set(master_b19[master_b19['Branch Name'] == name1]['Date'])
    dates2 = set(master_b19[master_b19['Branch Name'] == name2]['Date'])
    overlapping_dates = sorted(list(dates1.intersection(dates2)))
    
    # Generate exact markdown report
    with open(AUDIT_FILE, 'w', encoding='utf-8') as f:
        f.write(f"# Merge Audit: Lozells (B19 1HA)\n\n")
        f.write(f"Two branch names found for the same postcode, indicating a naming split:\n")
        f.write(f"- Branch A: `{name1}` ({len(dates1)} rows)\n")
        f.write(f"- Branch B: `{name2}` ({len(dates2)} rows)\n\n")
        
        f.write(f"## Data Overlap Summary\n")
        f.write(f"- **Total Overlapping Dates:** {len(overlapping_dates)}\n")
        f.write(f"- **Ground Truth Provided:** True Daily Sales extracted from provided Excel sheets.\n\n")
        
        f.write(f"## Strict Cross-Check Table\n")
        f.write(f"Showing conflicts where sales values differ (or all if under 20):\n\n")
        f.write(f"| Date | Ground_Truth | {name1} Sales | {name2} Sales | Status |\n")
        f.write(f"|---|---|---|---|---|\n")
        
        match_a_count = 0
        match_b_count = 0
        
        for date in overlapping_dates:
            gt_val = gt_data.get(date, None)
            
            row_a = master_b19[(master_b19['Date'] == date) & (master_b19['Branch Name'] == name1)]
            sale_a = row_a['Total Sale'].iloc[0] if not row_a.empty else None
            
            row_b = master_b19[(master_b19['Date'] == date) & (master_b19['Branch Name'] == name2)]
            sale_b = row_b['Total Sale'].iloc[0] if not row_b.empty else None
            
            gt_str = f"£{gt_val:.2f}" if gt_val is not None else "N/A"
            sale_a_str = f"£{sale_a:.2f}" if sale_a is not None else "Missing"
            sale_b_str = f"£{sale_b:.2f}" if sale_b is not None else "Missing"
            
            status = "CONFLICT"
            if gt_val is not None:
                if sale_a is not None and abs(gt_val - sale_a) < 1.0:
                    status = "MATCH A"
                    match_a_count += 1
                elif sale_b is not None and abs(gt_val - sale_b) < 1.0:
                    status = "MATCH B"
                    match_b_count += 1
            
            f.write(f"| {date} | **{gt_str}** | {sale_a_str} | {sale_b_str} | {status} |\n")

    print(f"Audit updated at {AUDIT_FILE}")
    print(f"Ground Truth directly matched Branch A on {match_a_count} dates.")
    print(f"Ground Truth directly matched Branch B on {match_b_count} dates.")
    
    # Also update the non-User directory one to be safe if the user looks at the other path
    try:
        import shutil
        shutil.copy2(AUDIT_FILE, r'd:\Location-Analyzer-Prediction-\Artifacts\lozells_merge_audit.md')
    except Exception:
        pass

if __name__ == "__main__":
    generate_strict_audit()
