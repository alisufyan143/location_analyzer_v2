import pandas as pd
import zipfile
from pathlib import Path

zip_path = Path(r"d:\Location-Analyzer-Prediction-\data\uk_data\census2021-ts062.zip")
csv_filename = "census2021-ts062-oa.csv"

with zipfile.ZipFile(zip_path, 'r') as z:
    with z.open(csv_filename) as f:
        # Read the geography code column only to check prefixes
        df = pd.read_csv(f, usecols=['geography code'])
        prefixes = df['geography code'].str[0].unique()
        print(f"Geography Prefixes in TS062: {prefixes}")
        
        ni_count = df[df['geography code'].str.startswith('N', na=False)].shape[0]
        scot_count = df[df['geography code'].str.startswith('S', na=False)].shape[0]
        print(f"NI Records (N prefix): {ni_count}")
        print(f"Scotland Records (S prefix): {scot_count}")
