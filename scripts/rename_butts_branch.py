import pandas as pd
import os

MASTER_CSV = r'd:\Location-Analyzer-Prediction-\data\processed\v3_master_combined.csv'
TARGET_OLD = "Rio's Piri Piri Coventry (The Butts)"
TARGET_NEW = "rio's piri piri coventry (the butts)"

def rename_branch():
    print(f"=== RENAMING BRANCH: '{TARGET_OLD}' -> '{TARGET_NEW}' ===")
    
    if not os.path.exists(MASTER_CSV):
        print(f"Error: {MASTER_CSV} not found.")
        return
        
    df = pd.read_csv(MASTER_CSV, low_memory=False)
    
    mask = df['Branch Name'] == TARGET_OLD
    count = mask.sum()
    
    if count == 0:
        print("No rows found with the old name. Checking if already renamed...")
        if (df['Branch Name'] == TARGET_NEW).any():
            print(f"Branch already exists as '{TARGET_NEW}'.")
        else:
            print("Target branch name not found in dataset.")
        return

    print(f"Found {count} rows. Renaming...")
    df.loc[mask, 'Branch Name'] = TARGET_NEW
    
    df.to_csv(MASTER_CSV, index=False)
    print("Update successful.")
    
    # Verify
    verify_count = (df['Branch Name'] == TARGET_NEW).sum()
    print(f"Verification: Found {verify_count} rows with new name.")

if __name__ == "__main__":
    rename_branch()
