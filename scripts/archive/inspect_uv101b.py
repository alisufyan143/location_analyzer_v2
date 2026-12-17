
import pandas as pd
from pathlib import Path

PROJECT_ROOT = Path('d:/Location-Analyzer-Prediction-')
SCOT_RESIDENTS = PROJECT_ROOT / 'data' / 'scottish_data' / 'Datazone2022' / 'Table UV101b - Usual resident population by sex by age (6).csv'

def inspect_uv101b():
    print("Inspecting UV101b...")
    df = pd.read_csv(str(SCOT_RESIDENTS), skiprows=4)
    print("Columns:", df.columns.tolist())
    print("Head:\n", df.head(3).to_string())

if __name__ == "__main__":
    inspect_uv101b()
