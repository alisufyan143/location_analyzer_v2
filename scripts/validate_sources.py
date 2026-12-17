
from pathlib import Path
import os

PROJECT_ROOT = Path('d:/Location-Analyzer-Prediction-')
SOURCES = {
    "EW_Diversity": PROJECT_ROOT / 'data' / 'uk_data' / 'census_raw' / 'census2021-ts021-oa.csv',
    "EW_RateableValue": PROJECT_ROOT / 'data' / 'uk_data' / 'ndr_stock_oa_2025' / 'SOP_OA_rv_retail.csv',
    "EW_Workplace": PROJECT_ROOT / 'data' / 'uk_data' / 'WP' / 'WP001_msoa.csv',
    "EW_Resident": PROJECT_ROOT / 'data' / 'uk_data' / 'census_raw' / 'census2021-ts001-msoa.csv',
    "SCOT_Diversity": PROJECT_ROOT / 'data' / 'scottish_data' / 'Datazone2022' / 'Table UV201 - Ethnic group.csv',
    "SCOT_BRES": PROJECT_ROOT / 'data' / 'scottish_data' / '1342021222947393.csv',
    "SCOT_Workplace": PROJECT_ROOT / 'data' / 'scottish_data' / 'scotlands-census-2022-workplace-population-tables-17-june-2025.xlsx'
}

def validate():
    print("Pre-Backup Source Validation:")
    print("=" * 60)
    all_found = True
    for name, path in SOURCES.items():
        exists = path.exists()
        size = f"{path.stat().st_size / 1024 / 1024:.2f} MB" if exists else "N/A"
        status = "✅ FOUND" if exists else "❌ MISSING"
        print(f"{name:<20} | {status:<10} | {size:<10} | {path.name}")
        if not exists:
            all_found = False
    
    print("=" * 60)
    if all_found:
        print("RESULT: ALL SOURCES VALIDATED. Ready for Backup.")
    else:
        print("RESULT: MISSING SOURCES. Please check paths.")

if __name__ == "__main__":
    validate()
