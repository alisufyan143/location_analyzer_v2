
import pandas as pd
from pathlib import Path

PROJECT_ROOT = Path('d:/Location-Analyzer-Prediction-')
SCOT_SSPL = PROJECT_ROOT / 'data' / 'scottish_data' / 'sspl-2026-1' / 'SingleRecord.csv'
SCOT_WORKPLACE = PROJECT_ROOT / 'data' / 'scottish_data' / 'scotlands-census-2022-workplace-population-tables-17-june-2025.xlsx'
SCOT_ETHNIC = PROJECT_ROOT / 'data' / 'scottish_data' / 'Datazone2022' / 'Table UV201 - Ethnic group.csv'

def test_parsing():
    print("Testing UV201 parsing...")
    try:
        # Try different skip values
        for s in range(4, 10):
            df = pd.read_csv(str(SCOT_ETHNIC), skiprows=s, names=['Key', 'Value'], on_bad_lines='skip', nrows=5)
            print(f"\nSkip {s} head:")
            print(df.to_string())
    except Exception as e:
        print(f"UV201 error: {e}")

    print("\nTesting Workplace aggregation...")
    try:
        df_wp = pd.read_excel(str(SCOT_WORKPLACE), sheet_name='Table 1', skiprows=3)
        print("WP cols:", df_wp.columns.tolist())
        print("WP row 0:", df_wp.iloc[0].tolist())
    except Exception as e:
        print(f"WP error: {e}")

if __name__ == "__main__":
    test_parsing()
