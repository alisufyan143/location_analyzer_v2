"""
Script to map AdministrativeAreaCode to Geography in Stops.csv.
"""
import csv
import os

STOPS_PATH = r"d:\Location-Analyzer-Prediction-\data\scottish_data\Stops.csv"

def map_codes():
    area_map = {}
    with open(STOPS_PATH, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            code = row.get("AdministrativeAreaCode")
            locality = row.get("LocalityName")
            parent = row.get("ParentLocalityName")
            if code not in area_map:
                area_map[code] = set()
            if locality:
                area_map[code].add(locality)
            if parent:
                area_map[code].add(parent)
            
            if len(area_map[code]) > 500: # Limit sets
                pass

    print("AdministrativeAreaCode Mapping (Samples):")
    for code in sorted(area_map.keys()):
        samples = list(area_map[code])[:5]
        print(f"Code {code}: {samples}")

if __name__ == "__main__":
    map_codes()
