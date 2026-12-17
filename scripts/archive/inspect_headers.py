
import pandas as pd
from pathlib import Path

V4_PATH = Path('d:/Location-Analyzer-Prediction-/data/processed/PHASE 3/v4_features_template.csv')
V3_PATH = Path('d:/Location-Analyzer-Prediction-/data/processed/PHASE 3/v3_master_combined.csv')

def inspect():
    v4 = pd.read_csv(V4_PATH, nrows=0)
    v3 = pd.read_csv(V3_PATH, nrows=0)
    
    print("\n--- V4 Columns ---")
    print(v4.columns.tolist())
    
    print("\n--- V3 Columns ---")
    print(v3.columns.tolist())
    
    overlap = set(v4.columns) & set(v3.columns)
    print("\n--- Overlapping Columns ---")
    print(list(overlap))

if __name__ == "__main__":
    inspect()
