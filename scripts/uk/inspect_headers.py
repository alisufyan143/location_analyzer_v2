import pandas as pd
import os

DATA_DIR = r"d:\Location-Analyzer-Prediction-\data\uk_data"
CENSUS_DIR = os.path.join(DATA_DIR, "census_raw")

FILES = {
    "pop": "census2021-ts001-oa.csv",
    "eth": "census2021-ts021-oa.csv",
    "rel": "census2021-ts030-oa.csv",
    "eco": "census2021-ts066-oa.csv",
    "imd": os.path.join("..", "imd_2019_england.csv")
}

def inspect():
    for key, fname in FILES.items():
        path = os.path.join(CENSUS_DIR, fname)
        if not os.path.exists(path):
            print(f"Skipping {key}: {path} not found")
            continue
            
        print(f"\n--- {key} ({fname}) ---")
        df = pd.read_csv(path, nrows=0)
        for i, col in enumerate(df.columns):
            print(f"{i}: {col}")

if __name__ == "__main__":
    inspect()
