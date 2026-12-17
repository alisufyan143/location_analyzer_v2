import sqlite3
import os

DB_PATH = r"d:\Location-Analyzer-Prediction-\data\uk_data\uk_master.db"

def investigate():
    print(f"Script started. Checking for DB at: {DB_PATH}")
    if not os.path.exists(DB_PATH):
        print(f"Error: DB not found at {DB_PATH}")
        return
    else:
        print(f"DB found. Size: {os.path.getsize(DB_PATH)} bytes")

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    pc = "EH11BB"
    print(f"--- Investigating {pc} ---")
    
    # 1. Check ONSPD mapping
    cursor.execute("SELECT * FROM postcode_index WHERE postcode_clean = ?", (pc,))
    geo_row = cursor.fetchone()
    if geo_row:
        oa = geo_row['oa21']
        lsoa = geo_row['lsoa21']
        print(f"Found in ONSPD index:")
        print(f"  OA21: {oa}")
        print(f"  LSOA21: {lsoa}")
        print(f"  LAD: {geo_row['lad_code']}")
        
        # 2. Check Census data for this OA
        cursor.execute("SELECT * FROM census_data WHERE oa_code = ?", (oa,))
        census_row = cursor.fetchone()
        if census_row:
            print("Found in census_data table.")
        else:
            print(f"OA {oa} NOT FOUND in census_data table.")
            
        # 3. Check IMD data for this LSOA
        cursor.execute("SELECT * FROM imd_data WHERE lsoa_code = ?", (lsoa,))
        imd_row = cursor.fetchone()
        if imd_row:
            print("Found in imd_data table.")
        else:
            print(f"LSOA {lsoa} NOT FOUND in imd_data table.")
    else:
        print("NOT FOUND in postcode_index (ONSPD).")

    conn.close()

if __name__ == "__main__":
    investigate()
