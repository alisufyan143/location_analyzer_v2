import pandas as pd

MASTER_CSV = r'd:\Location-Analyzer-Prediction-\data\processed\v3_master_combined.csv'
OUTPUT_CSV = r'd:\Location-Analyzer-Prediction-\data\processed\isolated_demographics_check.csv'

def isolate_single_row_per_postcode():
    print("=== ISOLATING SINGLE ROW PER POSTCODE ===\n")
    df = pd.read_csv(MASTER_CSV, low_memory=False)
    
    targets = [
        "B8 1NJ",
        "HA3 5QH",
        "OX3 9AA",
        "B11 4AT",
        "B4 7DA",
        "B26 3JR",
        "NN1 1RA",
        "B36 8DT"
    ]
    
    # Filter for the target postcodes
    mask = df['postcode'].isin(targets)
    isolated_df = df[mask]
    
    # For NN1 1RA, we only want the 'rio's piri piri goldstreet' version if there are multiple
    # But since we just want *any* row to check demograhpics (which are tied to postcode), dropping duplicates on postcode is sufficient.
    # To be safe, let's sort so modern names come first, then drop duplicates.
    single_rows_df = isolated_df.drop_duplicates(subset=['postcode'], keep='last')
    
    print(f"Extracted {len(single_rows_df)} rows (Expected 8).")
    
    # Select columns that are actually relevant for a demographics check to make the CSV clean
    # or just keep all of them. The user said "isolate them into separate CSV"
    
    print("\n--- Extracted Data Preview (Population) ---")
    preview = single_rows_df[['Branch Name', 'postcode', 'population', 'households', 'Distance_to_Nearest_Station']]
    print(preview.to_string(index=False))
    
    single_rows_df.to_csv(OUTPUT_CSV, index=False)
    print(f"\nSaved single-row extracts to: {OUTPUT_CSV}")

if __name__ == "__main__":
    isolate_single_row_per_postcode()
