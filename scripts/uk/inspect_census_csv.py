import pandas as pd
import zipfile
from pathlib import Path

zip_path = Path(r"d:\Location-Analyzer-Prediction-\data\uk_data\census2021-ts062.zip")
csv_filename = "census2021-ts062-oa.csv"

with zipfile.ZipFile(zip_path, 'r') as z:
    with z.open(csv_filename) as f:
        df = pd.read_csv(f, nrows=5)
        print("Census TS062 Columns:")
        for col in df.columns:
            print(f" - {col}")
        print("\nSample Data (First row):")
        print(df.iloc[0].to_dict())
