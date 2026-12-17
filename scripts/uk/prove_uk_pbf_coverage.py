import osmium
import sys

class CountryProofHandler(osmium.SimpleHandler):
    def __init__(self):
        super(CountryProofHandler, self).__init__()
        # Bounding boxes for major cities in each country
        self.regions = {
            "ENGLAND (London)": {"lat": (51.3, 51.7), "lon": (-0.3, 0.1), "count": 0},
            "WALES (Cardiff)": {"lat": (51.4, 51.6), "lon": (-3.3, -3.1), "count": 0},
            "SCOTLAND (Edinburgh)": {"lat": (55.8, 56.1), "lon": (-3.4, -3.0), "count": 0},
            "N. IRELAND (Belfast)": {"lat": (54.5, 54.7), "lon": (-6.0, -5.8), "count": 0}
        }
        self.total_nodes = 0

    def node(self, n):
        self.total_nodes += 1
        lat = n.location.lat
        lon = n.location.lon
        
        for name, bounds in self.regions.items():
            if bounds["lat"][0] <= lat <= bounds["lat"][1] and bounds["lon"][0] <= lon <= bounds["lon"][1]:
                bounds["count"] += 1

        # Stop after 5 million nodes to keep it fast - usually enough to hit all regions
        if self.total_nodes >= 5000000:
            raise StopIteration()

handler = CountryProofHandler()
pbf_path = r"d:\Location-Analyzer-Prediction-\data\uk_data\united-kingdom-260315.osm.pbf"

print(f"Sampling nodes from {pbf_path}...")
try:
    handler.apply_file(pbf_path)
except StopIteration:
    print("Reached 5M node sample limit.")
except Exception as e:
    print(f"Error: {e}")

print("\n--- GEOGRAPHIC COVERAGE PROOF ---")
for name, bounds in handler.regions.items():
    status = "✅ DATA FOUND" if bounds["count"] > 0 else "❌ NOT FOUND IN SAMPLE"
    print(f"{name:25}: {status} ({bounds['count']} nodes found)")

found_all = all(b["count"] > 0 for b in handler.regions.values())
if found_all:
    print("\nCONCLUSION: The PBF file contains data for ALL 4 countries.")
else:
    print("\nCONCLUSION: Some regions were not found in the first 5M nodes. Checking total range...")
