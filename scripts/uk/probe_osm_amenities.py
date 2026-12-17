import osmium
import math
import json
from pathlib import Path

# Config
PBF_PATH = Path(r"d:\Location-Analyzer-Prediction-\data\uk_data\united-kingdom-260315.osm.pbf")

# Target Points (from DB)
TARGETS = [
    {"name": "London (SW1A 1AA)", "lat": 51.501009, "lon": -0.141588},
    {"name": "Cardiff (CF10 1EP)", "lat": 51.481307, "lon": -3.179093},
    {"name": "Belfast (BT1 1AA)", "lat": 54.597241, "lon": -5.930101}
]

RADIUS_KM = 0.5 # 500 meters
AMENITY_TYPES = {'restaurant', 'pub', 'cafe', 'fast_food', 'bar'}

def haversine(lat1, lon1, lat2, lon2):
    R = 6371  # Earth radius in km
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (math.sin(dlat / 2) ** 2 +
         math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) *
         math.sin(dlon / 2) ** 2)
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return R * c

class ProbeHandler(osmium.SimpleHandler):
    def __init__(self):
        super(ProbeHandler, self).__init__()
        self.results = {t['name']: [] for t in TARGETS}

    def node(self, n):
        if 'amenity' in n.tags and n.tags['amenity'] in AMENITY_TYPES:
            for target in TARGETS:
                dist = haversine(target['lat'], target['lon'], n.location.lat, n.location.lon)
                if dist <= RADIUS_KM:
                    self.results[target['name']].append({
                        "name": n.tags.get('name', 'Unknown'),
                        "type": n.tags['amenity'],
                        "distance_m": round(dist * 1000, 0)
                    })

    def way(self, w):
        if 'amenity' in w.tags and w.tags['amenity'] in AMENITY_TYPES:
            try:
                # Approximate centroid
                lat = sum(p.lat for p in w.nodes) / len(w.nodes)
                lon = sum(p.lon for p in w.nodes) / len(w.nodes)
                for target in TARGETS:
                    dist = haversine(target['lat'], target['lon'], lat, lon)
                    if dist <= RADIUS_KM:
                        self.results[target['name']].append({
                            "name": w.tags.get('name', 'Unknown'),
                            "type": w.tags['amenity'],
                            "distance_m": round(dist * 1000, 0),
                            "note": "Polygon/Way"
                        })
            except osmium.InvalidLocationError:
                pass

def main():
    if not PBF_PATH.exists():
        print(f"Error: PBF file not found at {PBF_PATH}")
        return

    print(f"Probing OSM PBF ({PBF_PATH.name}) for amenities within {RADIUS_KM*1000}m of targets...")
    handler = ProbeHandler()
    handler.apply_file(str(PBF_PATH), locations=True)

    print("\n--- OSM PROBE RESULTS ---")
    for target_name, amenities in handler.results.items():
        print(f"\nTarget: {target_name}")
        print(f"Found {len(amenities)} amenities.")
        # Sort by distance
        sorted_amenities = sorted(amenities, key=lambda x: x['distance_m'])
        for a in sorted_amenities[:15]: # Show top 15
            print(f" - [{a['type']}] {a['name']} ({int(a['distance_m'])}m)")
        if len(amenities) > 15:
            print(f" ... and {len(amenities)-15} more.")

if __name__ == "__main__":
    main()
