
import pandas as pd
import sqlite3
from pathlib import Path

DB_PATH = Path('d:/Location-Analyzer-Prediction-/data/uk_data/uk_master.db')
SCOT_BRES = Path('d:/Location-Analyzer-Prediction-/data/scottish_data/1342021222947393.csv')

def debug_scottish_rv():
    conn = sqlite3.connect(DB_PATH)
    
    # 1. BRES
    print("Inspecting BRES...")
    df_bres = pd.read_csv(SCOT_BRES, skiprows=8)
    # Filter to only rows with S02 in mnemonic
    df_bres['mnemonic_str'] = df_bres['mnemonic'].astype(str).str.strip()
    bres_s02 = df_bres[df_bres['mnemonic_str'].str.startswith('S02', na=False)]
    
    print(f"BRES UNIQUE S02 CODES: {len(bres_s02['mnemonic_str'].unique())}")
    print(f"Sample BRES Codes: {bres_s02['mnemonic_str'].unique()[:5].tolist()}")
    
    # 2. Postcode Index
    print("\nInspecting Postcode Index...")
    df_pi = pd.read_sql_query("SELECT DISTINCT msoa21 FROM postcode_index WHERE msoa21 LIKE 'S02%'", conn)
    pi_codes = set(df_pi['msoa21'].astype(str).str.strip())
    print(f"PI UNIQUE S02 CODES:   {len(pi_codes)}")
    print(f"Sample PI Codes:   {list(pi_codes)[:5]}")
    
    # 3. Intersection
    common = set(bres_s02['mnemonic_str']).intersection(pi_codes)
    print(f"\nINTERSECTION: {len(common)}")
    
    if len(common) == 0:
        print("\nWARNING: No common codes found. Inspecting differences...")
        print(f"BRES Code example: '{next(iter(bres_s02['mnemonic_str']))}' (length {len(next(iter(bres_s02['mnemonic_str'])))})")
        if pi_codes:
            print(f"PI Code example:   '{next(iter(pi_codes))}' (length {len(next(iter(pi_codes)))})")

    conn.close()

if __name__ == "__main__":
    debug_scottish_rv()
