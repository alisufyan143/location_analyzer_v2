import osmium
import sqlite3
import logging
from pathlib import Path

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s | %(levelname)-8s | %(message)s')
logger = logging.getLogger(__name__)

# Config
BASE_DIR = Path(r"d:\Location-Analyzer-Prediction-")
DATA_DIR = BASE_DIR / "data" / "uk_data"
DB_PATH = DATA_DIR / "uk_master.db"
PBF_PATH = DATA_DIR / "united-kingdom-260315.osm.pbf"

AMENITY_TYPES = {'restaurant', 'pub', 'cafe', 'fast_food', 'bar'}
BATCH_SIZE = 50000  # Increased for 32GB RAM/i7 performance

class AmenityHandler(osmium.SimpleHandler):
    def __init__(self):
        super(AmenityHandler, self).__init__()
        self.amenities = []
        self.seen_coords = set() # Session deduplication for identical nodes/ways
        self.count = 0
        self.total_processed = 0

    def node(self, n):
        self.total_processed += 1
        if 'amenity' in n.tags and n.tags['amenity'] in AMENITY_TYPES:
            self._add_amenity(n.tags.get('name', 'Unknown'), n.tags['amenity'], n.location.lat, n.location.lon)

    def way(self, w):
        self.total_processed += 1
        if 'amenity' in w.tags and w.tags['amenity'] in AMENITY_TYPES:
            try:
                lat = sum(p.lat for p in w.nodes) / len(w.nodes)
                lon = sum(p.lon for p in w.nodes) / len(w.nodes)
                self._add_amenity(w.tags.get('name', 'Unknown'), w.tags['amenity'], lat, lon)
            except osmium.InvalidLocationError:
                pass
        
        if self.total_processed % 1000000 == 0:
            logger.info(f"Steaming through OSM... Processed {self.total_processed // 1000000}M objects.")

    def _add_amenity(self, name, a_type, lat, lon):
        # 1. Coordinate Validation (UK Bounding Box + Non-Zero)
        if not (49.0 <= lat <= 61.0 and -9.0 <= lon <= 2.5):
            return
        
        # 2. Attribute Sanitization
        name = name.strip() if name else "Unknown"
        a_type = a_type.lower().strip()
        
        # 3. Basic Deduplication (same coord + type in same session)
        coord_key = (round(lat, 6), round(lon, 6), a_type)
        if coord_key in self.seen_coords:
            return
        self.seen_coords.add(coord_key)

        self.amenities.append((name, a_type, lat, lon))
        self.count += 1
        if len(self.amenities) >= BATCH_SIZE:
            self.flush_to_db()

    def flush_to_db(self):
        if not self.amenities:
            return
        
        conn = sqlite3.connect(DB_PATH)
        try:
            cur = conn.cursor()
            cur.execute("PRAGMA journal_mode=WAL")
            cur.execute("PRAGMA synchronous=OFF")
            cur.executemany(
                "INSERT INTO amenities (name, type, latitude, longitude) VALUES (?, ?, ?, ?)",
                self.amenities
            )
            conn.commit()
            logger.info(f"Ingested {self.count} amenities total...")
        finally:
            conn.close()
            self.amenities = []

def setup_db():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("DROP TABLE IF EXISTS amenities")
    cur.execute("""
        CREATE TABLE amenities (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            type TEXT,
            latitude REAL,
            longitude REAL
        )
    """)
    # Index will be created AFTER ingestion for better performance
    conn.commit()
    conn.close()

def main():
    if not PBF_PATH.exists():
        logger.error(f"PBF file not found at {PBF_PATH}")
        return

    logger.info(f"Setting up database at {DB_PATH}...")
    setup_db()

    import time
    start_time = time.time()

    logger.info(f"Parsing UK OSM PBF: {PBF_PATH.name}...")
    handler = AmenityHandler()
    handler.apply_file(str(PBF_PATH), locations=True)
    handler.flush_to_db() # Final flush

    # Post-ingestion indexing for speed
    logger.info("Creating spatial indexes...")
    conn = sqlite3.connect(DB_PATH)
    conn.execute("CREATE INDEX idx_amenity_geo ON amenities (latitude, longitude)")
    conn.execute("CREATE INDEX idx_amenity_type ON amenities (type)")
    conn.close()

    duration = time.time() - start_time
    logger.info(f"Extraction Complete in {duration:.2f}s. Total Amenities: {handler.count}")

if __name__ == "__main__":
    main()
