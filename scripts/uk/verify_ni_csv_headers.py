import pandas as pd
import os

NI_RAW_DIR = r"d:\Location-Analyzer-Prediction-\data\uk_data\ni_raw"

FILES = [
    "ethnicity_dz.csv",
    "religion_dz.csv",
    "labour_dz.csv"
]

def verify_csv_headers():
    for fname in FILES:
        path = os.path.join(NI_RAW_DIR, fname)
        print(f"\n--- {fname} ---")
        if not os.path.exists(path):
            print("File not found.")
            continue
            
        try:
            # Read first few lines
            df = pd.read_csv(path, nrows=5)
            print("Columns Found:")
            for col in df.columns:
                print(f"  - {col}")
            print("Sample Row:")
            print(df.iloc[0].to_dict())
        except Exception as e:
            print(f"Error: {e}")

if __name__ == "__main__":
    verify_csv_headers()
