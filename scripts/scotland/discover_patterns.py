"""
Discovery script to find specific station meta-data in Stops.csv.
"""
import csv
import os

STOPS_PATH = r"d:\Location-Analyzer-Prediction-\data\scottish_data\Stops.csv"

def discover():
    if not os.path.exists(STOPS_PATH):
        print(f"[ERR] File not found: {STOPS_PATH}")
        return

    print("Searching for known Scottish stations to identify column patterns...")
    targets = ["Glasgow Central", "Edinburgh Waverley", "Govan Subway Station"]
    
    with open(STOPS_PATH, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        found_count = 0
        for row in reader:
            name = row.get("CommonName", "")
            if any(t in name for t in targets):
                print("-" * 50)
                print(f"FOUND: {name}")
                for k, v in row.items():
                    if v: # Only show non-empty
                        print(f"  {k}: {v}")
                found_count += 1
                if found_count >= 10: break

if __name__ == "__main__":
    discover()
