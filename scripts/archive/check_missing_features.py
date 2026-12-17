
import pandas as pd
from pathlib import Path

TEMPLATE_PATH = Path('data/processed/PHASE 3/v4_features_template.csv')

def check_missing():
    if not TEMPLATE_PATH.exists():
        print(f"File not found: {TEMPLATE_PATH}")
        return

    df = pd.read_csv(str(TEMPLATE_PATH))
    print(f"Analyzing Template: {TEMPLATE_PATH}")
    print(f"Total Rows: {len(df)}")
    
    missing = df.isna().sum()
    print("\nMissing values per column:")
    print(missing[missing > 0].to_string())
    
    # List postcodes with missing data
    if missing.sum() > 0:
        print("\nPostcodes with ANY missing data:")
        bad_df = df[df.isna().any(axis=1)]
        for _, row in bad_df.iterrows():
            missing_cols = row.index[row.isna()].tolist()
            print(f"  {row['postcode']} -> Missing: {missing_cols}")

if __name__ == "__main__":
    check_missing()
