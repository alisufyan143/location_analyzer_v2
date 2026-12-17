import pandas as pd
import numpy as np

MASTER_CSV = r'd:\Location-Analyzer-Prediction-\data\processed\v3_master_combined.csv'

def run_reliability_audit():
    print("=== DATA RELIABILITY AUDIT: IDENTIFYING CANDIDATES FOR is_data_reliable=0 ===\n")
    
    df = pd.read_csv(MASTER_CSV, low_memory=False)
    df['Date'] = pd.to_datetime(df['Date'])
    
    # Define critical demographic columns
    demo_cols = ['population', 'households', 'avg_household_income', 'Transport_Accessibility_Score']
    
    # Group by Branch and Postcode
    stats = df.groupby(['Branch Name', 'postcode']).agg(
        Total_Rows=('Date', 'count'),
        Zero_Sales=('Total Sale', lambda x: (x == 0).sum()),
        Mean_Sale=('Total Sale', 'mean'),
        Std_Sale=('Total Sale', 'std'),
        Total_NaN_Sales=('Total Sale', lambda x: x.isna().sum()),
        Min_Date=('Date', 'min'),
        Max_Date=('Date', 'max'),
        Missing_Demo=('population', lambda x: x.isna().sum())
    ).reset_index()

    stats['Zero_Freq_%'] = (stats['Zero_Sales'] / stats['Total_Rows'] * 100).round(2)
    stats['CV'] = (stats['Std_Sale'] / stats['Mean_Sale']).round(3)
    
    print(f"Total Branches Audited: {len(stats)}\n")

    # --- CRITERIA 1: High Zero Frequency (> 20%) ---
    print("CRITERIA 1: High Zero Frequency (> 20%)")
    c1 = stats[stats['Zero_Freq_%'] > 20]
    if not c1.empty:
        print(c1[['Branch Name', 'postcode', 'Total_Rows', 'Zero_Freq_%']])
    else:
        print("  None found.")
    print("-" * 30)

    # --- CRITERIA 2: Low Data Density (< 21 days) ---
    print("CRITERIA 2: Low Data Density (< 21 days)")
    c2 = stats[stats['Total_Rows'] < 21]
    if not c2.empty:
        print(c2[['Branch Name', 'postcode', 'Total_Rows', 'Min_Date', 'Max_Date']])
    else:
        print("  None found.")
    print("-" * 30)

    # --- CRITERIA 3: Missing Critical Demographics ---
    print("CRITERIA 3: Missing Critical Demographics")
    # Check if any row in the branch has NaN in demo_cols
    bad_demo = []
    for idx, row in stats.iterrows():
        branch_df = df[(df['Branch Name'] == row['Branch Name']) & (df['postcode'] == row['postcode'])]
        if branch_df[demo_cols].isna().any().any():
            bad_demo.append({
                'Branch': row['Branch Name'],
                'PC': row['postcode'],
                'Missing': branch_df[demo_cols].isna().sum().to_dict()
            })
    
    if bad_demo:
        for item in bad_demo[:10]: # Limit print
            print(f"  {item['Branch']} ({item['PC']}) -> {item['Missing']}")
        if len(bad_demo) > 10: print(f"  ... and {len(bad_demo)-10} more.")
    else:
        print("  None found.")
    print("-" * 30)

    # --- CRITERIA 4: Extreme Variance (CV > 1.5) ---
    print("CRITERIA 4: Extreme Variance (CV > 1.5)")
    c4 = stats[stats['CV'] > 1.5]
    if not c4.empty:
        print(c4[['Branch Name', 'postcode', 'CV', 'Mean_Sale']])
    else:
        print("  None found.")
    print("-" * 30)

    # --- CURRENT UNRELIABLE CHECK ---
    print("\nCURRENTLY TAGGED AS UNRELIABLE (is_data_reliable=0):")
    if 'is_data_reliable' in df.columns:
        tagged = df[df['is_data_reliable'] == 0].groupby(['Branch Name', 'postcode']).size().reset_index(name='Rows')
        print(tagged)
    else:
        print("  Column 'is_data_reliable' does not exist yet.")

if __name__ == "__main__":
    run_reliability_audit()
