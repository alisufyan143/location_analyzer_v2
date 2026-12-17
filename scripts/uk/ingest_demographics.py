"""
UK Demographics Ingestion Script (v3 — Feature Parity Complete)
================================================================
Ingests Census 2021 bulk data + IMD 2019 into uk_master.db.

Tables merged on OA code:
  - TS001: Population
  - TS003: Households  (NEW)
  - TS021: Ethnicity (White count)
  - TS030: Religion (Muslim count)
  - TS062: NS-SeC → AB / C1C2 / DE
  - TS066: Economic Activity → working, unemployed, unemployment_rate

All percentage features stored as decimals (0.0–1.0) matching V3 model expectations.
"""

import os
import pandas as pd
import sqlite3
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s | %(levelname)-8s | %(message)s')
logger = logging.getLogger(__name__)

BASE_DIR = r"d:\Location-Analyzer-Prediction-"
DATA_DIR = os.path.join(BASE_DIR, "data", "uk_data")
CENSUS_DIR = os.path.join(DATA_DIR, "census_raw")
IMD_PATH = os.path.join(DATA_DIR, "imd_2019_england.csv")
MASTER_DB_PATH = os.path.join(DATA_DIR, "uk_master.db")


def ingest_demographics_v3():
    conn = sqlite3.connect(MASTER_DB_PATH)

    try:
        # ── 1. Population (TS001) ──────────────────────────────────────
        logger.info("Loading Census tables into memory for merging...")
        pop_path = os.path.join(CENSUS_DIR, "census2021-ts001-oa.csv")
        df_merged = pd.read_csv(pop_path, usecols=[
            "geography code",
            "Residence type: Total; measures: Value"
        ])
        df_merged = df_merged.rename(columns={
            "geography code": "oa_code",
            "Residence type: Total; measures: Value": "population"
        })
        logger.info(f"  Loaded Population: {len(df_merged)} rows.")

        # ── 2. Households (TS003) ──────────────────────────────────────
        hh_path = os.path.join(CENSUS_DIR, "census2021-ts003-oa.csv")
        df_hh = pd.read_csv(hh_path, usecols=[
            "geography code",
            "Household composition: Total; measures: Value"
        ])
        df_hh = df_hh.rename(columns={
            "geography code": "oa_code",
            "Household composition: Total; measures: Value": "households"
        })
        df_merged = df_merged.merge(df_hh, on="oa_code", how="left")
        logger.info("  Merged Households (TS003).")

        # ── 3. Ethnicity (TS021) ──────────────────────────────────────
        eth_path = os.path.join(CENSUS_DIR, "census2021-ts021-oa.csv")
        df_eth = pd.read_csv(eth_path, usecols=[
            "geography code",
            "Ethnic group: Total: All usual residents",
            "Ethnic group: White"
        ])
        df_eth = df_eth.rename(columns={
            "geography code": "oa_code",
            "Ethnic group: Total: All usual residents": "total_eth",
            "Ethnic group: White": "white_count"
        })
        df_merged = df_merged.merge(df_eth, on="oa_code", how="left")
        logger.info("  Merged Ethnicity.")

        # ── 4. Religion (TS030) ────────────────────────────────────────
        rel_path = os.path.join(CENSUS_DIR, "census2021-ts030-oa.csv")
        df_rel = pd.read_csv(rel_path, usecols=[
            "geography code",
            "Religion: Total: All usual residents",
            "Religion: Muslim"
        ])
        df_rel = df_rel.rename(columns={
            "geography code": "oa_code",
            "Religion: Total: All usual residents": "total_rel",
            "Religion: Muslim": "muslim_count"
        })
        df_merged = df_merged.merge(df_rel, on="oa_code", how="left")
        logger.info("  Merged Religion.")

        # ── 5. Economic Activity (TS066) ──────────────────────────────
        eco_path = os.path.join(CENSUS_DIR, "census2021-ts066-oa.csv")
        df_eco_full = pd.read_csv(eco_path, nrows=0)

        # Find the correct column names dynamically
        unemp_col = [c for c in df_eco_full.columns if "Unemployed" in c and "excluding full-time students" in c][0]
        total_eco_col = [c for c in df_eco_full.columns if "Economic activity status: Total" in c][0]
        
        # Also find employed columns for "working" field
        employed_cols = [c for c in df_eco_full.columns 
                        if "In employment" in c 
                        and "excluding full-time students" in c
                        and "Employee" not in c 
                        and "Self-employed" not in c]
        
        # Get all employed under "Economically active (excluding full-time students)"
        emp_excl_col = [c for c in df_eco_full.columns 
                       if c.startswith("Economic activity status: Economically active (excluding full-time students)")
                       and "In employment" in c
                       and "Employee" not in c  
                       and "Self-employed" not in c][0] if employed_cols else None

        cols_to_load = ["geography code", total_eco_col, unemp_col]
        
        df_eco = pd.read_csv(eco_path, usecols=cols_to_load)
        df_eco = df_eco.rename(columns={
            "geography code": "oa_code",
            total_eco_col: "total_eco",
            unemp_col: "unemployed_count"
        })
        df_merged = df_merged.merge(df_eco, on="oa_code", how="left")
        logger.info("  Merged Economic Activity.")

        # ── 6. Social Grade / NS-SeC (TS062) ──────────────────────────
        sec_path = os.path.join(CENSUS_DIR, "census2021-ts062-oa.csv")
        df_sec = pd.read_csv(sec_path)
        # Column indices: 2=code, 3=total_16+, 4=L1, 5=L2, 6=L3, 7=L4, 8=L5, 9=L6, 10=L7, 11=L8, 12=L9
        df_sec['oa_code'] = df_sec.iloc[:, 2]
        df_sec['nssec_total'] = df_sec.iloc[:, 3]
        df_sec['ab_count'] = df_sec.iloc[:, 4] + df_sec.iloc[:, 5]
        df_sec['c1c2_count'] = df_sec.iloc[:, 6] + df_sec.iloc[:, 7] + df_sec.iloc[:, 8] + df_sec.iloc[:, 9]
        df_sec['de_count'] = df_sec.iloc[:, 10] + df_sec.iloc[:, 11] + df_sec.iloc[:, 12]

        df_sec_final = df_sec[['oa_code', 'nssec_total', 'ab_count', 'c1c2_count', 'de_count']]
        df_merged = df_merged.merge(df_sec_final, on="oa_code", how="left")
        logger.info("  Merged Social Grade (NS-SeC).")

        # ── 7. Compute Decimal Ratios ─────────────────────────────────
        # These match exactly what the scraper returns and the V3 model expects
        df_merged['white'] = (df_merged['white_count'] / df_merged['total_eth'].clip(lower=1)).round(4)
        df_merged['non_white'] = (1 - df_merged['white']).round(4)
        df_merged['percent_muslim'] = (df_merged['muslim_count'] / df_merged['total_rel'].clip(lower=1)).round(4)
        
        # Economic decimals (matching scraper format: fraction of total 16+ population)
        df_merged['unemployment_rate'] = (df_merged['unemployed_count'] / df_merged['total_eco'].clip(lower=1)).round(4)
        df_merged['working'] = ((df_merged['total_eco'] - df_merged['unemployed_count']) / df_merged['total_eco'].clip(lower=1)).round(4)
        df_merged['unemployed'] = df_merged['unemployment_rate']  # Same value, different key name
        
        # Social grade decimals
        nssec_total = (df_merged['ab_count'] + df_merged['c1c2_count'] + df_merged['de_count']).clip(lower=1)
        df_merged['ab'] = (df_merged['ab_count'] / nssec_total).round(4)
        df_merged['c1c2'] = (df_merged['c1c2_count'] / nssec_total).round(4)
        df_merged['de'] = (df_merged['de_count'] / nssec_total).round(4)

        # ── 8. Write to DB ────────────────────────────────────────────
        logger.info("Writing combined Census table to database...")
        
        # Select only the columns we need for the final table
        final_cols = [
            'oa_code', 'population', 'households',
            'white_count', 'total_eth', 'muslim_count', 'total_rel',
            'unemployed_count', 'total_eco',
            'ab_count', 'c1c2_count', 'de_count', 'nssec_total',
            # Pre-computed decimals (ready for model consumption)
            'white', 'non_white', 'percent_muslim',
            'unemployment_rate', 'working', 'unemployed',
            'ab', 'c1c2', 'de'
        ]
        df_final = df_merged[final_cols]
        
        conn.execute("DROP TABLE IF EXISTS census_data")
        df_final.to_sql("census_data", conn, if_exists="replace", index=False)
        conn.execute("CREATE UNIQUE INDEX idx_oa_census ON census_data (oa_code)")
        logger.info(f"  Done. Census master table created with {len(df_final)} rows, {len(final_cols)} columns.")

        # ── 9. Ingest IMD 2019 ────────────────────────────────────────
        if os.path.exists(IMD_PATH):
            logger.info(f"Ingesting IMD 2019 from {IMD_PATH}...")
            df_imd = pd.read_csv(IMD_PATH, usecols=[
                "LSOA code (2011)",
                "Income Score (rate)",
                "Employment Score (rate)"
            ])
            df_imd = df_imd.rename(columns={
                "LSOA code (2011)": "lsoa_code",
                "Income Score (rate)": "income_score",
                "Employment Score (rate)": "employment_score"
            })
            conn.execute("DROP TABLE IF EXISTS imd_data")
            df_imd.to_sql("imd_data", conn, if_exists="replace", index=False)
            conn.execute("CREATE UNIQUE INDEX idx_lsoa_imd ON imd_data (lsoa_code)")
            logger.info(f"  Done. Ingested {len(df_imd)} LSOA IMD records.")

        conn.commit()
        logger.info("Successfully ingested all demographics (v3 — Feature Parity Complete).")

    except Exception as e:
        logger.error(f"Ingestion failed: {e}", exc_info=True)
        conn.rollback()
    finally:
        conn.close()


if __name__ == "__main__":
    ingest_demographics_v3()
