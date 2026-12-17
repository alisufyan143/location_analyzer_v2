import sqlite3
import os

DB_PATH = r"d:\Location-Analyzer-Prediction-\data\uk_data\uk_master.db"

def verify():
    if not os.path.exists(DB_PATH):
        print(f"Error: DB not found at {DB_PATH}")
        return

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    test_pcs = ["M11AF", "SW1A1AA", "B11AA", "EH11BB"]
    
    print(f"{'Postcode':<10} | {'Lat':<10} | {'Long':<10} | {'OA21':<10} | {'LAD'}")
    print("-" * 65)
    
    for pc in test_pcs:
        cursor.execute("SELECT * FROM postcode_index WHERE postcode_clean = ?", (pc,))
        row = cursor.fetchone()
        if row:
            print(f"{pc:<10} | {row['latitude']:<10} | {row['longitude']:<10} | {row['oa21']:<10} | {row['lad_code']}")
        else:
            print(f"{pc:<10} | NOT FOUND")
    
    conn.close()

if __name__ == "__main__":
    verify()
