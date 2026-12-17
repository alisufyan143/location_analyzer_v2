
import pandas as pd
import sqlite3
from pathlib import Path
import os
import re

PROJECT_ROOT = Path('d:/Location-Analyzer-Prediction-')
DB_PATH = PROJECT_ROOT / 'data' / 'uk_data' / 'uk_master.db'

# SOURCES
EW_DIVERSITY = PROJECT_ROOT / 'data' / 'uk_data' / 'census_raw' / 'census2021-ts021-oa.csv'
EW_RV = PROJECT_ROOT / 'data' / 'uk_data' / 'ndr_stock_oa_2025' / 'SOP_OA_rv_retail.csv'
EW_WP = PROJECT_ROOT / 'data' / 'uk_data' / 'WP' / 'WP001_msoa.csv'
EW_RES = PROJECT_ROOT / 'data' / 'uk_data' / 'census_raw' / 'census2021-ts001-msoa.csv'

SCOT_SSPL = PROJECT_ROOT / 'data' / 'scottish_data' / 'sspl-2026-1' / 'SingleRecord.csv'
SCOT_ETHNIC = PROJECT_ROOT / 'data' / 'scottish_data' / 'Datazone2022' / 'Table UV201 - Ethnic group.csv'
SCOT_BRES = PROJECT_ROOT / 'data' / 'scottish_data' / '1342021222947393.csv'
SCOT_WORKPLACE = PROJECT_ROOT / 'data' / 'scottish_data' / 'scotlands-census-2022-workplace-population-tables-17-june-2025.xlsx'

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS area_metrics (
            area_code TEXT PRIMARY KEY,
            rateable_value REAL,
            workplace_ratio REAL,
            diversity_index REAL
        )
    """)
    conn.commit()
    return conn

def ingest_ew(conn):
    print("Ingesting England & Wales...")
    
    # 1. Diversity (HHI from TS021)
    df_div = pd.read_csv(str(EW_DIVERSITY))
    oa_col = df_div.columns[2]
    categories = [
        "Ethnic group: Asian, Asian British or Asian Welsh",
        "Ethnic group: Black, Black British, Black Welsh, Caribbean or African",
        "Ethnic group: Mixed or Multiple ethnic groups",
        "Ethnic group: White",
        "Ethnic group: Other ethnic group"
    ]
    major_groups = [c for c in df_div.columns if c in categories]
    df_div['total_val'] = pd.to_numeric(df_div.iloc[:, 3], errors='coerce').fillna(1)
    comp_sum = 0
    for c in major_groups:
        series = pd.to_numeric(df_div[c], errors='coerce').fillna(0)
        comp_sum += (series / df_div['total_val'])**2
    df_div['diversity_index'] = (1 - comp_sum).round(4)
    
    # 2. Rateable Value
    df_rv = pd.read_csv(str(EW_RV))
    
    # 3. Workplace Ratio
    wp_df = pd.read_csv(str(EW_WP))
    res_df = pd.read_csv(str(EW_RES))
    msoa_wp = dict(zip(wp_df.iloc[:,0], pd.to_numeric(wp_df.iloc[:,2], errors='coerce')))
    msoa_res = dict(zip(res_df.iloc[:,2], pd.to_numeric(res_df.iloc[:,3], errors='coerce')))
    
    metrics = {}
    for _, row in df_div.iterrows():
        oa = str(row[oa_col]).strip()
        if len(oa) > 5: metrics[oa] = {'diversity_index': row['diversity_index']}
    for _, row in df_rv.iterrows():
        oa = str(row.iloc[0]).strip()
        if len(oa) > 5:
            if oa not in metrics: metrics[oa] = {}
            metrics[oa]['rateable_value'] = row.iloc[1]
    for msoa, wp in msoa_wp.items():
        res = msoa_res.get(msoa, 1)
        if len(str(msoa)) > 5:
            if msoa not in metrics: metrics[msoa] = {}
            if pd.notna(wp) and pd.notna(res) and res > 0:
                metrics[msoa]['workplace_ratio'] = round(float(wp) / float(res), 3)

    cursor = conn.cursor()
    data = [(k, v.get('rateable_value'), v.get('workplace_ratio'), v.get('diversity_index')) for k, v in metrics.items()]
    cursor.executemany("INSERT OR REPLACE INTO area_metrics (area_code, rateable_value, workplace_ratio, diversity_index) VALUES (?,?,?,?)", data)
    conn.commit()
    print(f"  Ingested {len(data)} E/W codes.")

def ingest_scotland(conn):
    print("Ingesting Scotland...")
    
    res_map, div_map = {}, {}
    try:
        df_ethnic = pd.read_csv(str(SCOT_ETHNIC), skiprows=5, header=None)
        dz_data = {}
        for _, row in df_ethnic.iterrows():
            a, b = str(row[0]).strip(), str(row[1]).strip()
            dz = a[:9]
            if not dz.startswith('S01'): continue
            if dz not in dz_data: dz_data[dz] = {}
            c = row[2] if len(row) > 2 else None
            val = pd.to_numeric(c, errors='coerce')
            metric = a[9:].strip() + " " + b
            if pd.isna(val):
                match = re.search(r'(\d+)$', metric)
                if match: val = float(match.group(1))
            if "All People" in metric: dz_data[dz]['total'] = val
            elif "White: Total" in metric: dz_data[dz]['white'] = val
        for dz, v in dz_data.items():
            if 'total' in v and v['total'] > 0:
                res_map[dz] = v['total']
                if 'white' in v:
                    div_map[dz] = round((v['total'] - v['white']) / v['total'], 4)
    except Exception as e:
        print(f"  WARNING: Scottish Diversity Error: {e}")

    bres_map = {}
    try:
        # Check BRES CSV precisely
        df_bres = pd.read_csv(str(SCOT_BRES), skiprows=8)
        # Column 1 = Retail Value, Column 3 = mnemonic Code
        for _, row in df_bres.iterrows():
            iz = str(row.iloc[3]).strip()
            val = pd.to_numeric(row.iloc[1], errors='coerce')
            if iz.startswith('S02'): bres_map[iz] = val
    except Exception as e:
        print(f"  WARNING: Scottish BRES Error: {e}")

    dz_wp_map = {}
    try:
        df_wp = pd.read_excel(str(SCOT_WORKPLACE), sheet_name='Table 1', skiprows=3)
        df_wp.columns = [str(c).strip() for c in df_wp.iloc[0]]
        df_wp = df_wp.iloc[1:]
        oa_wp = dict(zip(df_wp['Output area code'], pd.to_numeric(df_wp['Workplace population'], errors='coerce')))
        sspl = pd.read_csv(str(SCOT_SSPL), usecols=['OutputArea2022Code', 'DataZone2022Code'], dtype=str)
        dz_wp_map = sspl.groupby('DataZone2022Code')['OutputArea2022Code'].apply(lambda x: sum(oa_wp.get(oa, 0) for oa in x)).to_dict()
    except Exception as e:
        print(f"  WARNING: Scottish Workplace Error: {e}")

    metrics = {}
    all_dzs = set(list(div_map.keys()) + list(dz_wp_map.keys()))
    for dz in all_dzs:
        metrics[dz] = {
            'diversity_index': div_map.get(dz),
            'workplace_ratio': round(dz_wp_map.get(dz, 0) / res_map.get(dz, 1), 3) if dz in res_map else None
        }
    for iz, rv in bres_map.items():
        if iz not in metrics: metrics[iz] = {}
        metrics[iz]['rateable_value'] = rv

    cursor = conn.cursor()
    data = [(k, v.get('rateable_value'), v.get('workplace_ratio'), v.get('diversity_index')) for k, v in metrics.items() if len(str(k)) > 5]
    cursor.executemany("INSERT OR REPLACE INTO area_metrics (area_code, rateable_value, workplace_ratio, diversity_index) VALUES (?,?,?,?)", data)
    conn.commit()
    print(f"  Ingested {len(data)} Scottish codes.")

if __name__ == "__main__":
    conn = init_db()
    ingest_ew(conn)
    ingest_scotland(conn)
    conn.close()
    print("INGESTION COMPLETE.")
