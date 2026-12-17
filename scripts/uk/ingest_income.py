import pandas as pd
import sqlite3
import os
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s | %(levelname)-8s | %(message)s')
logger = logging.getLogger(__name__)

BASE_DIR = r"d:\Location-Analyzer-Prediction-"
DATA_DIR = os.path.join(BASE_DIR, "data", "uk_data")
XLSX_PATH = os.path.join(DATA_DIR, "datasetfinal.xlsx")
MASTER_DB_PATH = os.path.join(DATA_DIR, "uk_master.db")

def ingest_msoa_income():
    logger.info(f"Reading MSOA income from {XLSX_PATH}...")
    
    try:
        # Header is at Index 3 (Row 4), Data at Index 4 (Row 5)
        # However, it's safer to just load data and rename columns
        df = pd.read_excel(XLSX_PATH, sheet_name='Total annual income', skiprows=4, header=None)
        
        # Column 0: MSOA code, Column 6: Total annual income (£)
        df_final = df[[0, 6]].copy()
        df_final.columns = ['msoa_code', 'total_annual_income']
        
        # Drop any rows with null msoa_code or non-numeric income
        df_final = df_final.dropna(subset=['msoa_code'])
        df_final['total_annual_income'] = pd.to_numeric(df_final['total_annual_income'], errors='coerce')
        df_final = df_final.dropna(subset=['total_annual_income'])
        
        logger.info(f"Loaded {len(df_final)} MSOA income records.")
        
        conn = sqlite3.connect(MASTER_DB_PATH)
        
        # Drop if exists and create new table
        conn.execute("DROP TABLE IF EXISTS msoa_income")
        df_final.to_sql("msoa_income", conn, if_exists="replace", index=False)
        
        # Create index for fast lookup
        conn.execute("CREATE UNIQUE INDEX idx_msoa_income ON msoa_income (msoa_code)")
        
        conn.commit()
        conn.close()
        logger.info("Successfully ingested MSOA income into uk_master.db")
        
    except Exception as e:
        logger.error(f"Failed to ingest MSOA income: {e}", exc_info=True)

if __name__ == "__main__":
    ingest_msoa_income()
