
import sqlite3
import pandas as pd
from pathlib import Path

DB_PATH = Path('data/uk_data/uk_master.db')

def debug_scot():
    scot_postcodes = ['AB24 4RZ', 'G31 3BU', 'IV2 3PP', 'KA1 1PG', 'KA21 5DT', 'ML3 7DR', 'PA3 3PU']
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    results = []
    for pc in scot_postcodes:
        pc_clean = pc.replace(" ", "").upper()
        cursor.execute(
            "SELECT * FROM postcode_index WHERE postcode_clean = ?",
            (pc_clean,)
        )
        row = cursor.fetchone()
        if row:
            results.append(dict(row))
        else:
            print(f"Postcode {pc} not found.")
            
    conn.close()
    if results:
        df = pd.DataFrame(results)
        print("Geocoding results for Scottish postcodes:")
        print(df.to_string())
    else:
        print("No results found.")

if __name__ == "__main__":
    debug_scot()
