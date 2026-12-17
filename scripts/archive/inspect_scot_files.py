
import pandas as pd
from pathlib import Path

def inspect_file(path, name):
    print(f"\n--- Inspecting {name} ---")
    try:
        with open(path, 'r', encoding='utf-8', errors='ignore') as f:
            for i in range(5):
                print(f"Line {i}: {f.readline().strip()}")
    except Exception as e:
        print(f"Error reading {name}: {e}")

PROJECT_ROOT = Path('d:/Location-Analyzer-Prediction-')
SCOT_RESIDENTS = PROJECT_ROOT / 'data' / 'scottish_data' / 'Datazone2022' / 'Table UV101b - Usual resident population by sex by age (6).csv'
SCOT_DIVERSITY = PROJECT_ROOT / 'data' / 'scottish_data' / 'census_2022_clean.csv'

inspect_file(str(SCOT_RESIDENTS), "SCOT_RESIDENTS")
inspect_file(str(SCOT_DIVERSITY), "SCOT_DIVERSITY")
