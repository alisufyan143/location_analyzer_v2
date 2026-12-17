"""
Parse raw Census 2022 SuperWEB2 exports into a clean combined CSV.
Targets: Ethnicity (White/Non-White) and Religion (Muslim).
"""
import csv
import os

ETHNICITY_RAW = "data/scottish_data/census_2022/census_2022_ethnicity.csv"
RELIGION_RAW = "data/scottish_data/census_2022/census_2022_religion.csv"
OUTPUT_CLEAN = "data/scottish_data/census_2022_clean.csv"

def parse_ethnicity():
    """Extracts White and Non-White counts from UV201."""
    print("[*] Parsing Ethnicity (UV201)...")
    data = {}
    with open(ETHNICITY_RAW, "r", encoding="utf-8") as f:
        reader = csv.reader(f)
        # Skip to data start
        for i, row in enumerate(reader):
            if i < 11: continue # Metadata
            if not row or not row[0].startswith("S01"): continue
            
            dz = row[0]
            total = int(row[1]) if row[1] else 0
            white = int(row[2]) if row[2] else 0
            non_white = total - white
            
            data[dz] = {
                "total_pop": total,
                "white": white,
                "non_white": non_white
            }
    return data

def parse_religion():
    """Extracts Muslim counts from UV205."""
    print("[*] Parsing Religion (UV205)...")
    data = {}
    with open(RELIGION_RAW, "r", encoding="utf-8") as f:
        reader = csv.reader(f)
        for i, row in enumerate(reader):
            if i < 11: continue
            # Format: 'Individuals', 'S01006506', 'Religion Name', 'Count'
            if len(row) < 4 or not row[1].startswith("S01"): continue
            
            dz = row[1]
            religion = row[2]
            count = int(row[3]) if row[3] else 0
            
            if dz not in data:
                data[dz] = {"muslim": 0}
            
            if "Muslim" in religion:
                data[dz]["muslim"] = count
    return data

def combine():
    eth_data = parse_ethnicity()
    rel_data = parse_religion()
    
    all_dzs = sorted(set(eth_data.keys()) | set(rel_data.keys()))
    print(f"[*] Combining data for {len(all_dzs)} Data Zones...")
    
    with open(OUTPUT_CLEAN, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["Data_Zone", "Census_Total_Pop", "White", "Non_White", "Muslim", "Percent_Muslim", "Percent_Non_White"])
        
        for dz in all_dzs:
            e = eth_data.get(dz, {"total_pop": 0, "white": 0, "non_white": 0})
            r = rel_data.get(dz, {"muslim": 0})
            
            total = e["total_pop"]
            muslim = r["muslim"]
            non_white = e["non_white"]
            
            p_muslim = (muslim / total * 100) if total > 0 else 0
            p_non_white = (non_white / total * 100) if total > 0 else 0
            
            writer.writerow([
                dz, total, e["white"], non_white, muslim, 
                f"{p_muslim:.2f}", f"{p_non_white:.2f}"
            ])

if __name__ == "__main__":
    if os.path.exists(ETHNICITY_RAW) and os.path.exists(RELIGION_RAW):
        combine()
        print(f"[DONE] Clean Census data saved to {OUTPUT_CLEAN}")
    else:
        print("[ERR] Raw files missing.")
