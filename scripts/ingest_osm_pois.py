
import pandas as pd
import sqlite3
from pathlib import Path

DB_PATH = Path('d:/Location-Analyzer-Prediction-/data/uk_data/uk_master.db')
EXTRACT_DIR = Path('d:/Location-Analyzer-Prediction-/data/uk_data/osm_extracts')

def ingest_pois():
    print("Starting Phase 2: OSM POI Ingestion...")
    print("=" * 70)
    
    conn = sqlite3.connect(DB_PATH)
    
    poi_files = {
        'poi_mcdonalds_kfc': 'mcdonalds_kfc.csv',
        'poi_mosques': 'mosques.csv',
        'poi_universities': 'universities.csv'
    }
    
    for table_name, file_name in poi_files.items():
        csv_path = EXTRACT_DIR / file_name
        if not csv_path.exists():
            print(f"  Warning: {csv_path} not found. Skipping.")
            continue
            
        print(f"  Ingesting {file_name} into {table_name}...")
        df = pd.read_csv(csv_path)
        
        # Drop existing table if it exists (fresh ingest)
        conn.execute(f"DROP TABLE IF EXISTS {table_name}")
        
        # Load data
        df.to_sql(table_name, conn, index=False)
        
        # RENAME columns to standard before indexing
        if 'lat' in df.columns:
            conn.execute(f"ALTER TABLE {table_name} RENAME COLUMN lat TO latitude")
        if 'lon' in df.columns:
            conn.execute(f"ALTER TABLE {table_name} RENAME COLUMN lon TO longitude")
            
        # Create spatial index (latitude/longitude)
        conn.execute(f"CREATE INDEX idx_{table_name}_geo ON {table_name} (latitude, longitude)")
            
        print(f"  ✅ Ingested {len(df)} records into {table_name}.")
        
    conn.commit()
    conn.close()
    print("  All POI tables ready.")

if __name__ == "__main__":
    ingest_pois()
