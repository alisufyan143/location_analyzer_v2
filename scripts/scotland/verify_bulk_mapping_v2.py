"""
Robust verification of bulk Census 2022 Data Zone files.
"""
import csv
import os

BULK_DIR = r"d:\Location-Analyzer-Prediction-\data\scottish_data\Datazone2022"
TARGET_DZ = "S01010260" # Glasgow (G1 1XW)

FILES = {
    "NS-SeC": "Table UV607 - National Statistics Socio-economic Classification (NS-SeC).csv",
    "Ethnicity": "Table UV201 - Ethnic group.csv",
    "Religion": "Table UV205 - Religion.csv"
}

def verify():
    print(f"Inspecting Data Zone: {TARGET_DZ}\n")
    
    for label, filename in FILES.items():
        path = os.path.join(BULK_DIR, filename)
        if not os.path.exists(path):
            print(f"[ERR] {label} file missing.")
            continue
            
        print(f"--- {label} ---")
        with open(path, "r", encoding="utf-8-sig") as f: # Use utf-8-sig for BOM
            reader = csv.reader(f)
            found = False
            for row in reader:
                if not row: continue
                # Clean the strings
                clean_row = [c.strip().strip('"') for c in row]
                
                if clean_row[0] == TARGET_DZ:
                    found = True
                    print(f"  Matched Row: {clean_row}")
            
            if not found:
                print(f"  [WARN] Data Zone {TARGET_DZ} not found in {filename}")
        print("\n")

if __name__ == "__main__":
    verify()
