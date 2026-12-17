import osmium
import math
import json
import time
from pathlib import Path

# Config
PBF_PATH = Path(r"d:\Location-Analyzer-Prediction-\data\uk_data\united-kingdom-260315.osm.pbf")

# Target Points (from DB)
TARGETS = [
    {"name": "London (SW1A 1AA)", "lat": 51.501009, "lon": -0.141588},
    {"name": "Cardiff (CF10 1EP)", "lat": 51.481307, "lon": -3.179093},
    {"name": "Belfast (BT1 1AA)", "lat": 54.597241, "lon": -5.930101},
    {"name": "Edinburgh (EH1 1AA)", "lat": 55.953646, "lon": -3.188108},
    {"name": "Birmingham (B1 1BB)", "lat": 52.480432, "lon": -1.903449}
]

RADIUS_KM = 0.5 # 500 meters
AMENITY_TYPES = {'restaurant', 'pub', 'cafe', 'fast_food', 'bar'}
LIMIT_PER_TARGET = 10

def haversine(lat1, lon1, lat2, lon2):
    R = 6371
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (math.sin(dlat / 2) ** 2 +
         math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) *
         math.sin(dlon / 2) ** 2)
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return R * c

class FastProbeHandler(osmium.SimpleHandler):
    def __init__(self):
        super(FastProbeHandler, self).__init__()
        self.results = {t['name']: [] for t in TARGETS}
        self.found_counts = {t['name']: 0 for t in TARGETS}

    def node(self, n):
        if 'amenity' in n.tags and n.tags['amenity'] in AMENITY_TYPES:
            for target in TARGETS:
                if self.found_counts[target['name']] >= LIMIT_PER_TARGET:
                    continue
                
                dist = haversine(target['lat'], target['lon'], n.location.lat, n.location.lon)
                if dist <= RADIUS_KM:
                    self.results[target['name']].append({
                        "name": n.tags.get('name', 'Unknown'),
                        "type": n.tags['amenity'],
                        "distance_m": round(dist * 1000, 0)
                    })
                    self.found_counts[target['name']] += 1
            
            # Stop early if all targets met
            if all(count >= LIMIT_PER_TARGET for count in self.found_counts.values()):
                raise StopIteration()

def main():
    if not PBF_PATH.exists():
        print(f"Error: PBF file not found at {PBF_PATH}")
        return

    print(f"Fast-Probing OSM Nodes (no cache) within {RADIUS_KM*1000}m of targets...")
    handler = FastProbeHandler()
    start_time = time.time()
    try:
        # locations=False is default and MUCH faster for large files if only nodes are needed
        handler.apply_file(str(PBF_PATH), locations=False)
    except StopIteration:
        print("Success: All target limits met. Exiting early.")
    except Exception as e:
        print(f"Stream interrupted: {e}")
    
    execution_time = time.time() - start_time

    print("\n--- OSM FAST PROBE RESULTS ---")
    for target_name, amenities in handler.results.items():
        print(f"\nTarget: {target_name}")
        print(f"Found {len(amenities)} amenities (First {LIMIT_PER_TARGET} nodes only).")
        sorted_amenities = sorted(amenities, key=lambda x: x['distance_m'])
        for a in sorted_amenities:
            print(f" - [{a['type']}] {a['name']} ({int(a['distance_m'])}m)")
    
    print(f"\nTotal Execution Time: {execution_time:.2f} seconds")

if __name__ == "__main__":
    main()
