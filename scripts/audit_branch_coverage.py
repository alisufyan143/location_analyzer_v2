import pandas as pd

MASTER_CSV = r'd:\Location-Analyzer-Prediction-\data\processed\v3_master_combined.csv'
REPORT_CSV = r'd:\Location-Analyzer-Prediction-\data\processed\branch_coverage_audit.csv'

def generate_coverage_report():
    print("=== BRANCH DATA COVERAGE AUDIT ===\n")
    
    print("Loading Master Dataset...")
    df = pd.read_csv(MASTER_CSV, low_memory=False)
    
    print("Calculating date ranges and row counts...\n")
    # Group by Branch Name and postcode
    coverage_df = df.groupby(['Branch Name', 'postcode']).agg(
        First_Date=('Date', 'min'),
        Last_Date=('Date', 'max'),
        Number_of_Rows=('Date', 'count')
    ).reset_index()
    
    # Sort by Number of Rows descending or alphabetically by Branch Name
    coverage_df = coverage_df.sort_values(by='Number_of_Rows', ascending=False)
    
    # Print a formatted table to the console
    print(f"{'Branch Name':<40} | {'Postcode':<10} | {'First Date':<12} | {'Last Date':<12} | {'Rows':<8}")
    print("-" * 92)
    
    for _, row in coverage_df.iterrows():
        b_name = str(row['Branch Name'])[:38]
        p_code = str(row['postcode'])
        f_date = str(row['First_Date'])
        l_date = str(row['Last_Date'])
        n_rows = row['Number_of_Rows']
        
        print(f"{b_name:<40} | {p_code:<10} | {f_date:<12} | {l_date:<12} | {n_rows:<8}")

    # Export to CSV for further inspection by the user
    coverage_df.to_csv(REPORT_CSV, index=False)
    
    print(f"\nTotal Unique Branches Found: {len(coverage_df)}")
    print(f"Full report exported to: {REPORT_CSV}")

if __name__ == "__main__":
    generate_coverage_report()
