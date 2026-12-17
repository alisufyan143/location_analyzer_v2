
import pandas as pd
from pathlib import Path

PROJECT_ROOT = Path('d:/Location-Analyzer-Prediction-')
SCOT_ETHNIC = PROJECT_ROOT / 'data' / 'scottish_data' / 'Datazone2022' / 'Table UV201 - Ethnic group.csv'

def inspect_uv201():
    print("Inspecting UV201...")
    # Attempt to skip metadata
    df = pd.read_csv(str(SCOT_ETHNIC), skiprows=4)
    print("Columns:", df.columns.tolist())
    print("Head:\n", df.head(3).to_string())

if __name__ == "__main__":
    inspect_uv201()
