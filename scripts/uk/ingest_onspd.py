import os
import zipfile
import pandas as pd
import sqlite3
import logging
from typing import List, Optional

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s | %(levelname)-8s | %(message)s'
)
logger = logging.getLogger(__name__)

# Paths
BASE_DIR = r"d:\Location-Analyzer-Prediction-"
DATA_DIR = os.path.join(BASE_DIR, "data", "uk_data")
ZIP_PATH = os.path.join(DATA_DIR, "onspd.zip")
EXTRACT_DIR = os.path.join(DATA_DIR, "onspd_raw")
MASTER_DB_PATH = os.path.join(DATA_DIR, "uk_master.db")

# ONSPD Columns of Interest (November 2025 format)
# pcds: Postcode (e.g., M1  1AF - 7/8 characters)
# lat: Latitude
# long: Longitude
# oa21: Census 2021 Output Area (England/Wales)
# lsoa21: Census 2021 LSOA
# msoa21: Census 2021 MSOA
# oslaua: Local Authority District (LAD)

COLS = ["pcds", "lat", "long", "oa21cd", "lsoa21cd", "msoa21cd", "lad25cd"]

def ingest_onspd():
    if not os.path.exists(ZIP_PATH):
        logger.error(f"ONSPD ZIP file not found at {ZIP_PATH}")
        return

    # 1. Extract ZIP
    if not os.path.exists(EXTRACT_DIR):
        logger.info(f"Extracting {ZIP_PATH} to {EXTRACT_DIR}...")
        with zipfile.ZipFile(ZIP_PATH, 'r') as zip_ref:
            zip_ref.extractall(EXTRACT_DIR)
    
    # 2. Find the Data CSV
    # Usually located in Data/ or a similar subfolder
    csv_files = []
    for root, dirs, files in os.walk(EXTRACT_DIR):
        for file in files:
            if file.endswith(".csv") and "ONSPD" in file:
                csv_files.append(os.path.join(root, file))
    
    if not csv_files:
        logger.error("No ONSPD CSV files found in the extracted directory.")
        return

    logger.info(f"Found {len(csv_files)} potential CSV files.")

    # 3. Connect to SQLite Master DB
    conn = sqlite3.connect(MASTER_DB_PATH)
    
    try:
        for csv_path in csv_files:
            logger.info(f"Processing {os.path.basename(csv_path)}...")
            
            # Use chunks to save memory
            chunk_size = 50000
            for i, chunk in enumerate(pd.read_csv(csv_path, usecols=COLS, low_memory=False, chunksize=chunk_size)):
                # Clean postcodes (remove spaces for searching parity)
                chunk['postcode_clean'] = chunk['pcds'].str.replace(' ', '', regex=False)
                
                # Rename columns to match our resolver expectations
                chunk = chunk.rename(columns={
                    "lat": "latitude",
                    "long": "longitude",
                    "oa21cd": "oa21",
                    "lsoa21cd": "lsoa21",
                    "msoa21cd": "msoa21",
                    "lad25cd": "lad_code"
                })
                
                # Write to SQLite
                chunk.to_sql("postcode_index", conn, if_exists="append" if (i > 0 or csv_path != csv_files[0]) else "replace", index=False)
                
                if i % 10 == 0:
                    logger.info(f"  Processed { (i+1) * chunk_size } rows...")

        # 4. Create Indexes for performance
        logger.info("Creating indexes on postcode_index...")
        conn.execute("CREATE INDEX idx_postcode ON postcode_index (postcode_clean)")
        conn.execute("CREATE INDEX idx_oa21 ON postcode_index (oa21)")
        
        logger.info("Successfully ingested ONSPD into Master DB.")
        
    except Exception as e:
        logger.error(f"Ingestion failed: {e}")
    finally:
        conn.close()

if __name__ == "__main__":
    ingest_onspd()
