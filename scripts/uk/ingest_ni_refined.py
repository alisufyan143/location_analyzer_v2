import sqlite3
import pandas as pd
import os
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s | %(levelname)-8s | %(message)s')
logger = logging.getLogger(__name__)

DB_PATH = r"d:\Location-Analyzer-Prediction-\data\uk_data\uk_master.db"
NI_RAW_DIR = r"d:\Location-Analyzer-Prediction-\data\uk_data\ni_raw"

def ingest_ni_all():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    logger.info("Re-initializing ni_census_data with corrected logic...")
    cursor.execute("DROP TABLE IF EXISTS ni_census_data")
    cursor.execute("""
        CREATE TABLE ni_census_data (
            dz_code TEXT PRIMARY KEY,
            population INTEGER,
            households INTEGER,
            white INTEGER,
            non_white INTEGER,
            muslim INTEGER,
            total_rel INTEGER,
            working INTEGER,
            unemployed INTEGER,
            total_eco INTEGER,
            ab INTEGER,
            c1c2 INTEGER,
            de INTEGER
        )
    """)

    # 2. Population (XLSX)
    logger.info("Loading Population...")
    df_pop = pd.read_excel(os.path.join(NI_RAW_DIR, "phase1", "census-2021-ms-a01.xlsx"), sheet_name="DZ", skiprows=5)
    df_pop = df_pop[['Geography Code', 'All usual residents']].rename(columns={'Geography Code': 'dz_code', 'All usual residents': 'population'})
    df_pop.to_sql('tmp_pop', conn, if_exists='replace', index=False)
    cursor.execute("INSERT INTO ni_census_data (dz_code, population) SELECT dz_code, population FROM tmp_pop")

    # 3. Households (XLSX)
    logger.info("Loading Households...")
    df_hh = pd.read_excel(os.path.join(NI_RAW_DIR, "phase1", "census-2021-ms-e01.xlsx"), sheet_name="DZ", skiprows=5)
    df_hh = df_hh[['Geography code', 'All households']].rename(columns={'Geography code': 'dz_code', 'All households': 'households'})
    df_hh.to_sql('tmp_hh', conn, if_exists='replace', index=False)
    cursor.execute("UPDATE ni_census_data SET households = (SELECT households FROM tmp_hh WHERE tmp_hh.dz_code = ni_census_data.dz_code)")

    # 4. Ethnicity (CSV)
    logger.info("Processing Ethnicity...")
    df_eth = pd.read_csv(os.path.join(NI_RAW_DIR, "ethnicity_dz.csv"))
    # Map into 'White' or 'Non-White'
    df_eth['Category'] = df_eth['Ethnic Group Label'].apply(lambda x: 'white' if str(x).lower() == 'white' else 'non_white')
    df_eth_grouped = df_eth.groupby(['Census 2021 Data Zone Code', 'Category'])['Count'].sum().unstack(fill_value=0).reset_index()
    df_eth_grouped.to_sql('tmp_eth', conn, if_exists='replace', index=False)
    cursor.execute("""
        UPDATE ni_census_data SET 
            white = (SELECT white FROM tmp_eth WHERE tmp_eth."Census 2021 Data Zone Code" = ni_census_data.dz_code),
            non_white = (SELECT non_white FROM tmp_eth WHERE tmp_eth."Census 2021 Data Zone Code" = ni_census_data.dz_code)
    """)

    # 5. Religion (CSV)
    logger.info("Processing Religion...")
    df_rel = pd.read_csv(os.path.join(NI_RAW_DIR, "religion_dz.csv"))
    # Map to Muslim
    df_rel['Category'] = df_rel['Religion - 8 Categories Label'].apply(lambda x: 'muslim' if 'muslim' in str(x).lower() else ('religion_not_stated' if 'not stated' in str(x).lower() else 'other'))
    df_rel_grouped = df_rel.groupby(['Census 2021 Data Zone Code', 'Category'])['Count'].sum().unstack(fill_value=0).reset_index()
    # Need total religion count (excluding 'Religion not stated' if we want % of people who answered, but English census usually uses Total Population or all answers).
    # We'll use total including all for the denominator for now to match the English "total_rel" column meaning.
    df_rel_total = df_rel.groupby('Census 2021 Data Zone Code')['Count'].sum().reset_index().rename(columns={'Count': 'total_rel'})
    df_rel_total.to_sql('tmp_rel_tot', conn, if_exists='replace', index=False)
    df_rel_grouped.to_sql('tmp_rel', conn, if_exists='replace', index=False)
    cursor.execute("""
        UPDATE ni_census_data SET 
            muslim = (SELECT IFNULL(muslim, 0) FROM tmp_rel WHERE tmp_rel."Census 2021 Data Zone Code" = ni_census_data.dz_code),
            total_rel = (SELECT total_rel FROM tmp_rel_tot WHERE tmp_rel_tot."Census 2021 Data Zone Code" = ni_census_data.dz_code)
    """)

    # 6. Labour (CSV)
    logger.info("Processing Labour...")
    df_lab = pd.read_csv(os.path.join(NI_RAW_DIR, "labour_dz.csv"))
    df_lab['Category'] = df_lab['Economic Activity Label'].apply(lambda x: 'working' if 'In employment' in str(x) else 'unemployed' if 'Unemployed' in str(x) else 'inactive')
    df_lab_grouped = df_lab.groupby(['Census 2021 Data Zone Code', 'Category'])['Count'].sum().unstack(fill_value=0).reset_index()
    df_lab_grouped['total_eco'] = df_lab_grouped.get('working', 0) + df_lab_grouped.get('unemployed', 0) + df_lab_grouped.get('inactive', 0)
    df_lab_grouped.to_sql('tmp_lab', conn, if_exists='replace', index=False)
    cursor.execute("""
        UPDATE ni_census_data SET 
            working = (SELECT working FROM tmp_lab WHERE tmp_lab."Census 2021 Data Zone Code" = ni_census_data.dz_code),
            unemployed = (SELECT unemployed FROM tmp_lab WHERE tmp_lab."Census 2021 Data Zone Code" = ni_census_data.dz_code),
            total_eco = (SELECT total_eco FROM tmp_lab WHERE tmp_lab."Census 2021 Data Zone Code" = ni_census_data.dz_code)
    """)

    # 7. Social Grade (CSV)
    logger.info("Processing Social Grade...")
    df_sg = pd.read_csv(os.path.join(NI_RAW_DIR, "social_grade_dz.csv"))
    def map_sg(x):
        s = str(x).upper()
        if s.startswith('AB'): return 'ab'
        if s.startswith('C1') or s.startswith('C2'): return 'c1c2'
        if s.startswith('DE') or 'SEMI-SKILLED' in s: return 'de'
        return 'other'
        
    df_sg['Category'] = df_sg['Approximated Social Grade Label'].apply(map_sg)
    df_sg_grouped = df_sg.groupby(['Census 2021 Data Zone Code', 'Category'])['Count'].sum().unstack(fill_value=0).reset_index()
    df_sg_grouped.to_sql('tmp_sg', conn, if_exists='replace', index=False)
    cursor.execute("""
        UPDATE ni_census_data SET 
            ab = (SELECT ab FROM tmp_sg WHERE tmp_sg."Census 2021 Data Zone Code" = ni_census_data.dz_code),
            c1c2 = (SELECT c1c2 FROM tmp_sg WHERE tmp_sg."Census 2021 Data Zone Code" = ni_census_data.dz_code),
            de = (SELECT de FROM tmp_sg WHERE tmp_sg."Census 2021 Data Zone Code" = ni_census_data.dz_code)
    """)

    # Cleanup
    for t in ['tmp_pop', 'tmp_hh', 'tmp_eth', 'tmp_rel', 'tmp_rel_tot', 'tmp_lab', 'tmp_sg']:
        cursor.execute(f"DROP TABLE IF EXISTS {t}")

    conn.commit()
    conn.close()
    logger.info("NI Data Ingestion (V2 REFINED) COMPLETED.")

if __name__ == "__main__":
    ingest_ni_all()
