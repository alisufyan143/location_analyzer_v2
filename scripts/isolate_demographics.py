import pandas as pd
import os

MASTER_CSV = r'd:\Location-Analyzer-Prediction-\data\processed\v3_master_combined.csv'
OUTPUT_CSV = r'd:\Location-Analyzer-Prediction-\data\processed\isolated_merged_branches.csv'

def isolate_branches():
    print("=== ISOLATING MERGED BRANCHES FOR DEMOGRAPHICS CHECK ===\n")
    df = pd.read_csv(MASTER_CSV, low_memory=False)
    
    targets = [
        {"postcode": "B8 1NJ"},
        {"postcode": "HA3 5QH"},
        {"postcode": "OX3 9AA"},
        {"postcode": "B11 4AT"},
        {"postcode": "B4 7DA"},
        {"postcode": "B26 3JR"},
        {"postcode": "NN1 1RA", "Branch Name": "rio's piri piri goldstreet"},
        {"postcode": "B36 8DT"}
    ]
    
    # Build a mask
    mask = pd.Series(False, index=df.index)
    for target in targets:
        target_mask = df['postcode'] == target['postcode']
        if 'Branch Name' in target:
            target_mask = target_mask & (df['Branch Name'] == target['Branch Name'])
        mask = mask | target_mask
        
    isolated_df = df[mask]
    print(f"Isolated {len(isolated_df)} total rows matching the target postcodes/branches.")
    
    # Show unique branches captured and their current population to see if it's missing/weird
    demo_summary = isolated_df.groupby(['postcode', 'Branch Name'])['population'].first().reset_index()
    print("\n--- Current Demographics Snippet (Population) ---")
    print(demo_summary.to_string(index=False))
    
    isolated_df.to_csv(OUTPUT_CSV, index=False)
    print(f"\nSaved isolated rows to: {OUTPUT_CSV}")

if __name__ == "__main__":
    isolate_branches()
