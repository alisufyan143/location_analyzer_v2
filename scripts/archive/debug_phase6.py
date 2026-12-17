
import pandas as pd
import sqlite3
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SCOT_SSPL = PROJECT_ROOT / 'data' / 'scottish_data' / 'sspl-2026-1' / 'SingleRecord.csv'
SCOT_BRES = PROJECT_ROOT / 'data' / 'scottish_data' / '1342021222947393.csv'
SCOT_WORKPLACE = PROJECT_ROOT / 'data' / 'scottish_data' / 'scotlands-census-2022-workplace-population-tables-17-june-2025.xlsx'
SCOT_RESIDENTS = PROJECT_ROOT / 'data' / 'scottish_data' / 'Datazone2022' / 'Table UV101b - Usual resident population by sex by age (6).csv'
SCOT_DIVERSITY = PROJECT_ROOT / 'data' / 'scottish_data' / 'census_2022_clean.csv'

def debug_scot():
    scot_postcodes = ['AB244RZ', 'G313BU', 'IV23PP', 'KA11PG', 'KA215DT', 'ML37DR', 'PA33PU']
    
    print("1. Checking SSPL Lookup...")
    sspl = pd.read_csv(str(SCOT_SSPL), usecols=['Postcode', 'DataZone2022Code', 'IntermediateZone2011Code'], dtype=str, on_bad_lines='skip')
    sspl['Postcode'] = sspl['Postcode'].str.replace(' ', '').str.upper()
    sspl_found = sspl[sspl['Postcode'].isin(scot_postcodes)]
    print(f"Found {len(sspl_found)} postcodes in SSPL:")
    print(sspl_found.to_string())

    print("\n2. Checking Workplace/Resident Data Zone mapping...")
    try:
        df_wp = pd.read_excel(str(SCOT_WORKPLACE), sheet_name='Table 1', skiprows=3) 
        print(f"WP Table 1 head:\n{df_wp.head(2).to_string()}")
        
        df_res = pd.read_csv(str(SCOT_RESIDENTS))
        print(f"RES Table head:\n{df_res.head(2).to_string()}")
        
        df_div = pd.read_csv(str(SCOT_DIVERSITY))
        print(f"DIV Table head:\n{df_div.head(2).to_string()}")
        
        # Check if Sample DataZone from SSPL exists in these maps
        if not sspl_found.empty:
            dz_sample = sspl_found.iloc[0]['DataZone2022Code']
            print(f"\nChecking DataZone: {dz_sample}")
            print(f"In WP: {dz_sample in df_wp[df_wp.columns[0]].values}")
            print(f"In RES: {dz_sample in df_res[df_res.columns[0]].values}")
            print(f"In DIV: {dz_sample in df_div['Data_Zone'].values}")

    except Exception as e:
        print(f"Error during demog check: {e}")

if __name__ == "__main__":
    debug_scot()
