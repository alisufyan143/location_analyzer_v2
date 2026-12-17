import sqlite3
import csv
import logging
import os
from pathlib import Path
from typing import List, Dict, Any, Union

# Setup Logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)

DB_PATH = r"d:\Location-Analyzer-Prediction-\data\uk_data\uk_master.db"
SCOTTISH_DATA_DIR = Path(r"d:\Location-Analyzer-Prediction-\data\scottish_data")

TABLES = {
    "scot_postcode_index": """
        CREATE TABLE IF NOT EXISTS scot_postcode_index (
            postcode_clean TEXT PRIMARY KEY,
            dz2022 TEXT,
            dz11 TEXT
        );
    """,
    "scot_simd_indicators": """
        CREATE TABLE IF NOT EXISTS scot_simd_indicators (
            data_zone TEXT PRIMARY KEY,
            total_population INTEGER,
            working_age_population INTEGER,
            income_rate REAL,
            employment_rate REAL,
            employment_count INTEGER,
            pt_retail REAL,
            pt_gp REAL
        );
    """,
    "scot_simd_ranks": """
        CREATE TABLE IF NOT EXISTS scot_simd_ranks (
            data_zone TEXT PRIMARY KEY,
            simd_rank INTEGER,
            country_decile INTEGER
        );
    """,
    "scot_income": """
        CREATE TABLE IF NOT EXISTS scot_income (
            data_zone TEXT PRIMARY KEY,
            weekly_median_income REAL,
            households INTEGER
        );
    """,
    "scot_census": """
        CREATE TABLE IF NOT EXISTS scot_census (
            dz2022 TEXT PRIMARY KEY,
            pop INTEGER, white INTEGER, white_british INTEGER, white_irish INTEGER,
            indian INTEGER, pakistani INTEGER, bangladeshi INTEGER, chinese INTEGER,
            mixed INTEGER, arab INTEGER,
            rel_christian INTEGER, rel_buddhist INTEGER, rel_hindu INTEGER,
            rel_jewish INTEGER, muslim INTEGER, rel_sikh INTEGER, rel_none INTEGER, rel_ns INTEGER,
            age_20_39 INTEGER, age_40_59 INTEGER, age_60_79 INTEGER, age_80_plus INTEGER,
            edu_degree INTEGER, edu_fe INTEGER, edu_upper INTEGER, edu_lower INTEGER, edu_none INTEGER,
            ab INTEGER, c1c2 INTEGER, de INTEGER, t16 INTEGER,
            occ_inter INTEGER, occ_routine INTEGER, occ_never INTEGER, occ_student INTEGER
        );
    """,
    "scot_stations": """
        CREATE TABLE IF NOT EXISTS scot_stations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            lat REAL,
            lng REAL,
            type TEXT
        );
    """,
}

def numeric_safe(v: Any, default: Union[int, float] = 0.0) -> float:
    """Robustly handles Scottish suppression markers (*, -, empty)."""
    if v is None: return float(default)
    s = str(v).strip()
    if s in ["*", "-", ""]: return float(default)
    try:
        # Handle commas like '1,234'
        return float(s.replace(",", ""))
    except ValueError:
        return float(default)

def setup_database(cursor):
    # DROP FIRST to ensure clean slate as per user command
    for table_name in TABLES.keys():
        cursor.execute(f"DROP TABLE IF EXISTS {table_name}")
        
    for table_name, schema in TABLES.items():
        logger.info(f"Creating table {table_name}...")
        cursor.execute(schema)
    
    # Indices
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_scot_pc ON scot_postcode_index(postcode_clean);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_scot_station_geo ON scot_stations(lat, lng);")

def ingest_sspl(cursor):
    path = SCOTTISH_DATA_DIR / "sspl-2026-1" / "SingleRecord.csv"
    logger.info(f"Ingesting SSPL from {path}...")
    
    if not path.exists():
        logger.error(f"SSPL file not found at {path}")
        return

    count = 0
    with open(path, "r", encoding="utf-8-sig") as f:
        reader = csv.reader(f)
        next(reader) # skip headers
        
        batch = []
        for row in reader:
            if not row or len(row) < 14: continue
            
            pc = row[0].replace(" ", "").upper()
            dz22 = row[12]
            dz11 = row[13]
            
            if not pc or not dz22: continue
            
            batch.append((pc, dz22, dz11))
            count += 1
            
            if len(batch) >= 10000:
                cursor.executemany("INSERT INTO scot_postcode_index VALUES (?, ?, ?)", batch)
                batch = []
        
        if batch:
            cursor.executemany("INSERT INTO scot_postcode_index VALUES (?, ?, ?)", batch)

    logger.info(f"Ingested {count} SSPL records.")

