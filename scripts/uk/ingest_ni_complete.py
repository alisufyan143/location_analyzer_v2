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

    # 1. Define finalized ni_census_data table (Final V3 Feature Set)
    logger.info("Re-initializing ni_census_data table with Social Grade...")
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

    # 2. Population (MS-A01 XLSX)
    logger.info("Loading Population...")
    pop_path = os.path.join(NI_RAW_DIR, "phase1", "census-2021-ms-a01.xlsx")
    df_pop = pd.read_excel(pop_path, sheet_name="DZ", skiprows=5)
    df_pop = df_pop[['Geography Code', 'All usual residents']].rename(columns={
        'Geography Code': 'dz_code',
        'All usual residents': 'population'
    })
    df_pop.to_sql('tmp_pop', conn, if_exists='replace', index=False)
    cursor.execute("INSERT INTO ni_census_data (dz_code, population) SELECT dz_code, population FROM tmp_pop")

    # 3. Households (MS-E01 XLSX)
    logger.info("Loading Households...")
    hh_path = os.path.join(NI_RAW_DIR, "phase1", "census-2021-ms-e01.xlsx")
    df_hh = pd.read_excel(hh_path, sheet_name="DZ", skiprows=5)
    df_hh = df_hh[['Geography code', 'All households']].rename(columns={
        'Geography code': 'dz_code',
        'All households': 'households'
    })
    df_hh.to_sql('tmp_hh', conn, if_exists='replace', index=False)
    cursor.execute("UPDATE ni_census_data SET households = (SELECT households FROM tmp_hh WHERE tmp_hh.dz_code = ni_census_data.dz_code)")

    # 4. Ethnicity (CSV)
    logger.info("Processing Ethnicity...")
    df_eth = pd.read_csv(os.path.join(NI_RAW_DIR, "ethnicity_dz.csv"))
    df_eth_pivot = df_eth.pivot(index='Census 2021 Data Zone Code', columns='Ethnic Group Label', values='Count')
    df_eth_pivot['white_val'] = df_eth_pivot['White']
    df_eth_pivot['non_white_val'] = df_eth_pivot.sum(axis=1) - df_eth_pivot['white_val']
    df_eth_pivot = df_eth_pivot[['white_val', 'non_white_val']].reset_index().rename(columns={'Census 2021 Data Zone Code': 'dz_code'})
    df_eth_pivot.to_sql('tmp_eth', conn, if_exists='replace', index=False)
    cursor.execute("""
        UPDATE ni_census_data SET 
            white = (SELECT white_val FROM tmp_eth WHERE tmp_eth.dz_code = ni_census_data.dz_code),
            non_white = (SELECT non_white_val FROM tmp_eth WHERE tmp_eth.dz_code = ni_census_data.dz_code)
    """)

    # 5. Religion (CSV)
    logger.info("Processing Religion...")
    df_rel = pd.read_csv(os.path.join(NI_RAW_DIR, "religion_dz.csv"))
    df_rel_pivot = df_rel.pivot(index='Census 2021 Data Zone Code', columns='Religion - 8 Categories Label', values='Count')
    df_rel_pivot['total_rel_val'] = df_rel_pivot.sum(axis=1)
    df_rel_pivot['muslim_val'] = df_rel_pivot.get('Muslim', 0)
    df_rel_pivot = df_rel_pivot[['muslim_val', 'total_rel_val']].reset_index().rename(columns={'Census 2021 Data Zone Code': 'dz_code'})
    df_rel_pivot.to_sql('tmp_rel', conn, if_exists='replace', index=False)
    cursor.execute("""
        UPDATE ni_census_data SET 
            muslim = (SELECT muslim_val FROM tmp_rel WHERE tmp_rel.dz_code = ni_census_data.dz_code),
            total_rel = (SELECT total_rel_val FROM tmp_rel WHERE tmp_rel.dz_code = ni_census_data.dz_code)
    """)

    # 6. Labour (CSV)
    logger.info("Processing Labour...")
    df_lab = pd.read_csv(os.path.join(NI_RAW_DIR, "labour_dz.csv"))
    df_lab['Category'] = df_lab['Economic Activity Label'].apply(lambda x: 'working' if 'In employment' in str(x) else 'unemployed' if 'Unemployed' in str(x) else 'other')
    df_lab_grouped = df_lab.groupby(['Census 2021 Data Zone Code', 'Category'])['Count'].sum().unstack(fill_value=0).reset_index()
    df_lab_grouped['total_eco_val'] = df_lab_grouped['working'] + df_lab_grouped['unemployed'] + df_lab_grouped['other']
    df_lab_grouped = df_lab_grouped.rename(columns={'Census 2021 Data Zone Code': 'dz_code', 'working': 'working_val', 'unemployed': 'unemployed_val'})
    df_lab_grouped.to_sql('tmp_lab', conn, if_exists='replace', index=False)
    cursor.execute("""
        UPDATE ni_census_data SET 
            working = (SELECT working_val FROM tmp_lab WHERE tmp_lab.dz_code = ni_census_data.dz_code),
            unemployed = (SELECT unemployed_val FROM tmp_lab WHERE tmp_lab.dz_code = ni_census_data.dz_code),
            total_eco = (SELECT total_eco_val FROM tmp_lab WHERE tmp_lab.dz_code = ni_census_data.dz_code)
    """)

    # 7. Social Grade (CSV) -> AB, C1C2, DE
    logger.info("Processing Social Grade...")
    df_sg = pd.read_csv(os.path.join(NI_RAW_DIR, "social_grade_dz.csv"))
    # Pivot using 'Approximated Social Grade Label'
    df_sg_pivot = df_sg.pivot(index='Census 2021 Data Zone Code', columns='Approximated Social Grade Label', values='Count')
    # Label is likely 'AB', 'C1', 'C2', 'DE'
    df_sg_pivot['ab_val'] = df_sg_pivot.get('AB', 0)
    df_sg_pivot['c1c2_val'] = df_sg_pivot.get('C1', 0) + df_sg_pivot.get('C2', 0)
    df_sg_pivot['de_val'] = df_sg_pivot.get('DE', 0)
    df_sg_pivot = df_sg_pivot[['ab_val', 'c1c2_val', 'de_val']].reset_index().rename(columns={'Census 2021 Data Zone Code': 'dz_code'})
    df_sg_pivot.to_sql('tmp_sg', conn, if_exists='replace', index=False)
    cursor.execute("""
        UPDATE ni_census_data SET 
            ab = (SELECT ab_val FROM tmp_sg WHERE tmp_sg.dz_code = ni_census_data.dz_code),
            c1c2 = (SELECT c1c2_val FROM tmp_sg WHERE tmp_sg.dz_code = ni_census_data.dz_code),
            de = (SELECT de_val FROM tmp_sg WHERE tmp_sg.dz_code = ni_census_data.dz_code)
    """)

    # Cleanup
    for t in ['tmp_pop', 'tmp_hh', 'tmp_eth', 'tmp_rel', 'tmp_lab', 'tmp_sg']:
        cursor.execute(f"DROP TABLE IF EXISTS {t}")

    conn.commit()
    conn.close()
    logger.info("Full NI Data Ingestion COMPLETED SUCCESSFULLY.")

if __name__ == "__main__":
    ingest_ni_all()
