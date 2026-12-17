
import sqlite3
import pandas as pd
import numpy as np
from scipy.spatial import cKDTree
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import time

DB_PATH = Path('d:/Location-Analyzer-Prediction-/data/uk_data/uk_master.db')
BATCH_SIZE = 200000 
NUM_WORKERS = 8 # Adjust based on CPU

def latlon_to_xyz(lat, lon):
    """Convert lat/lon (degrees) to 3D Cartesian coordinates on unit sphere."""
    lat_rad = np.radians(lat)
    lon_rad = np.radians(lon)
    x = np.cos(lat_rad) * np.cos(lon_rad)
    y = np.cos(lat_rad) * np.sin(lon_rad)
    z = np.sin(lat_rad)
    return np.column_stack((x, y, z))

def xyz_to_miles(d):
    """Convert Euclidean distance on unit sphere to surface distance in miles."""
    # d^2 = 2 - 2cos(theta) => cos(theta) = 1 - d^2/2
    # Ensure d is within [0, 2] to avoid nan in acos
    d = np.clip(d, 0, 2)
    theta = np.arccos(1 - (d**2) / 2)
    return theta * 3958.8

def process_batch(batch_data, trees_xyz):
    """Worker function to compute distances for a batch of postcodes."""
    postcodes, lats, lons = zip(*batch_data)
    query_xyz = latlon_to_xyz(lats, lons)
    
    results = []
    # Compute for each tree
    for tree in trees_xyz:
        dist, _ = tree.query(query_xyz, k=1)
        results.append(xyz_to_miles(dist))
    
    # zip back with postcodes
    return list(zip(postcodes, *results))

def compute_distances():
    print("Starting Phase 3: Postcode Distance Computation (Multiprocessing)...")
    print("=" * 70)
    start_time = time.time()
    
    conn = sqlite3.connect(DB_PATH)
    
    # 1. Load POIs
    print("  Loading POI coordinates into memory...")
    pois = {
        'mcd_kfc': "SELECT latitude, longitude FROM poi_mcdonalds_kfc",
        'mosque': "SELECT latitude, longitude FROM poi_mosques",
        'uni': "SELECT latitude, longitude FROM poi_universities",
        # Transport nodes (Rail/Metro/Tram) - Filtering for high-capacity nodes
        'station': "SELECT latitude, longitude FROM transport_nodes WHERE stop_type IN ('RLY', 'MET', 'PLT', 'TMU')"
    }
    
    trees = []
    for key, query in pois.items():
        df_poi = pd.read_sql_query(query, conn)
        xyz = latlon_to_xyz(df_poi['latitude'], df_poi['longitude'])
        trees.append(cKDTree(xyz))
        print(f"    - Built KDTree for {key} ({len(df_poi)} points)")
        
    # 2. Prepare Target Table
    conn.execute("DROP TABLE IF EXISTS postcode_distances")
    conn.execute("""
        CREATE TABLE postcode_distances (
            postcode_clean TEXT PRIMARY KEY,
            distance_to_mcdonalds_kfc_mi REAL,
            distance_to_mosque_mi REAL,
            distance_to_university_mi REAL,
            distance_to_nearest_station_mi REAL
        )
    """)
    
    # 3. Fetch all postcodes (Unique ones only)
    print("  Fetching 2.7M unique postcodes from index...")
    cursor = conn.cursor()
    cursor.execute("""
        SELECT postcode_clean, MAX(latitude), MAX(longitude) 
        FROM postcode_index 
        WHERE latitude IS NOT NULL AND longitude IS NOT NULL 
        GROUP BY 1
    """)
    
    # 4. Multiprocessing Loop
    print(f"  Starting Parallel Processing ({NUM_WORKERS} workers, Batch: {BATCH_SIZE})...")
    
    with ProcessPoolExecutor(max_workers=NUM_WORKERS) as executor:
        futures = []
        batch = []
        total_processed = 0
        total_expected = 2720556
        
        while True:
            row = cursor.fetchone()
            if row:
                batch.append(row)
            
            if len(batch) >= BATCH_SIZE or (not row and batch):
                futures.append(executor.submit(process_batch, batch, trees))
                batch = []
                
            if not row:
                break
                
        # Insert results as they complete
        for future in futures:
            res = future.result()
            conn.executemany("INSERT INTO postcode_distances VALUES (?, ?, ?, ?, ?)", res)
            total_processed += len(res)
            print(f"    - Processed {total_processed:,} / {total_expected:,} postcodes...")
            conn.commit()

    conn.execute("CREATE INDEX idx_pc_dist ON postcode_distances (postcode_clean)")
    conn.commit()
    conn.close()
    
    elapsed = time.time() - start_time
    print(f"\n  ✅ Computation Complete in {elapsed/60:.2f} minutes.")

if __name__ == "__main__":
    compute_distances()
