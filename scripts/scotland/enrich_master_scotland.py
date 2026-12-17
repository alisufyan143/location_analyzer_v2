"""
Scottish Master Data Enrichment Script
Isolates Scottish postcodes from the master dataset and populates them with
verified 2022 Census, SIMD, and transport metrics.
"""
import csv
import os
import math
import requests
import json
import time

# --- Configuration (Absolute Paths) ---
MASTER_CSV = r"d:\Location-Analyzer-Prediction-\data\processed\v3_master_combined.csv"
OUTPUT_CSV = r"d:\Location-Analyzer-Prediction-\data\processed\scotland_master_demographics.csv"

# Local Data Paths
SSPL_PATH = r"d:\Location-Analyzer-Prediction-\data\scottish_data\sspl-2026-1\SingleRecord.csv"
CENSUS_DIR = r"d:\Location-Analyzer-Prediction-\data\scottish_data\Datazone2022"
INDICATORS_PATH = r"d:\Location-Analyzer-Prediction-\data\scottish_data\simd_2020v2_indicators.csv"
NUMERIC_INCOME_PATH = r"d:\Location-Analyzer-Prediction-\data\scottish_data\scotland_household_income_2018.csv"
STATIONS_PATH = r"d:\Location-Analyzer-Prediction-\data\scottish_data\scotland_stations.csv"

FEATURES = [
    "postcode", "dz2011", "dz2022", "population", "households",
    "avg_household_income", "unemployment_rate", "working", "unemployed",
    "ab", "c1/c2", "de", "white", "non-white", "percent_muslim",
    "Distance_to_Nearest_Station", "Nearby_Station_Count", "Nearest_Station_Type",
    "Transport_Accessibility_Score", "lat", "lng"
]

def haversine(lat1, lon1, lat2, lon2):
    R = 6371
    dlat, dlon = math.radians(lat2 - lat1), math.radians(lon2 - lon1)
    a = (math.sin(dlat / 2)**2 + math.cos(math.radians(lat1)) * 
         math.cos(math.radians(lat2)) * math.sin(dlon / 2)**2)
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

def map_accessibility_score(time_mins):
    try:
        t = float(time_mins)
        if t < 5: return 9
        if t < 10: return 7
        if t < 15: return 5
        if t < 20: return 3
        return 1
    except: return 1