def ingest_simd_indicators(cursor):
    path = SCOTTISH_DATA_DIR / "simd_2020v2_indicators.csv"
    logger.info(f"Ingesting SIMD Indicators from {path}...")
    
    if not path.exists():
        logger.error(f"SIMD Indicators file not found at {path}")
        return

    count = 0
    with open(path, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        batch = []
        for r in reader:
            dz = r.get("Data_Zone")
            if not dz: continue
            
            # Use numeric_safe for ALL float/int conversions
            pop = int(numeric_safe(r.get("Total_population", 0)))
            wa_pop = int(numeric_safe(r.get("Working_age_population", 0)))
            inc_rate = numeric_safe(r.get("Income_rate", 0))
            emp_rate = numeric_safe(r.get("Employment_rate", 0))
            emp_count = int(numeric_safe(r.get("Employment_count", 0)))
            pt_retail = numeric_safe(r.get("PT_retail", 0))
            pt_gp = numeric_safe(r.get("PT_GP", 0))
            
            batch.append((dz, pop, wa_pop, inc_rate, emp_rate, emp_count, pt_retail, pt_gp))
            count += 1
            
            if len(batch) >= 1000:
                cursor.executemany("INSERT INTO scot_simd_indicators VALUES (?,?,?,?,?,?,?,?)", batch)
                batch = []
        
        if batch:
            cursor.executemany("INSERT INTO scot_simd_indicators VALUES (?,?,?,?,?,?,?,?)", batch)

    logger.info(f"Ingested {count} SIMD indicators.")

def ingest_simd_ranks(cursor):
    path = SCOTTISH_DATA_DIR / "simd_2020v2.csv"
    logger.info(f"Ingesting SIMD Ranks from {path}...")
    
    if not path.exists():
        logger.error(f"SIMD Ranks file not found at {path}")
        return

    count = 0
    with open(path, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        batch = []
        for r in reader:
            dz = r.get("DataZone")
            if not dz: continue
            
            rank = int(numeric_safe(r.get("SIMD2020v2_Rank", 0)))
            decile = int(numeric_safe(r.get("SIMD2020V2CountryDecile", 0)))
            
            batch.append((dz, rank, decile))
            count += 1
            
            if len(batch) >= 1000:
                cursor.executemany("INSERT INTO scot_simd_ranks VALUES (?,?,?)", batch)
                batch = []
        
        if batch:
            cursor.executemany("INSERT INTO scot_simd_ranks VALUES (?,?,?)", batch)

    logger.info(f"Ingested {count} SIMD ranks.")

def ingest_income(cursor):
    path = SCOTTISH_DATA_DIR / "scotland_household_income_2018.csv"
    logger.info(f"Ingesting Income from {path}...")
    
    if not path.exists():
        logger.error(f"Income file not found at {path}")
        return

    count = 0
    with open(path, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        batch = []
        for r in reader:
            dz = r.get("Data_Zone")
            if not dz: continue
            
            income = numeric_safe(r.get("Weekly_Median_Income", 0))
            households = int(numeric_safe(r.get("Households", 0)))
            
            batch.append((dz, income, households))
            count += 1
            
            if len(batch) >= 1000:
                cursor.executemany("INSERT INTO scot_income VALUES (?,?,?)", batch)
                batch = []
        
        if batch:
            cursor.executemany("INSERT INTO scot_income VALUES (?,?,?)", batch)

    logger.info(f"Ingested {count} Income records.")

def ingest_census(cursor):
    logger.info("Ingesting Census 2022 (pre-aggregating)...")
    census = {}
    
    files = {
        "eth": "Table UV201 - Ethnic group.csv",
        "rel": "Table UV205 - Religion.csv",
        "sec": "Table UV607 - National Statistics Socio-economic Classification (NS-SeC).csv",
        "age": "Table UV102b - Age (20) by sex.csv",
        "edu": "Table UV501 - Highest level of qualification.csv",
    }
    
    for key, fname in files.items():
        path = SCOTTISH_DATA_DIR / "Datazone2022" / fname
        if not path.exists():
            logger.error(f"Census file {fname} not found!")
            continue
            
        logger.info(f"Processing {fname}...")
        with open(path, "r", encoding="utf-8-sig") as f:
            reader = csv.reader(f)
            for r in reader:
                if not r or len(r) < 3: continue
                dz = r[0].strip()
                if not dz.startswith("S01"): continue
                
                if dz not in census: 
                    census[dz] = {
                        "pop":0, "white":0, "white_british":0, "white_irish":0,
                        "indian":0, "pakistani":0, "bangladeshi":0, "chinese":0, "mixed":0, "arab":0,
                        "rel_christian":0, "rel_buddhist":0, "rel_hindu":0, "rel_jewish":0, "muslim":0, "rel_sikh":0, "rel_none":0, "rel_ns":0,
                        "age_20_39":0, "age_40_59":0, "age_60_79":0, "age_80_plus":0,
                        "edu_degree":0, "edu_fe":0, "edu_upper":0, "edu_lower":0, "edu_none":0,
                        "ab":0, "c1c2":0, "de":0, "t16":0,
                        "occ_inter":0, "occ_routine":0, "occ_never":0, "occ_student":0
                    }
                
                cat, val_str = r[1].strip(), r[-1].replace("-","0").replace(",","")
                val = int(numeric_safe(val_str))
                
                if key == "eth":
                    if "All People" in cat: census[dz]["pop"] = val
                    elif cat == "White: Total": census[dz]["white"] = val
                    elif any(x in cat for x in ["White: Scottish", "White: Other British"]): census[dz]["white_british"] += val
                    elif cat == "White: Irish": census[dz]["white_irish"] = val
                    elif "Indian" in cat:      census[dz]["indian"] = val
                    elif "Pakistani" in cat:   census[dz]["pakistani"] = val
                    elif "Bangladeshi" in cat: census[dz]["bangladeshi"] = val
                    elif "Chinese" in cat:     census[dz]["chinese"] = val
                    elif "Mixed" in cat:       census[dz]["mixed"] = val
                    elif "Arab" in cat:        census[dz]["arab"] = val
                
                elif key == "rel":
                    if cat == "Christian": census[dz]["rel_christian"] = val
                    elif cat == "Buddhist": census[dz]["rel_buddhist"] = val
                    elif cat == "Hindu": census[dz]["rel_hindu"] = val
                    elif cat == "Jewish": census[dz]["rel_jewish"] = val
                    elif cat == "Muslim": census[dz]["muslim"] = val
                    elif cat == "Sikh": census[dz]["rel_sikh"] = val
                    elif cat == "No religion": census[dz]["rel_none"] = val
                    elif cat == "Not answered": census[dz]["rel_ns"] = val
                
                elif key == "sec":
                    if "All people aged 16 and over" in cat: census[dz]["t16"] = val
                    elif any(x in cat for x in ["L1:", "L2:", "L3:", "L4:", "L5:", "L6:"]): census[dz]["ab"] += val
                    elif "L7 Intermediate" in cat: census[dz]["occ_inter"] += val; census[dz]["c1c2"] += val
                    elif any(x in cat for x in ["L8:", "L9:", "L10:", "L11:"]): census[dz]["c1c2"] += val
                    elif any(x in cat for x in ["L12:", "L13:"]): census[dz]["occ_routine"] += val; census[dz]["de"] += val
                    elif "L14" in cat: census[dz]["occ_never"] += val; census[dz]["de"] += val
                    elif "L15" in cat: census[dz]["occ_student"] = val
                
                elif key == "age":
                    if r[2] != "All people": continue
                    if any(x in cat for x in ["20 - 24", "25 - 29", "30 - 34", "35 - 39"]): census[dz]["age_20_39"] += val
                    elif any(x in cat for x in ["40 - 44", "45 - 49", "50 - 54", "55 - 59"]): census[dz]["age_40_59"] += val
                    elif any(x in cat for x in ["60 - 64", "65 - 69", "70 - 74", "75 - 79"]): census[dz]["age_60_79"] += val
                    elif any(x in cat for x in ["80", "85", "90"]): census[dz]["age_80_plus"] += val

                elif key == "edu":
                    if "Degree level" in cat: census[dz]["edu_degree"] = val
                    elif "Further Education" in cat: census[dz]["edu_fe"] = val
                    elif "Upper school" in cat: census[dz]["edu_upper"] = val
                    elif "Lower school" in cat: census[dz]["edu_lower"] = val
                    elif "No qualifications" in cat: census[dz]["edu_none"] = val

    logger.info(f"Inserting {len(census)} census records...")
    batch = []
    for dz, d in census.items():
        batch.append((
            dz, d["pop"], d["white"], d["white_british"], d["white_irish"],
            d["indian"], d["pakistani"], d["bangladeshi"], d["chinese"], d["mixed"], d["arab"],
            d["rel_christian"], d["rel_buddhist"], d["rel_hindu"], d["rel_jewish"], d["muslim"], d["rel_sikh"], d["rel_none"], d["rel_ns"],
            d["age_20_39"], d["age_40_59"], d["age_60_79"], d["age_80_plus"],
            d["edu_degree"], d["edu_fe"], d["edu_upper"], d["edu_lower"], d["edu_none"],
            d["ab"], d["c1c2"], d["de"], d["t16"],
            d["occ_inter"], d["occ_routine"], d["occ_never"], d["occ_student"]
        ))
        
        if len(batch) >= 1000:
            cursor.executemany("INSERT INTO scot_census VALUES (" + ",".join(["?"]*36) + ")", batch)
            batch = []
            
    if batch:
        cursor.executemany("INSERT INTO scot_census VALUES (" + ",".join(["?"]*36) + ")", batch)

    logger.info("Census ingestion complete.")

def ingest_stations(cursor):
    path = SCOTTISH_DATA_DIR / "scotland_stations.csv"
    logger.info(f"Ingesting Stations from {path}...")
    
    if not path.exists():
        logger.error(f"Stations file not found at {path}")
        return

    count = 0
    with open(path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        batch = []
        for r in reader:
            try:
                lat = numeric_safe(r.get("Lat"))
                lng = numeric_safe(r.get("Lng"))
                s_type = r.get("Type")
                if lat == 0 or lng == 0: continue
                batch.append((None, lat, lng, s_type))
                count += 1
            except Exception as e:
                logger.warning(f"Failed to parse Station row: {e}")
                
        if batch:
            cursor.executemany("INSERT INTO scot_stations VALUES (?,?,?,?)", batch)

    logger.info(f"Ingested {count} stations.")

def verify_ingestion(cursor):
    logger.info("--- VERIFICATION ---")
    for table in TABLES.keys():
        cursor.execute(f"SELECT COUNT(*) FROM {table}")
        count = cursor.fetchone()[0]
        logger.info(f"Table {table:25}: {count:,} rows")
        if count == 0:
            logger.error(f"❌ Table {table} is EMPTY!")
        else:
            logger.info(f"✅ Table {table} validated.")
            # Check a sample for Nulls in critical columns
            if table == "scot_simd_indicators":
                cursor.execute("SELECT COUNT(*) FROM scot_simd_indicators WHERE total_population IS NULL")
                nulls = cursor.fetchone()[0]
                if nulls > 0: logger.error(f"❌ {nulls} NULLs found in scot_simd_indicators!")

def main():
    if not os.path.exists(DB_PATH):
        logger.error(f"Database not found at {DB_PATH}")
        return

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    try:
        setup_database(cursor)
        
        logger.info("Starting validated ingestion transaction...")
        ingest_sspl(cursor)
        ingest_simd_indicators(cursor)
        ingest_simd_ranks(cursor)
        ingest_income(cursor)
        ingest_census(cursor)
        ingest_stations(cursor)
        
        conn.commit()
        logger.info("Transaction committed successfully.")
        
        verify_ingestion(cursor)
        
    except Exception as e:
        logger.error(f"Ingestion failed: {e}")
        conn.rollback()
    finally:
        conn.close()

if __name__ == "__main__":
    main()
