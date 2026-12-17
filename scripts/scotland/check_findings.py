"""
Check findings for Census 2022 Demographic data.
"""
import csv
import os

CLEAN_CENSUS_PATH = "data/scottish_data/census_2022_clean.csv"
TARGET_POSTCODE = "G1 1XW"
TARGET_DZ = "S01010260"

def check_findings():
    if not os.path.exists(CLEAN_CENSUS_PATH):
        print(f"[ERR] File not found: {CLEAN_CENSUS_PATH}")
        return

    print(f"Checking findings for Postcode: {TARGET_POSTCODE} (DZ: {TARGET_DZ})")
    print("-" * 50)
    
    with open(CLEAN_CENSUS_PATH, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        found = False
        for r in reader:
            if r["Data_Zone"] == TARGET_DZ:
                found = True
                print(f"Total Population: {r['Census_Total_Pop']}")
                print(f"White Population: {r['White']}")
                print(f"Non-White Pop:    {r['Non_White']}")
                print(f"Muslim Pop:       {r['Muslim']}")
                print(f"% Muslim:         {r['Percent_Muslim']}%")
                print(f"% Non-White:      {r['Percent_Non_White']}%")
                break
        
        if not found:
            print(f"[WARN] Data Zone {TARGET_DZ} not found in clean Census file.")

if __name__ == "__main__":
    check_findings()
