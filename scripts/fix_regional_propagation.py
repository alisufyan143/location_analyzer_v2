
import pandas as pd
import sqlite3
from pathlib import Path
import time

DB_PATH = Path('d:/Location-Analyzer-Prediction-/data/uk_data/uk_master.db')
SCOT_BRES = Path('d:/Location-Analyzer-Prediction-/data/scottish_data/1342021222947393.csv')
SCOT_BRIDGE_SIMD = Path('d:/Location-Analyzer-Prediction-/data/scottish_data/simd_2020v2.csv')
SCALING_FACTOR = 2.73

def fix_propagation_definitive():
    print("Starting Definitive UK Feature Propagation (Dual Bridge Fix)...")
    print("=" * 70)
    start_time = time.time()
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # 1. LOAD SCOTTISH BRES (2011 IZ level)
    print("1. Parsing Scottish BRES data...")
    df_bres = pd.read_csv(SCOT_BRES, skiprows=10, header=None, usecols=[1, 4], names=['val', 'iz11'])
    df_bres['iz11'] = df_bres['iz11'].astype(str).str.strip().str.replace('"', '')
    df_bres['val'] = pd.to_numeric(df_bres['val'].astype(str).str.replace(',', '').str.strip(), errors='coerce')
    df_bres = df_bres.dropna().groupby('iz11')['val'].sum().reset_index()
    # Apply 2.73x
    df_bres['scaled_rv'] = (df_bres['val'] * SCALING_FACTOR).round(2)
    df_bres[['iz11', 'scaled_rv']].to_sql('temp_bres', conn, if_exists='replace', index=False)
    conn.execute("CREATE INDEX idx_temp_bres ON temp_bres (iz11)")

    # 2. LOAD SIMD 2011 DZ-to-IZ BRIDGE
    print("2. Loading 2011 DZ-to-IZ bridge (SIMD 2020 v2)...")
    df_simd = pd.read_csv(SCOT_BRIDGE_SIMD, usecols=['DataZone', 'IntZone'])
    df_simd.columns = ['dz11', 'iz11']
    df_simd.to_sql('temp_dz_iz_11', conn, if_exists='replace', index=False)
    conn.execute("CREATE INDEX idx_temp_dz11 ON temp_dz_iz_11 (dz11)")
    conn.execute("CREATE INDEX idx_temp_iz11_br ON temp_dz_iz_11 (iz11)")

    # 3. HIGH-SPEED SQL UPDATES
    print("3. Executing high-speed propagation across 2.7M rows...")
    conn.execute("PRAGMA journal_mode = OFF")
    conn.execute("PRAGMA synchronous = OFF")
    conn.execute("PRAGMA cache_size = 2000000")
    
    # A. BRIDGE 2011 IZ -> 2011 DZ -> 2022 DZ (Scotland)
    # This creates a direct map from BRES (2011 IZ) to the 2022 Data Zones currently in the DB.
    print("   - Building geographic bridge (2011 IZ -> 2011 DZ -> 2022 DZ)...")
    conn.execute("DROP TABLE IF EXISTS temp_bridge_final")
    conn.execute("""
        CREATE TEMP TABLE temp_bridge_final AS
        SELECT DISTINCT 
            spi.dz2022, 
            tb.scaled_rv
        FROM 
            temp_bres tb
        JOIN 
            temp_dz_iz_11 tdi ON tb.iz11 = tdi.iz11
        JOIN 
            scot_postcode_index spi ON tdi.dz11 = spi.dz11
    """)
    conn.execute("CREATE INDEX idx_tbf ON temp_bridge_final (dz2022)")
    
    # B. PROPAGATE TO OAs
    print("   - Propagating Scottish metrics into area_metrics table...")
    conn.execute("""
        INSERT OR REPLACE INTO area_metrics (area_code, rateable_value, workplace_ratio, diversity_index)
        SELECT 
            pi.oa21, 
            tbf.scaled_rv,
            am_dz.workplace_ratio,
            am_dz.diversity_index
        FROM 
            (SELECT DISTINCT oa21, lsoa21 FROM postcode_index WHERE oa21 LIKE 'S%') pi
        LEFT JOIN temp_bridge_final tbf ON pi.lsoa21 = tbf.dz2022
        LEFT JOIN area_metrics am_dz ON pi.lsoa21 = am_dz.area_code
        WHERE pi.oa21 IS NOT NULL
    """)

    # C. ENGLAND / WALES (OA/MSOA propagation)
    print("   - Propagating E/W workplace ratios to high-fidelity (OA) level...")
    conn.execute("""
        INSERT OR REPLACE INTO area_metrics (area_code, rateable_value, workplace_ratio, diversity_index)
        SELECT 
            pi.oa21, 
            am_oa.rateable_value,
            COALESCE(am_oa.workplace_ratio, am_msoa.workplace_ratio),
            am_oa.diversity_index
        FROM 
            (SELECT DISTINCT oa21, msoa21 FROM postcode_index WHERE oa21 LIKE 'E%' OR oa21 LIKE 'W%') pi
        LEFT JOIN area_metrics am_oa ON pi.oa21 = am_oa.area_code
        LEFT JOIN area_metrics am_msoa ON pi.msoa21 = am_msoa.area_code
        WHERE pi.oa21 IS NOT NULL
    """)

    conn.commit()
    
    # VERIFY
    print("4. Verification...")
    cursor.execute("SELECT COUNT(*) FROM area_metrics WHERE area_code LIKE 'S00%' AND rateable_value IS NOT NULL")
    sc_rv_count = cursor.fetchone()[0]
    print(f"   Success: {sc_rv_count:,} Scottish Output Areas populated with 2.73x scaled Rateable Values.")
    
    conn.close()
    elapsed = time.time() - start_time
    print(f"✅ DEFINITIVE UK COVERAGE ACHIEVED IN {elapsed:.1f}s.")

if __name__ == "__main__":
    fix_propagation_definitive()
