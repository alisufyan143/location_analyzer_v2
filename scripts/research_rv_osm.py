"""
Research Script: RV LSOA Validation + OSM PBF POI Extraction
Optimized with progress tracking and parallel-safe design.

NOTE: pyosmium's PBF reader is single-threaded (C++ streaming parser).
      Multiprocessing is used for the DISTANCE COMPUTATION phase later,
      not the parsing phase. tqdm provides live progress based on file size.
"""
import os
import sys
import pandas as pd
import osmium
from pathlib import Path
from tqdm import tqdm

PBF_PATH = 'd:/Location-Analyzer-Prediction-/data/uk_data/united-kingdom-260315.osm.pbf'
RV_PATH = Path('d:/Location-Analyzer-Prediction-/data/uk_data/ndr_stock_oa_2025/SOP_OA_rv_retail.csv')
OUT_DIR = Path('d:/Location-Analyzer-Prediction-/data/uk_data/osm_extracts')
OUT_DIR.mkdir(parents=True, exist_ok=True)


# ─── PHASE 1: RV LSOA Validation (instant) ──────────────────────────────
def validate_rv():
    print("\n" + "=" * 70)
    print("PHASE 1: RV LSOA Validation")
    print("=" * 70)
    
    df = pd.read_csv(RV_PATH)
    lsoa = df[df['geography'] == 'LSOA'].copy()
    lsoa['rv_2025'] = pd.to_numeric(lsoa['2025'], errors='coerce')
    
    print(f"  Total LSOA rows:         {len(lsoa):,}")
    print(f"  Valid numeric values:    {lsoa['rv_2025'].notna().sum():,}")
    print(f"  Confidential [c] rows:   {(lsoa['2025'] == '[c]').sum():,}")
    print(f"  Zero values:             {(lsoa['rv_2025'] == 0).sum():,}")
    print(f"  Mean RV (valid):         {lsoa['rv_2025'].mean():.1f}")
    print(f"  Median RV (valid):       {lsoa['rv_2025'].median():.1f}")
    print(f"\n  Sample (first 10 LSOAs):")
    print(lsoa[['area_code', 'area_name', '2025', 'rv_2025']].head(10).to_string(index=False))
    return lsoa


# ─── PHASE 2: OSM PBF POI Extraction (with tqdm progress) ───────────────
class POIExtractor(osmium.SimpleHandler):
    """
    Extracts McDonald's/KFC, Mosques, and Universities from OSM PBF.
    Handles both nodes AND ways (many POIs are mapped as building outlines).
    """
    def __init__(self, pbar):
        super().__init__()
        self.pbar = pbar
        self.mcdonalds_kfc = []
        self.mosques = []
        self.universities = []
        self._node_count = 0
        self._way_count = 0
        self._update_interval = 500_000  # Update progress bar every 500K items
    
    def _check_poi(self, tags, lat, lon):
        """Check if a tagged element matches our POI categories."""
        if lat == 0.0 and lon == 0.0:
            return
        
        name = tags.get('name', '')
        brand = tags.get('brand', '').lower()
        name_lower = name.lower()
        amenity = tags.get('amenity', '')
        
        # McDonald's / KFC
        if amenity == 'fast_food':
            if 'mcdonald' in brand or 'mcdonald' in name_lower:
                self.mcdonalds_kfc.append((lat, lon, name, 'McDonalds'))
            elif 'kfc' in brand or 'kfc' in name_lower or 'kentucky' in brand:
                self.mcdonalds_kfc.append((lat, lon, name, 'KFC'))
        
        # Mosques
        if amenity == 'place_of_worship':
            religion = tags.get('religion', '').lower()
            if religion in ('muslim', 'islam'):
                self.mosques.append((lat, lon, name))
        
        # Universities
        if amenity == 'university':
            if name:  # Skip unnamed
                self.universities.append((lat, lon, name))
    
    def node(self, n):
        self._node_count += 1
        if self._node_count % self._update_interval == 0:
            self.pbar.update(self._update_interval)
        
        if n.tags:
            self._check_poi(dict(n.tags), n.location.lat, n.location.lon)
    
    def way(self, w):
        self._way_count += 1
        if self._way_count % 100_000 == 0:
            self.pbar.update(100_000)
        
        if w.tags:
            tags = dict(w.tags)
            amenity = tags.get('amenity', '')
            if amenity in ('fast_food', 'place_of_worship', 'university'):
                try:
                    # Use centroid of way nodes
                    nodes = list(w.nodes)
                    if nodes:
                        lats = [n.location.lat for n in nodes if n.location.valid()]
                        lons = [n.location.lon for n in nodes if n.location.valid()]
                        if lats and lons:
                            lat = sum(lats) / len(lats)
                            lon = sum(lons) / len(lons)
                            self._check_poi(tags, lat, lon)
                except Exception:
                    pass


def extract_pois():
    print("\n" + "=" * 70)
    print("PHASE 2: OSM PBF POI Extraction")
    print("=" * 70)
    
    file_size = os.path.getsize(PBF_PATH)
    # UK PBF has ~600M nodes + ~60M ways. Estimate total elements.
    est_elements = 700_000_000
    
    print(f"  File: {PBF_PATH}")
    print(f"  Size: {file_size / 1024 / 1024 / 1024:.2f} GB")
    print(f"  Estimated elements: ~{est_elements:,}")
    print()
    
    with tqdm(total=est_elements, desc="  Scanning PBF", unit=" elements",
              bar_format='{l_bar}{bar:40}{r_bar}',
              dynamic_ncols=True, file=sys.stdout) as pbar:
        extractor = POIExtractor(pbar)
        extractor.apply_file(PBF_PATH, locations=True)
        # Final update
        remaining = (extractor._node_count + extractor._way_count) - pbar.n
        if remaining > 0:
            pbar.update(remaining)
    
    print(f"\n  Results:")
    print(f"    Nodes scanned:   {extractor._node_count:,}")
    print(f"    Ways scanned:    {extractor._way_count:,}")
    print(f"    McDonald's/KFC:  {len(extractor.mcdonalds_kfc)}")
    print(f"    Mosques:         {len(extractor.mosques)}")
    print(f"    Universities:    {len(extractor.universities)}")
    
    # Save to CSV for later ingestion
    if extractor.mcdonalds_kfc:
        df = pd.DataFrame(extractor.mcdonalds_kfc, columns=['lat', 'lon', 'name', 'brand'])
        df.to_csv(OUT_DIR / 'mcdonalds_kfc.csv', index=False)
        print(f"\n  Saved: {OUT_DIR / 'mcdonalds_kfc.csv'}")
    
    if extractor.mosques:
        df = pd.DataFrame(extractor.mosques, columns=['lat', 'lon', 'name'])
        df.to_csv(OUT_DIR / 'mosques.csv', index=False)
        print(f"  Saved: {OUT_DIR / 'mosques.csv'}")
    
    if extractor.universities:
        df = pd.DataFrame(extractor.universities, columns=['lat', 'lon', 'name'])
        df.to_csv(OUT_DIR / 'universities.csv', index=False)
        print(f"  Saved: {OUT_DIR / 'universities.csv'}")
    
    return extractor


if __name__ == "__main__":
    validate_rv()
    extract_pois()
    print("\n" + "=" * 70)
    print("RESEARCH COMPLETE.")
    print("=" * 70)
