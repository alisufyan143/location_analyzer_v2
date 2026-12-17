import pandas as pd
import os

DATA_DIR = r"d:\Location-Analyzer-Prediction-\data\uk_data"
CENSUS_DIR = os.path.join(DATA_DIR, "census_raw")

FILES = {
    "pop": "census2021-ts001-oa.csv",
    "eth": "census2021-ts021-oa.csv",
    "rel": "census2021-ts030-oa.csv",
    "eco": "census2021-ts066-oa.csv"
}

def inspect():
    for key, fname in FILES.items():
        path = os.path.join(CENSUS_DIR, fname)
        if not os.path.exists(path): continue
            
        print(f"\n--- {key} ({fname}) ---")
        df = pd.read_csv(path, nrows=0)
        # Filter for relevant columns to avoid huge logs but get exact names
        for col in df.columns:
            if any(x in col.lower() for x in ["total", "household", "white", "muslim", "unemployed", "active", "geography code"]):
                print(col)

if __name__ == "__main__":
    inspect()
