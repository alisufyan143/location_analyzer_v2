"""
Final Extractor for Scottish Rail and Subway stations.
Uses Geographic filtering (Northing > 600000) for high precision.
"""
import csv
import os

STOPS_PATH = r"d:\Location-Analyzer-Prediction-\data\scottish_data\Stops.csv"
OUTPUT_PATH = r"d:\Location-Analyzer-Prediction-\data\scottish_data\scotland_stations.csv"

def extract():
    if not os.path.exists(STOPS_PATH):
        print(f"[ERR] {STOPS_PATH} not found.")
        return

    stations = []
    print("Extracting Scottish Rail and Subway stations via Geographic Filtering (Northing > 600000)...")
    
    with open(STOPS_PATH, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            stop_type = row.get("StopType", "")
            northing = row.get("Northing", "0")
            
            # Northing > 600,000 is safely in Scotland (Gretna is ~560k)
            try:
                n_val = int(northing)
            except:
                n_val = 0

            if n_val > 550000: # Slightly lower to catch Gretna/Borders
                # Final check for stop type
                if stop_type in ["RLY", "MET"]:
                    name = row.get("CommonName")
                    lat = row.get("Latitude")
                    lng = row.get("Longitude")
                    
                    if lat and lng and lat != "0":
                        stations.append({
                            "Name": name,
                            "Type": "Subway" if stop_type == "MET" else "Rail",
                            "Lat": float(lat),
                            "Lng": float(lng),
                            "ATCO": row.get("ATCOCode"),
                            "Northing": n_val
                        })

    print(f"Total Scottish Rail/Subway stations found: {len(stations)}")
    
    if stations:
        # Save
        with open(OUTPUT_PATH, "w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=["Name", "Type", "Lat", "Lng", "ATCO", "Northing"])
            writer.writeheader()
            writer.writerows(stations)
        print(f"[OK] Saved to {OUTPUT_PATH}")
        
        # Breakdown
        rail = len([s for s in stations if s["Type"] == "Rail"])
        subway = len([s for s in stations if s["Type"] == "Subway"])
        print(f"  - Rail: {rail}")
        print(f"  - Subway: {subway}")
        
        # Breakdown by Region (Approx)
        glasgow_count = len([s for s in stations if "Glasgow" in s["Name"]])
        edinburgh_count = len([s for s in stations if "Edinburgh" in s["Name"]])
        print(f"  - Glasgow Hits: {glasgow_count}")
        print(f"  - Edinburgh Hits: {edinburgh_count}")
        
        # Sample
        print("\nSAMPLE:")
        for s in stations[:10]:
            print(f"  {s['Name']} ({s['Type']}): {s['Lat']}, {s['Lng']}")

if __name__ == "__main__":
    extract()
