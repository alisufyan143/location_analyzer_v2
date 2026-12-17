"""
Inspect SIMD 2020v2 indicators for transport-related data.
"""
import csv
import os

INDICATORS_PATH = "data/scottish_data/simd_2020v2_indicators.csv"

def inspect_transport():
    if not os.path.exists(INDICATORS_PATH):
        print(f"[ERR] File not found: {INDICATORS_PATH}")
        return

    print(f"Inspecting Transport/Access columns in: {INDICATORS_PATH}\n")
    
    with open(INDICATORS_PATH, "r", encoding="utf-8") as f:
        reader = csv.reader(f)
        headers = next(reader)
        
        # Identify columns related to access/transport
        access_cols = [i for i, h in enumerate(headers) if any(x in h.lower() for x in ['access', 'travel', 'drive', 'pt', 'gp', 'retail', 'station'])]
        
        print(f"Found {len(access_cols)} relevant columns:")
        for idx in access_cols:
            print(f"  [{idx}] {headers[idx]}")
            
        print("\nSample Logic (First 3 Data Zones):")
        print("-" * 50)
        
        count = 0
        for row in reader:
            if count >= 3: break
            print(f"Data Zone: {row[0]}")
            for idx in access_cols:
                print(f"  {headers[idx]}: {row[idx]}")
            print("-" * 20)
            count += 1

if __name__ == "__main__":
    inspect_transport()
