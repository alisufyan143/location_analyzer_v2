
import sqlite3
import pandas as pd
from pathlib import Path

DB_PATH = Path('d:/Location-Analyzer-Prediction-/data/uk_data/uk_master.db')

def audit_coverage():
    print("=" * 70)
    print("UK MASTER DATABASE: FEATURE COVERAGE AUDIT")
    print("=" * 70)
    
    conn = sqlite3.connect(DB_PATH)
    
    # 1. area_metrics table
    print("\n[Table: area_metrics]")
    query = """
        SELECT 
            CASE 
                WHEN area_code LIKE 'E%' THEN 'England'
                WHEN area_code LIKE 'W%' THEN 'Wales'
                WHEN area_code LIKE 'S01%' THEN 'Scotland (DZ)'
                WHEN area_code LIKE 'S00%' THEN 'Scotland (OA)'
                WHEN area_code LIKE 'S02%' THEN 'Scotland (IZ)'
                ELSE 'Other'
            END as region,
            COUNT(*) as total,
            SUM(CASE WHEN rateable_value IS NOT NULL THEN 1 ELSE 0 END) as rv_count,
            SUM(CASE WHEN workplace_ratio IS NOT NULL THEN 1 ELSE 0 END) as wr_count,
            SUM(CASE WHEN diversity_index IS NOT NULL THEN 1 ELSE 0 END) as div_count
        FROM area_metrics
        GROUP BY 1
    """
    df_metrics = pd.read_sql_query(query, conn)
    print(df_metrics.to_string(index=False))
    
    # 2. census_data (E/W)
    print("\n[Table: census_data (E/W)]")
    query_ew = "SELECT COUNT(*) as total, AVG(percent_muslim) as avg_muslim, AVG(unemployment_rate) as avg_unemp FROM census_data"
    print(pd.read_sql_query(query_ew, conn).to_string(index=False))
    
    # 3. scot_census / scot_simd
    print("\n[Table: scot_census / scot_simd]")
    query_scot = "SELECT COUNT(*) as total FROM scot_census"
    print(pd.read_sql_query(query_scot, conn).to_string(index=False))
    
    # 4. Income
    print("\n[Income Tables]")
    msoa_inc = pd.read_sql_query("SELECT COUNT(*) as total FROM msoa_income", conn).iloc[0,0]
    scot_inc = pd.read_sql_query("SELECT COUNT(*) as total FROM scot_income", conn).iloc[0,0]
    print(f"  msoa_income (E/W): {msoa_inc}")
    print(f"  scot_income (S):    {scot_inc}")
    
    # 5. POIs & Distances
    print("\n[POI & Distance Tables]")
    for t in ['poi_mcdonalds_kfc', 'poi_mosques', 'poi_universities', 'postcode_distances']:
        try:
            count = pd.read_sql_query(f"SELECT COUNT(*) FROM {t}", conn).iloc[0,0]
            print(f"  {t:<25}: {count:,}")
        except:
            print(f"  {t:<25}: MISSING")

    conn.close()

if __name__ == "__main__":
    audit_coverage()
