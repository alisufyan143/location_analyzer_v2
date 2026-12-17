import pandas as pd
import numpy as np

MASTER_CSV = r'd:\Location-Analyzer-Prediction-\data\processed\v3_master_combined.csv'
NEW_DEMO_CSV = r'd:\Location-Analyzer-Prediction-\data\processed\isolated_demographics_check.csv'

def compile_audit():
    print("=== DEMOGRAPHICS INGESTION AUDIT: FLAGGED BRANCHES ===\n")
    
    master_df = pd.read_csv(MASTER_CSV, low_memory=False)
    new_df = pd.read_csv(NEW_DEMO_CSV)
    
    # Identify the columns we are updating
    # (Exclude identifiers like Date, Total Sale, etc., to focus purely on demographics)
    demo_cols = ['population', 'households', 'avg_household_income', 
                 'unemployment_rate', 'working', 'unemployed', 'ab', 'c1_c2', 'de', 
                 'white', 'non-white']
    
    # Filter columns that actually exist in the fresh data and master
    update_cols = [c for c in demo_cols if c in new_df.columns and c in master_df.columns]
    
    print(f"Columns ready for structural update: {update_cols}\n")
    
    total_rows_affected = 0
    
    for _, fresh_row in new_df.iterrows():
        pc = fresh_row['postcode']
        # Also match by Branch Name if it's there, but postcode is the primary index for demos
        branch = fresh_row.get('Branch Name', None)
        
        mask = (master_df['postcode'] == pc)
        if pd.notna(branch) and branch != '':
            # Only restrict by branch if specifically specified in new file
            # But demographics usually apply to the whole postcode. We'll stick to postcode to ensure all variants get updated.
            pass
            
        target_rows = master_df[mask]
        num_rows = len(target_rows)
        total_rows_affected += num_rows
        
        print(f"[{pc}] Rows to Update: {num_rows}")
        
        if num_rows > 0:
            # Show a before/after for a key metric like population or income
            old_pop = target_rows['population'].iloc[0]
            new_pop = fresh_row['population']
            old_inc = target_rows['avg_household_income'].iloc[0]
            new_inc = fresh_row['avg_household_income']
            
            print(f"  - Population Change : {old_pop}  ->  {new_pop}")
            print(f"  - Avg Income Change : £{old_inc}  ->  £{new_inc}")
        else:
            print("  - WARNING: No matching rows found in master dataset.")
            
    print(f"\nTotal Dataset Rows Impacted: {total_rows_affected}")

if __name__ == "__main__":
    compile_audit()
