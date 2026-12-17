
import os
import csv
import sqlite3
import sqlalchemy
from pathlib import Path
from sqlalchemy import text
from location_analyzer.data.database import create_db_engine
from location_analyzer.logging_config import get_logger

logger = get_logger(__name__)

NSPL_PATH = r"d:\Location-Analyzer-Prediction-\data\uk_data\NSPL_2021_NOV_2024\Data\NSPL21_NOV_2024_UK.csv"
BATCH_SIZE = 50000

# Mapping from NSPL 'ctry' code to string names
COUNTRY_MAP = {
    'E92000001': 'England',
    'W92000001': 'Wales',
    'S92000003': 'Scotland',
    'N92000002': 'Northern Ireland',
    'L92000001': 'Channel Islands',
    'M92000001': 'Isle of Man'
}

def ingest_master_uk():
    """Ingest 2.5 million postcodes from Nov 2024 NSPL CSV."""
    if not os.path.exists(NSPL_PATH):
        logger.error(f"NSPL file not found at {NSPL_PATH}")
        return

    engine = create_db_engine()
    logger.info("Starting Master UK Ingestion (Nov 2024)...")

    count = 0
    batch = []

    with open(NSPL_PATH, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        
        # NSPL Columns: pcds (postcode), lat, long, ctry, oslaua (LA)
        for row in reader:
            postcode = row.get('pcds', '').strip()
            if not postcode:
                continue

            lat = row.get('lat')
            lon = row.get('long')
            ctry_code = row.get('ctry')
            country = COUNTRY_MAP.get(ctry_code, 'Unknown')
            
            # Simple outcode extraction (e.g. "B1 1BB" -> "B1")
            outercode = postcode.split(' ')[0] if ' ' in postcode else postcode[:-3]

            batch.append({
                "postcode": postcode,
                "outercode": outercode,
                "latitude": float(lat) if lat else None,
                "longitude": float(lon) if lon else None
            })

            count += 1
            if len(batch) >= BATCH_SIZE:
                _commit_batch(engine, batch)
                batch = []
                logger.info(f"Ingested {count} postcodes...")

        # Final batch
        if batch:
            _commit_batch(engine, batch)
            logger.info(f"Ingested {count} postcodes total.")

    logger.info("Master UK Ingestion Complete.")

def _commit_batch(engine, batch):
    with engine.begin() as conn:
        conn.execute(
            text("""
                INSERT INTO postcodes (postcode, outercode, latitude, longitude)
                VALUES (:postcode, :outercode, :latitude, :longitude)
                ON CONFLICT(postcode) DO UPDATE SET
                    latitude = excluded.latitude,
                    longitude = excluded.longitude,
                    outercode = excluded.outercode
            """),
            batch
        )

if __name__ == "__main__":
    ingest_master_uk()
