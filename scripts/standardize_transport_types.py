import pandas as pd
import shutil
import os

MASTER_CSV = r'd:\Location-Analyzer-Prediction-\data\processed\v3_master_combined.csv'
BACKUP_CSV = r'd:\Location-Analyzer-Prediction-\data\processed\v3_master_combined_pre_transport_standardization.csv'

def standardize_transport():
    print("=== TASK 8.6: TRANSPORT TYPE STANDARDIZATION ===\n")
    
    if not os.path.exists(MASTER_CSV):
        print(f"Error: {MASTER_CSV} not found.")
        return

    # 1. Backup
    print("Step 1: Backup...")
    shutil.copy2(MASTER_CSV, BACKUP_CSV)
    print(f"  Backup created: {BACKUP_CSV}")

    # 2. Load
    print("Step 2: Loading Master Dataset...")
    df = pd.read_csv(MASTER_CSV, low_memory=False)
    
    # Capture counts before
    print("Counts before standardization:")
    print(df['Nearest_Station_Type'].value_counts())

    # 3. Standardize
    print("\nStep 3: Applying mappings...")
    mapping = {
        'Tram Station': 'Underground Station',
        'Train': 'Train Station',
        'Underground': 'Underground Station'
    }
    
    # We use replace for exact matches
    df['Nearest_Station_Type'] = df['Nearest_Station_Type'].replace(mapping)
    
    # 4. Save
    print("Step 4: Saving updated Master Dataset...")
    df.to_csv(MASTER_CSV, index=False)
    
    # 5. Strict Verification
    print("\nStep 5: Strict Verification...")
    counts_after = df['Nearest_Station_Type'].value_counts()
    print("Counts after standardization:")
    print(counts_after)
    
    # Assertions
    forbidden = ['Tram Station', 'Train', 'Underground']
    found_forbidden = [f for f in forbidden if f in counts_after.index]
    
    if not found_forbidden:
        print("\n[SUCCESS] All targeted transport types standardized.")
    else:
        print(f"\n[ERROR] Forbidden types still exist: {found_forbidden}")

if __name__ == "__main__":
    standardize_transport()
