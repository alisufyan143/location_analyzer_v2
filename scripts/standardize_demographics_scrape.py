import sys
import time
import os
import pandas as pd

# Add src to path so we can import project modules natively
sys.path.append(r'd:\Location-Analyzer-Prediction-\src')

from location_analyzer.scrapers.crystalroof import CrystalRoofScraper
from location_analyzer.scrapers.streetcheck import DemographicsScraper

UNIQUE_CSV = r'd:\Location-Analyzer-Prediction-\data\processed\unique_branches_demographics.csv'
OUTPUT_CSV = r'd:\Location-Analyzer-Prediction-\data\processed\bloated_demographics_rescrape.csv'

# Map scraper keys exactly like we did before
COLUMN_MAP = {
    'non_white': 'non-white',
    'avg_household_income': 'avg_household_income',
    'population': 'population',
    'households': 'households',
    'unemployment_rate': 'unemployment_rate',
    'working': 'working',
    'unemployed': 'unemployed',
    'ab': 'ab',
    'c1_c2': 'c1_c2',
    'de': 'de',
    'white': 'white',
}

def standardize_granularity_scrape():
    print("=== HYPER-LOCAL DEMOGRAPHICS STANDARDIZATION ===\n")
    
    # 1. Load the unique branches and filter for bloated populations (> 4000)
    df = pd.read_csv(UNIQUE_CSV)
    bloated_df = df[df['population'] > 4000].copy()
    
    # Get unique postcodes to scrape
    target_postcodes = bloated_df['postcode'].unique().tolist()
    
    print(f"Detected {len(target_postcodes)} postcodes tracking bloated Ward/City-level demographics.")
    print("Beginning re-scrape at the Output Area (OA) level to standardize granularity...\n")
    
    # Load existing progress if we crashed and restarted
    scraped_data_list = []
    completed_postcodes = set()
    
    if os.path.exists(OUTPUT_CSV):
        existing_df = pd.read_csv(OUTPUT_CSV)
        scraped_data_list = existing_df.to_dict('records')
        completed_postcodes = set(existing_df['postcode'].unique())
        print(f"Resuming from existing progress. {len(completed_postcodes)} already completed.")
        
    postcodes_to_process = [pc for pc in target_postcodes if pc not in completed_postcodes]
    print(f"Remaining postcodes to process: {len(postcodes_to_process)}\n")

    if not postcodes_to_process:
        print("All bloated postcodes have been standardized.")
        return

    # 2. Instantiate Scrapers
    # Using headless=False for Doogal to avoid bot detection/Cloudflare if necessary, though it takes longer
    cr_scraper = CrystalRoofScraper(headless=False)
    demo_scraper = DemographicsScraper(headless=False)
    
    for index, pc in enumerate(postcodes_to_process):
        print(f"[{index+1}/{len(postcodes_to_process)}] Scraping OA Data for: {pc}")
        
        row_data = {'postcode': pc}
        
        # A. Demographics Scraper (Nomis API gives OA-level logic automatically if available)
        try:
            demo_data = demo_scraper.scrape(pc)
            if demo_data:
                for k, v in demo_data.items():
                    mapped_k = COLUMN_MAP.get(k, k)
                    if pd.notnull(v) and v != 0:
                        row_data[mapped_k] = v
                print(f"     [+] Demographics Parsed: Pop: {row_data.get('population', 0)} | HH: {row_data.get('households', 0)}")
        except Exception as e:
            print(f"  -> [ERROR] Demographics Scraper failed for {pc}: {e}")
            
        # B. CrystalRoof Scraper (for income fallback or continuity)
        try:
            cr_data = cr_scraper.scrape(pc)
            if cr_data:
                if 'avg_household_income' not in row_data or row_data['avg_household_income'] == 0:
                    aff = cr_data.get('affluence', {})
                    if 'Average Household Income' in aff:
                        row_data['avg_household_income'] = aff['Average Household Income']
        except Exception as e:
            print(f"  -> [ERROR] CrystalRoof Scraper failed for {pc}: {e}")

        # Save Incrementally
        scraped_data_list.append(row_data)
        pd.DataFrame(scraped_data_list).to_csv(OUTPUT_CSV, index=False)
        print(f"     [Incremental Save] Data protected.")
        
        # 3. Apply a 3-second delay to be gentle on Nomis/Doogal
        if index < len(postcodes_to_process) - 1:
            time.sleep(3)
            
    print("\n=== HYPER-LOCAL SCRAPING COMPLETE ===")
    print(f"Standardized demographics saved to: {OUTPUT_CSV}")

if __name__ == "__main__":
    standardize_granularity_scrape()
