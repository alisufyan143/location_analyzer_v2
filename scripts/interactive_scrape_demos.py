import sys
import time
import pandas as pd

# Add src to path so we can import project modules natively
sys.path.append(r'd:\Location-Analyzer-Prediction-\src')

from location_analyzer.scrapers.crystalroof import CrystalRoofScraper
from location_analyzer.scrapers.streetcheck import DemographicsScraper

OUTPUT_CSV = r'd:\Location-Analyzer-Prediction-\data\processed\isolated_demographics_check.csv'

# Map scraper keys to master dataset columns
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

def interactive_scrape():
    print("=== NATIVE HEADFUL DEMOGRAPHICS SCRAPING ===\n")
    
    postcodes = [
        "B8 1NJ",
        "HA3 5QH",
        "OX3 9AA",
        "B11 4AT",
        "B4 7DA",
        "B26 3JR",
        "NN1 1RA",
        "B36 8DT"
    ]
    
    # Instantiate the EXACT scrapers from the project in headful mode
    cr_scraper = CrystalRoofScraper(headless=False)
    demo_scraper = DemographicsScraper(headless=False)
    
    scraped_data_list = []

    for index, pc in enumerate(postcodes):
        print(f"\n[{index+1}/{len(postcodes)}] Scraping: {pc}")
        
        row_data = {'postcode': pc}
        
        # 1. Native Demographics Scraper (Nomis API + Doogal Headful)
        try:
            print("  -> Running Demographics Scraper...")
            demo_data = demo_scraper.scrape(pc)
            if demo_data:
                for k, v in demo_data.items():
                    # Map the column name before saving to row_data
                    mapped_k = COLUMN_MAP.get(k, k)
                    if pd.notnull(v) and v != 0:
                        row_data[mapped_k] = v
                print(f"     [+] Demographics Parsed: Pop: {row_data.get('population', 0)} | HH: {row_data.get('households', 0)}")
        except Exception as e:
            print(f"  -> [ERROR] Demographics Scraper failed for {pc}: {e}")
            
        # 2. Native CrystalRoof (Headful for Transport/Amenities/Affluence)
        try:
            print("  -> Running CrystalRoof Scraper...")
            cr_data = cr_scraper.scrape(pc)
            if cr_data:
                # We specifically want affluence/demographics/transport from CR
                if 'avg_household_income' not in row_data or row_data['avg_household_income'] == 0:
                    aff = cr_data.get('affluence', {})
                    if 'Average Household Income' in aff:
                        row_data['avg_household_income'] = aff['Average Household Income']
        except Exception as e:
            print(f"  -> [ERROR] CrystalRoof Scraper failed for {pc}: {e}")

        scraped_data_list.append(row_data)
        
        # 3. Apply the requested 5-second interaction delay between postcodes
        if index < len(postcodes) - 1:
            print(f"  [WAITING] 5 second interaction delay before next postcode...")
            time.sleep(5)
            
    print("\n=== SCRAPING COMPLETE ===")
    
    res_df = pd.DataFrame(scraped_data_list)
    res_df.to_csv(OUTPUT_CSV, index=False)
    print(f"\nSaved fresh scraped data to: {OUTPUT_CSV}")

if __name__ == "__main__":
    interactive_scrape()
