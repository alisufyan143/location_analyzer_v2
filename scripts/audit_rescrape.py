import pandas as pd

RESCRAPE_CSV = r'd:\Location-Analyzer-Prediction-\data\processed\bloated_demographics_rescrape.csv'
MASTER_CSV = r'd:\Location-Analyzer-Prediction-\data\processed\v3_master_combined.csv'

def compile_rescrape_audit():
    print("=== HYPER-LOCAL DEMOGRAPHICS AUDIT ===\n")
    
    new_df = pd.read_csv(RESCRAPE_CSV)
    
    total = len(new_df)
    failed = new_df[new_df['population'].isna() | (new_df['population'] == 0)]
    success = new_df[new_df['population'] > 0]
    
    print(f"Total Scraped: {total}")
    print(f"Successful Hyper-Local Pulls: {len(success)}")
    print(f"Failed/Missing (Likely Scottish Data Zones): {len(failed)}")
    
    if len(failed) > 0:
        print("\nFailed Postcodes:")
        for pc in failed['postcode']:
            print(f"  - {pc}")
            
    # Quick Before/After comparison from the Master
    print("\n--- SAMPLE BEFORE / AFTER (Population) ---")
    master_df = pd.read_csv(MASTER_CSV, low_memory=False)
    
    # Just show a few successful ones
    sample_success = success.head(10)
    
    for _, row in sample_success.iterrows():
        pc = row['postcode']
        old_pop = master_df[master_df['postcode'] == pc]['population'].iloc[0]
        new_pop = row['population']
        print(f"[{pc}] Population Update: {old_pop}  ->  {new_pop}")
        
    print(f"\nAverage OA Population for Successfully Scraped: {success['population'].mean():.1f}")
    
if __name__ == "__main__":
    compile_rescrape_audit()
