import pandas as pd
import os

NI_RAW_DIR = r"d:\Location-Analyzer-Prediction-\data\uk_data\ni_raw"

FILES = {
    "Population": os.path.join(NI_RAW_DIR, "phase1", "census-2021-ms-a01.xlsx"),
    "Ethnicity": os.path.join(NI_RAW_DIR, "phase1", "census-2021-ms-b01.xlsx"),
    "Households": os.path.join(NI_RAW_DIR, "phase1", "census-2021-ms-e01.xlsx"),
    "Labour": os.path.join(NI_RAW_DIR, "phase3", "census-2021-ms-f01.xlsx"),
}

def inspect_dz_data(name, path):
    print(f"\n--- {name} ({os.path.basename(path)}) ---")
    try:
        xl = pd.ExcelFile(path)
        # Try "DZ" sheet or look for geography column in the first major data sheet
        sheet_name = "DZ" if "DZ" in xl.sheet_names else xl.sheet_names[1] if len(xl.sheet_names) > 1 else xl.sheet_names[0]
        
        print(f"Reading sheet: {sheet_name}")
        # Skip standard ONS titles (usually 3-4 rows)
        df = pd.read_excel(path, sheet_name=sheet_name, nrows=10, skiprows=3)
        
        print(f"Columns: {df.columns.tolist()}")
        print("Sample Data:")
        print(df.head(3).to_string())
        
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    for name, path in FILES.items():
        if os.path.exists(path):
            inspect_dz_data(name, path)
        else:
            print(f"File missing: {path}")
