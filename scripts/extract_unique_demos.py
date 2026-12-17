import pandas as pd

MASTER_CSV = r'd:\Location-Analyzer-Prediction-\data\processed\v3_master_combined.csv'
OUTPUT_CSV = r'd:\Location-Analyzer-Prediction-\data\processed\unique_branches_demographics.csv'

def extract_unique_demographics():
    print("=== EXTRACTING ALL COLUMNS FOR UNIQUE BRANCHES ===\n")
    df = pd.read_csv(MASTER_CSV, low_memory=False)
    
    # Columns to exclude (the ones that change day-by-day)
    exclude_cols = ['Date', 'Day_of_Week', 'Total Sale', 'Total_Sale_Normalized', 
                    'is_payday_window', 'is_NYE', 'is_NYD', 'is_Christmas', 
                    'is_weekend', 'is_month_start', 'is_covid_lockdown', 
                    'is_logistics_strike', 'is_delivery_crackdown']
    
    # Keep everything else
    target_columns = [c for c in df.columns if c not in exclude_cols]
    
    # Extract unique combinations based on Branch Name and postcode
    unique_branches = df[target_columns].drop_duplicates(subset=['Branch Name', 'postcode'])
    
    # Sort for readability
    if 'Branch Name' in unique_branches.columns:
        unique_branches = unique_branches.sort_values(by='Branch Name', na_position='last')
        
    unique_branches.to_csv(OUTPUT_CSV, index=False)
    
    print(f"Extracted {len(unique_branches)} unique branches.")
    print(f"Total Columns Exported: {len(target_columns)}")
    print(f"Excluded Columns: {exclude_cols}")
    print(f"Saved to: {OUTPUT_CSV}")

if __name__ == "__main__":
    extract_unique_demographics()
