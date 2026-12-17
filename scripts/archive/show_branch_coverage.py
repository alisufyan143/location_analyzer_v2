import pandas as pd

MASTER_CSV = r'd:\Location-Analyzer-Prediction-\data\processed\v3_master_combined.csv'

def show_coverage():
    print("Loading Master Dataset...\n")
    df = pd.read_csv(MASTER_CSV, low_memory=False)
    
    # Calculate coverage
    coverage = df.groupby('Branch Name').agg(
        Start_Date=('Date', 'min'),
        End_Date=('Date', 'max'),
        Number_of_Rows=('Date', 'count')
    ).reset_index()
    
    # Sort
    coverage = coverage.sort_values(by='Number_of_Rows', ascending=False)
    
    # Print formatted table
    print(f"{'Branch Name':<45} | {'Start Date':<12} | {'End Date':<12} | {'Number of Rows'}")
    print("-" * 90)
    
    for _, row in coverage.iterrows():
        b_name = str(row['Branch Name'])[:45]
        s_date = str(row['Start_Date'])
        e_date = str(row['End_Date'])
        n_rows = row['Number_of_Rows']
        
        print(f"{b_name:<45} | {s_date:<12} | {e_date:<12} | {n_rows}")

    # Export to CSV
    csv_path = r'd:\Location-Analyzer-Prediction-\data\processed\branch_coverage_audit.csv'
    coverage.to_csv(csv_path, index=False)
    print(f"\nCoverage report saved to: {csv_path}")

if __name__ == "__main__":
    show_coverage()
