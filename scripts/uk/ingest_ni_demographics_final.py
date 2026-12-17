import sqlite3
import pandas as pd
import os
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s | %(levelname)-8s | %(message)s')
logger = logging.getLogger(__name__)

DB_PATH = r"d:\Location-Analyzer-Prediction-\data\uk_data\uk_master.db"
NI_RAW_DIR = r"d:\Location-Analyzer-Prediction-\data\uk_data\ni_raw"

def ingest_ni_demographics():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # 1. Initialize ni_census_data table
    logger.info("Initializing ni_census_data table...")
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
            total_eco INTEGER
        )
    """)

    # 2. Population (MS-A01 XLSX)
    # Headers verified: 'Geography Code', 'All usual residents'
    logger.info("Loading Population...")
    pop_path = os.path.join(NI_RAW_DIR, "phase1", "census-2021-ms-a01.xlsx")
    df_pop = pd.read_excel(pop_path, sheet_name="DZ", skiprows=5)
    df_pop = df_pop[['Geography Code', 'All usual residents']].rename(columns={
        'Geography Code': 'dz_code',
        'All usual residents': 'population'
    })
    df_pop.to_sql('ni_census_tmp', conn, if_exists='replace', index=False)
    cursor.execute("INSERT INTO ni_census_data (dz_code, population) SELECT dz_code, population FROM ni_census_tmp")

    # 3. Households (MS-E01 XLSX)
    # Headers verified: 'Geography code', 'All households'
    logger.info("Loading Households...")
    hh_path = os.path.join(NI_RAW_DIR, "phase1", "census-2021-ms-e01.xlsx")
    df_hh = pd.read_excel(hh_path, sheet_name="DZ", skiprows=5)
    df_hh = df_hh[['Geography code', 'All households']].rename(columns={
        'Geography code': 'dz_code',
        'All households': 'households'
    })
    df_hh.to_sql('ni_hh_tmp', conn, if_exists='replace', index=False)
    cursor.execute("UPDATE ni_census_data SET households = (SELECT households FROM ni_hh_tmp WHERE ni_hh_tmp.dz_code = ni_census_data.dz_code)")

    # 4. Ethnicity (CSV)
    # Headers verified: 'Census 2021 Data Zone Code', 'Ethnic Group Label', 'Count'
    logger.info("Processing Ethnicity...")
    df_eth = pd.read_csv(os.path.join(NI_RAW_DIR, "ethnicity_dz.csv"))
    df_eth_pivot = df_eth.pivot(index='Census 2021 Data Zone Code', columns='Ethnic Group Label', values='Count')
    df_eth_pivot['white'] = df_eth_pivot['White']
    df_eth_pivot['non_white'] = df_eth_pivot.sum(axis=1) - df_eth_pivot['white']
    df_eth_pivot = df_eth_pivot[['white', 'non_white']].reset_index().rename(columns={'Census 2021 Data Zone Code': 'dz_code'})
    df_eth_pivot.to_sql('ni_eth_tmp', conn, if_exists='replace', index=False)
    cursor.execute("""
        UPDATE ni_census_data SET 
            white = (SELECT white FROM ni_eth_tmp WHERE ni_eth_tmp.dz_code = ni_census_data.dz_code),
            non_white = (SELECT non_white FROM ni_eth_tmp WHERE ni_eth_tmp.dz_code = ni_census_data.dz_code)
    """)

    # 5. Religion (CSV)
    # Headers verified: 'Census 2021 Data Zone Code', 'Religion - 8 Categories Label', 'Count'
    logger.info("Processing Religion...")
    df_rel = pd.read_csv(os.path.join(NI_RAW_DIR, "religion_dz.csv"))
    df_rel_pivot = df_rel.pivot(index='Census 2021 Data Zone Code', columns='Religion - 8 Categories Label', values='Count')
    df_rel_pivot['total_rel'] = df_rel_pivot.sum(axis=1)
    df_rel_pivot['muslim'] = df_rel_pivot.get('Muslim', 0)
    df_rel_pivot = df_rel_pivot[['muslim', 'total_rel']].reset_index().rename(columns={'Census 2021 Data Zone Code': 'dz_code'})
    df_rel_pivot.to_sql('ni_rel_tmp', conn, if_exists='replace', index=False)
    cursor.execute("""
        UPDATE ni_census_data SET 
            muslim = (SELECT muslim FROM ni_rel_tmp WHERE ni_rel_tmp.dz_code = ni_census_data.dz_code),
            total_rel = (SELECT total_rel FROM ni_rel_tmp WHERE ni_rel_tmp.dz_code = ni_census_data.dz_code)
    """)

    # 6. Labour (CSV)
    # Headers verified: 'Census 2021 Data Zone Code', 'Economic Activity Label', 'Count'
    logger.info("Processing Labour...")
    df_lab = pd.read_csv(os.path.join(NI_RAW_DIR, "labour_dz.csv"))
    df_lab['Category'] = df_lab['Economic Activity Label'].apply(lambda x: 'working' if 'In employment' in str(x) else 'unemployed' if 'Unemployed' in str(x) else 'other')
    df_lab_grouped = df_lab.groupby(['Census 2021 Data Zone Code', 'Category'])['Count'].sum().unstack(fill_value=0).reset_index()
    df_lab_grouped['total_eco'] = df_lab_grouped['working'] + df_lab_grouped['unemployed'] + df_lab_grouped['other']
    df_lab_grouped = df_lab_grouped.rename(columns={'Census 2021 Data Zone Code': 'dz_code'})
    df_lab_grouped.to_sql('ni_lab_tmp', conn, if_exists='replace', index=False)
    cursor.execute("""
        UPDATE ni_census_data SET 
            working = (SELECT working FROM ni_lab_tmp WHERE ni_lab_tmp.dz_code = ni_census_data.dz_code),
            unemployed = (SELECT unemployed FROM ni_lab_tmp WHERE ni_lab_tmp.dz_code = ni_census_data.dz_code),
            total_eco = (SELECT total_eco FROM ni_lab_tmp WHERE ni_lab_tmp.dz_code = ni_census_data.dz_code)
    """)

    # Cleanup
    for t in ['ni_census_tmp', 'ni_hh_tmp', 'ni_eth_tmp', 'ni_rel_tmp', 'ni_lab_tmp']:
        cursor.execute(f"DROP TABLE IF EXISTS {t}")

    conn.commit()
    conn.close()
    logger.info("NI Data Ingestion COMPLETED SUCCESSFULLY.")

if __name__ == "__main__":
    ingest_ni_demographics()
