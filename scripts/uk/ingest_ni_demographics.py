import sqlite3
import pandas as pd
import os
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s | %(levelname)-8s | %(message)s')
logger = logging.getLogger(__name__)

DB_PATH = r"d:\Location-Analyzer-Prediction-\data\uk_data\uk_master.db"
NI_RAW_DIR = r"d:\Location-Analyzer-Prediction-\data\uk_data\ni_raw"

def get_col_by_pattern(df, patterns):
    """Find a column matching any of the patterns (case-insensitive)."""
    for col in df.columns:
        if any(p.lower() in col.lower() for p in patterns):
            return col
    return None

def ingest_ni_demographics():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # 1. Create ni_census_data table
    logger.info("Creating ni_census_data table...")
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

    # 2. Load Population (MS-A01)
    logger.info("Loading Population data...")
    pop_path = os.path.join(NI_RAW_DIR, "phase1", "census-2021-ms-a01.xlsx")
    df_pop = pd.read_excel(pop_path, sheet_name="DZ", skiprows=5)
    dz_col = get_col_by_pattern(df_pop, ['geography code', 'data zone code'])
    df_pop = df_pop[[dz_col, 'All usual residents']].rename(columns={
        dz_col: 'dz_code',
        'All usual residents': 'population'
    })
    df_pop.to_sql('ni_census_tmp', conn, if_exists='replace', index=False)
    cursor.execute("INSERT INTO ni_census_data (dz_code, population) SELECT dz_code, population FROM ni_census_tmp")

    # 3. Load Households (MS-E01)
    logger.info("Loading Household data...")
    hh_path = os.path.join(NI_RAW_DIR, "phase1", "census-2021-ms-e01.xlsx")
    df_hh = pd.read_excel(hh_path, sheet_name="DZ", skiprows=5)
    dz_col = get_col_by_pattern(df_hh, ['geography code', 'data zone code'])
    df_hh = df_hh[[dz_col, 'All households']].rename(columns={
        dz_col: 'dz_code',
        'All households': 'households'
    })
    df_hh.to_sql('ni_hh_tmp', conn, if_exists='replace', index=False)
    cursor.execute("UPDATE ni_census_data SET households = (SELECT households FROM ni_hh_tmp WHERE ni_hh_tmp.dz_code = ni_census_data.dz_code)")

    # 4. Load Ethnicity (CSV)
    logger.info("Processing Ethnicity data...")
    df_eth = pd.read_csv(os.path.join(NI_RAW_DIR, "ethnicity_dz.csv"))
    dz_col = get_col_by_pattern(df_eth, ['geography code', 'data zone code'])
    label_col = get_col_by_pattern(df_eth, ['label'])
    df_eth_pivot = df_eth.pivot(index=dz_col, columns=label_col, values='Count')
    df_eth_pivot['white'] = df_eth_pivot['White']
    df_eth_pivot['non_white'] = df_eth_pivot.sum(axis=1) - df_eth_pivot['white']
    df_eth_pivot = df_eth_pivot[['white', 'non_white']].reset_index().rename(columns={dz_col: 'dz_code'})
    df_eth_pivot.to_sql('ni_eth_tmp', conn, if_exists='replace', index=False)
    cursor.execute("""
        UPDATE ni_census_data SET 
            white = (SELECT white FROM ni_eth_tmp WHERE ni_eth_tmp.dz_code = ni_census_data.dz_code),
            non_white = (SELECT non_white FROM ni_eth_tmp WHERE ni_eth_tmp.dz_code = ni_census_data.dz_code)
    """)

    # 5. Load Religion (CSV)
    logger.info("Processing Religion data...")
    df_rel = pd.read_csv(os.path.join(NI_RAW_DIR, "religion_dz.csv"))
    dz_col = get_col_by_pattern(df_rel, ['geography code', 'data zone code'])
    label_col = get_col_by_pattern(df_rel, ['religion label', 'label'])
    df_rel_pivot = df_rel.pivot(index=dz_col, columns=label_col, values='Count')
    df_rel_pivot['total_rel'] = df_rel_pivot.sum(axis=1)
    # Religion label might vary, look for Muslim
    muslim_col = next((c for c in df_rel_pivot.columns if 'muslim' in str(c).lower()), None)
    df_rel_pivot['muslim'] = df_rel_pivot[muslim_col] if muslim_col else 0
    df_rel_pivot = df_rel_pivot[['muslim', 'total_rel']].reset_index().rename(columns={dz_col: 'dz_code'})
    df_rel_pivot.to_sql('ni_rel_tmp', conn, if_exists='replace', index=False)
    cursor.execute("""
        UPDATE ni_census_data SET 
            muslim = (SELECT muslim FROM ni_rel_tmp WHERE ni_rel_tmp.dz_code = ni_census_data.dz_code),
            total_rel = (SELECT total_rel FROM ni_rel_tmp WHERE ni_rel_tmp.dz_code = ni_census_data.dz_code)
    """)

    # 6. Load Labour (CSV)
    logger.info("Processing Labour data...")
    df_lab = pd.read_csv(os.path.join(NI_RAW_DIR, "labour_dz.csv"))
    dz_col = get_col_by_pattern(df_lab, ['geography code', 'data zone code'])
    label_col = get_col_by_pattern(df_lab, ['activity label', 'label'])
    df_lab['Category'] = df_lab[label_col].apply(lambda x: 'working' if 'In employment' in str(x) else 'unemployed' if 'Unemployed' in str(x) else 'other')
    df_lab_grouped = df_lab.groupby([dz_col, 'Category'])['Count'].sum().unstack(fill_value=0).reset_index()
    df_lab_grouped['total_eco'] = df_lab_grouped['working'] + df_lab_grouped['unemployed'] + df_lab_grouped['other']
    df_lab_grouped = df_lab_grouped.rename(columns={dz_col: 'dz_code'})
    df_lab_grouped.to_sql('ni_lab_tmp', conn, if_exists='replace', index=False)
    cursor.execute("""
        UPDATE ni_census_data SET 
            working = (SELECT working FROM ni_lab_tmp WHERE ni_lab_tmp.dz_code = ni_census_data.dz_code),
            unemployed = (SELECT unemployed FROM ni_lab_tmp WHERE ni_lab_tmp.dz_code = ni_census_data.dz_code),
            total_eco = (SELECT total_eco FROM ni_lab_tmp WHERE ni_lab_tmp.dz_code = ni_census_data.dz_code)
    """)

    # Cleanup temp tables
    for t in ['ni_census_tmp', 'ni_hh_tmp', 'ni_eth_tmp', 'ni_rel_tmp', 'ni_lab_tmp']:
        cursor.execute(f"DROP TABLE IF EXISTS {t}")

    conn.commit()
    conn.close()
    logger.info("NI Data Ingestion COMPLETED.")

if __name__ == "__main__":
    ingest_ni_demographics()
