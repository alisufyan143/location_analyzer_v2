import osmium
import sys

class CoverageHandler(osmium.SimpleHandler):
    def __init__(self):
        super(CoverageHandler, self).__init__()
        self.min_lat = 90
        self.max_lat = -90
        self.min_lon = 180
        self.max_lon = -180
        self.count = 0

    def node(self, n):
        self.count += 1
        lat = n.location.lat
        lon = n.location.lon
        if lat < self.min_lat: self.min_lat = lat
        if lat > self.max_lat: self.max_lat = lat
        if lon < self.min_lon: self.min_lon = lon
        if lon > self.max_lon: self.max_lon = lon
        
        # Stop early if we find a coordinate in NI range
        if 54.0 <= lat <= 55.4 and -8.2 <= lon <= -5.4:
            print(f"FOUND NI NODE: {lat}, {lon}")
            sys.exit(0)
            
        if self.count >= 1000000: # Check first 1M nodes only for speed
            return

handler = CoverageHandler()
pbf_path = r"d:\Location-Analyzer-Prediction-\data\uk_data\united-kingdom-260315.osm.pbf"
try:
    handler.apply_file(pbf_path)
except SystemExit:
    pass
except Exception as e:
    print(f"Error: {e}")

print(f"Checked {handler.count} nodes.")
print(f"Bounds: Lat ({handler.min_lat}, {handler.max_lat}), Lon ({handler.min_lon}, {handler.max_lon})")
