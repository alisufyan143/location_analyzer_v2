import os
import pandas as pd
import sqlite3
import logging

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s | %(levelname)-8s | %(message)s'
)
logger = logging.getLogger(__name__)

# Paths
BASE_DIR = r"d:\Location-Analyzer-Prediction-"
DATA_DIR = os.path.join(BASE_DIR, "data", "uk_data")
NAPTAN_PATH = os.path.join(DATA_DIR, "natpan_full.csv")
MASTER_DB_PATH = os.path.join(DATA_DIR, "uk_master.db")

# Stop Types of interest:
# RLY: Rail stations
# MET: Tram/Metro stations
# PLT: Underground/Metro platforms
# BCT: Bus stop
# BCS: Bus station
RELEVANT_STOP_TYPES = ["RLY", "MET", "PLT", "BCT", "BCS"]

def ingest_transport():
    if not os.path.exists(NAPTAN_PATH):
        logger.error(f"NaPTAN file not found at {NAPTAN_PATH}")
        return

    conn = sqlite3.connect(MASTER_DB_PATH)
    
    try:
        logger.info("Initializing transport_nodes table...")
        conn.execute("DROP TABLE IF EXISTS transport_nodes")
        conn.execute("""
            CREATE TABLE transport_nodes (
                atco_code TEXT PRIMARY KEY,
                common_name TEXT,
                latitude REAL,
                longitude REAL,
                stop_type TEXT
            )
        """)
        
        logger.info(f"Reading NaPTAN data from {NAPTAN_PATH}...")
        
        # Use chunked reading to handle large file
        chunk_size = 50000
        total_ingested = 0
        
        cols = ["ATCOCode", "CommonName", "Latitude", "Longitude", "StopType"]
        
        for chunk in pd.read_csv(NAPTAN_PATH, usecols=cols, chunksize=chunk_size, low_memory=False):
            # Filter for relevant stop types
            # chunk = chunk[chunk['StopType'].isin(RELEVANT_STOP_TYPES)] # Keeping all for now to be safe, can filter later
            
            # Rename for DB
            chunk = chunk.rename(columns={
                "ATCOCode": "atco_code",
                "CommonName": "common_name",
                "Latitude": "latitude",
                "Longitude": "longitude",
                "StopType": "stop_type"
            })
            
            # Clean up: Drop rows with missing lat/long
            chunk = chunk.dropna(subset=["latitude", "longitude"])
            
            chunk.to_sql("transport_nodes", conn, if_exists="append", index=False)
            total_ingested += len(chunk)
            # logger.info(f"  Ingested {total_ingested} nodes...")

        logger.info("Creating spatial and type indexes...")
        conn.execute("CREATE INDEX idx_transport_coords ON transport_nodes (latitude, longitude)")
        conn.execute("CREATE INDEX idx_transport_type ON transport_nodes (stop_type)")
        
        conn.commit()
        logger.info(f"Successfully ingested {total_ingested} transport nodes into Master DB.")

    except Exception as e:
        logger.error(f"Transport ingestion failed: {e}")
        conn.rollback()
    finally:
        conn.close()

if __name__ == "__main__":
    ingest_transport()
