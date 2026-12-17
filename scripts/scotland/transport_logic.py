"""
Transport calculation logic for Scotland.
Calculates distance to nearest station and nearby station counts.
"""
import csv
import math
import os

STATIONS_PATH = r"d:\Location-Analyzer-Prediction-\data\scottish_data\scotland_stations.csv"

def haversine(lat1, lon1, lat2, lon2):
    R = 6371 # Earth radius in km
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (math.sin(dlat / 2) * math.sin(dlat / 2) +
         math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) *
         math.sin(dlon / 2) * math.sin(dlon / 2))
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return R * c

def get_transport_features(lat, lng):
    if not os.path.exists(STATIONS_PATH):
        return None
    
    stations = []
    with open(STATIONS_PATH, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            stations.append({
                "Name": row["Name"],
                "Type": row["Type"],
                "Lat": float(row["Lat"]),
                "Lng": float(row["Lng"])
            })
            
    if not stations: return None
    
    # Find nearest
    min_dist = float('inf')
    nearest = None
    nearby_count = 0
    
    for s in stations:
        dist = haversine(lat, lng, s["Lat"], s["Lng"])
        if dist < min_dist:
            min_dist = dist
            nearest = s
        if dist <= 2.0: # 2km radius
            nearby_count += 1
            
    return {
        "Distance_to_Nearest_Station": min_dist,
        "Nearest_Station_Name": nearest["Name"] if nearest else "N/A",
        "Nearest_Station_Type": nearest["Type"] if nearest else "N/A",
        "Nearby_Station_Count": nearby_count
    }

if __name__ == "__main__":
    # Test for G1 1XW (approx 55.859, -4.249)
    res = get_transport_features(55.859, -4.249)
    print(res)