def load_stations():
    stations = []
    if os.path.exists(STATIONS_PATH):
        with open(STATIONS_PATH, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for r in reader:
                stations.append({
                    "Lat": float(r["Lat"]), "Lng": float(r["Lng"]), "Type": r["Type"]
                })
    return stations

def batch_resolve_postcodes(postcodes):
    """Resolve coordinates for postcodes in batches of 100 via postcodes.io."""
    results = {}
    pcs_list = list(postcodes)
    for i in range(0, len(pcs_list), 100):
        batch = pcs_list[i : i + 100]
        try:
            resp = requests.post("https://api.postcodes.io/postcodes", json={"postcodes": batch}, timeout=20)
            if resp.status_code == 200:
                for res in resp.json().get("result", []):
                    query = res.get("query", "").replace(" ", "").upper()
                    details = res.get("result")
                    if details:
                        results[query] = {
                            "lat": details.get("latitude"),
                            "lng": details.get("longitude")
                        }
        except Exception as e:
            print(f"  [ERR] Batch error: {e}")
        time.sleep(0.5) # Be kind
    return results

def cache_census_data():
    """Cache Ethnicity, Religion, and Social Grade data by DataZone2022."""
    census = {} # dz2022 -> {data}
    
    # 1. Ethnicity (UV201)
    eth_path = os.path.join(CENSUS_DIR, "Table UV201 - Ethnic group.csv")
    if os.path.exists(eth_path):
        with open(eth_path, "r", encoding="utf-8-sig") as f:
            reader = csv.reader(f)
            for r in reader:
                if not r or len(r) < 3: continue
                dz = r[0].strip()
                if not dz.startswith("S01"): continue # Only DataZones
                if dz not in census: census[dz] = {}
                cat, val = r[1], int(r[2].replace("-","0").replace(",",""))
                if "All People" in cat: census[dz]["pop"] = val
                if "White: Total" in cat: census[dz]["white"] = val

    # 2. Religion (UV205)
    rel_path = os.path.join(CENSUS_DIR, "Table UV205 - Religion.csv")
    if os.path.exists(rel_path):
        with open(rel_path, "r", encoding="utf-8-sig") as f:
            reader = csv.reader(f)
            for r in reader:
                if not r or len(r) < 3: continue
                dz = r[0].strip()
                if not dz.startswith("S01"): continue
                if dz not in census: census[dz] = {}
                cat, val = r[1], int(r[2].replace("-","0").replace(",",""))
                if "Muslim" in cat: census[dz]["muslim"] = val

    # 3. Social Grade (UV607)
    sec_path = os.path.join(CENSUS_DIR, "Table UV607 - National Statistics Socio-economic Classification (NS-SeC).csv")
    if os.path.exists(sec_path):
        with open(sec_path, "r", encoding="utf-8-sig") as f:
            reader = csv.reader(f)
            for r in reader:
                if not r or len(r) < 3: continue
                dz = r[0].strip()
                if not dz.startswith("S01"): continue
                if dz not in census: census[dz] = {"ab":0, "c1c2":0, "de":0, "t16":0}
                if "ab" not in census[dz]: census[dz].update({"ab":0, "c1c2":0, "de":0, "t16":0})
                cat, val = r[1], int(r[2].replace("-","0").replace(",",""))
                if "All people aged 16 and over" in cat: census[dz]["t16"] = val
                elif any(x in cat for x in ["L1:", "L2:", "L3:"]): census[dz]["ab"] += val
                elif any(x in cat for x in ["L4:","L5:","L6:","L7:","L8:","L9:","L10:","L11:"]): census[dz]["c1c2"] += val
                elif any(x in cat for x in ["L12:","L13:","L14.1:","L14.2:"]): census[dz]["de"] += val
    
    return census

def main():
    print(f"[*] Starting Enrichment for Scottish Master Data...")
    
    # 1. Unique Postcodes
    unique_pcs = set()
    with open(MASTER_CSV, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            if row.get("postcode"):
                unique_pcs.add(row["postcode"].replace(" ", "").upper())
    print(f"  - Found {len(unique_pcs)} unique postcodes.")

    # 2. SSPL Filter
    scotland_lookup = {}
    with open(SSPL_PATH, "r", encoding="utf-8-sig") as f:
        reader = csv.reader(f)
        next(reader)
        for row in reader:
            pc_clean = row[0].replace(" ", "").upper()
            if pc_clean in unique_pcs:
                scotland_lookup[pc_clean] = {"raw": row[0], "dz22": row[12], "dz11": row[13]}
    print(f"  - Identified {len(scotland_lookup)} Scottish postcodes.")

    # 3. Resolve Coords for Scottish set
    print(f"[*] Resolving coordinates for {len(scotland_lookup)} postcodes...")
    coords = batch_resolve_postcodes(scotland_lookup.keys())

    # 4. Cache Data
    print(f"[*] Caching Indicators and Census data...")
    simd_data = {}
    with open(INDICATORS_PATH, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for r in reader: simd_data[r["Data_Zone"]] = r

    income_data = {}
    with open(NUMERIC_INCOME_PATH, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for r in reader: income_data[r["Data_Zone"]] = r

    census_data = cache_census_data()
    stations = load_stations()

    # 5. Enrich
    final_output = []
    for pc, meta in scotland_lookup.items():
        row = {f: "N/A" for f in FEATURES}
        row["postcode"] = meta["raw"]
        row["dz2011"], row["dz2022"] = meta["dz11"], meta["dz22"]
        
        # Coords
        c = coords.get(pc, {"lat":0, "lng":0})
        row["lat"], row["lng"] = c["lat"], c["lng"]

        # Economic
        dz11 = meta["dz11"]
        if dz11 in simd_data:
            s_row = simd_data[dz11]
            # Normalize % to decimal
            row["unemployment_rate"] = round(float(s_row.get('Employment_rate', 0)), 4)
            row["unemployed"] = s_row.get("Employment_count", 0)
            row["working"] = s_row.get("Working_age_population", 0)
            row["population"] = s_row.get("Total_population", 0)
            score = (map_accessibility_score(s_row.get("PT_retail", 0)) + map_accessibility_score(s_row.get("PT_GP", 0))) / 2
            row["Transport_Accessibility_Score"] = f"{score:.1f}"
        if dz11 in income_data:
            i_row = income_data[dz11]
            row["avg_household_income"] = f"{float(i_row.get('Weekly_Median_Income', 0))*52:.0f}"
            row["households"] = i_row.get("Households", 0)

        # Demographics
        dz22 = meta["dz22"]
        if dz22 in census_data:
            cd = census_data[dz22]
            row["population"] = cd.get("pop", row["population"])
            row["white"] = cd.get("white", "N/A")
            row["non-white"] = cd.get("pop",0) - cd.get("white",0) if "pop" in cd and "white" in cd else "N/A"
            # Normalize % to decimal
            row["percent_muslim"] = round(cd.get('muslim',0)/cd.get('pop',1), 4) if "pop" in cd else "N/A"
            t16 = cd.get("t16", 1)
            row["ab"] = round(cd.get("ab",0)/t16, 4)
            row["c1/c2"] = round(cd.get("c1c2",0)/t16, 4)
            row["de"] = round(cd.get("de",0)/t16, 4)

        # Transport
        if row["lat"] and row["lng"] and stations:
            min_dist = float('inf')
            n_type, n_count = "N/A", 0
            for s in stations:
                d = haversine(row["lat"], row["lng"], s["Lat"], s["Lng"])
                if d < min_dist: min_dist, n_type = d, s["Type"]
                if d <= 2.0: n_count += 1
            # Convert KM to Miles (1km = 0.621371 miles)
            min_dist_miles = min_dist * 0.621371
            row["Distance_to_Nearest_Station"] = round(min_dist_miles, 3)
            row["Nearby_Station_Count"] = n_count
            row["Nearest_Station_Type"] = n_type

        final_output.append(row)

    with open(OUTPUT_CSV, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FEATURES)
        writer.writeheader()
        writer.writerows(final_output)
    print(f"[DONE] Saved {len(final_output)} records to {OUTPUT_CSV}")

if __name__ == "__main__":
    main()
