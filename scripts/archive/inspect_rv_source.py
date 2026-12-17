"""
Inspect the RV source file - focused on geography levels.
"""
import pandas as pd
from pathlib import Path

RV_PATH = Path('d:/Location-Analyzer-Prediction-/data/uk_data/ndr_stock_oa_2025/SOP_OA_rv_retail.csv')

df = pd.read_csv(RV_PATH)
print(f"Total rows: {len(df)}")
print(f"\nGeography level distribution:")
print(df['geography'].value_counts())
print(f"\narea_code prefixes:")
prefixes = df['area_code'].str[:3].value_counts().head(20)
print(prefixes)

# Check for OA-level data (E00xxxxxx)
oa_rows = df[df['area_code'].str.match(r'^E00\d{6}$', na=False)]
lsoa_rows = df[df['area_code'].str.match(r'^E01\d{6}$', na=False)]
msoa_rows = df[df['area_code'].str.match(r'^E02\d{6}$', na=False)]
wales_oa = df[df['area_code'].str.match(r'^W00\d{6}$', na=False)]

print(f"\nE00 (OA) rows: {len(oa_rows)}")
print(f"E01 (LSOA) rows: {len(lsoa_rows)}")
print(f"E02 (MSOA) rows: {len(msoa_rows)}")
print(f"W00 (Wales OA) rows: {len(wales_oa)}")

if len(lsoa_rows) > 0:
    print(f"\nLSOA sample (latest year column '{df.columns[-1]}'):")
    print(lsoa_rows[['area_code', 'area_name', df.columns[-1]]].head(10).to_string())
