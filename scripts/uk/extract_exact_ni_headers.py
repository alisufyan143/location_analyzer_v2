import pandas as pd
import os

NI_RAW_DIR = r"d:\Location-Analyzer-Prediction-\data\uk_data\ni_raw"

def get_exact_headers(name, path, sheet=None, skiprows=0, is_csv=False):
    print(f"\n--- {name} Strict Schema ---")
    try:
        if is_csv:
            df = pd.read_csv(path, nrows=0)
        else:
            df = pd.read_excel(path, sheet_name=sheet, skiprows=skiprows, nrows=0)
        
        print(f"FILE: {os.path.basename(path)}")
        print(f"COLUMNS: {df.columns.tolist()}")
    except Exception as e:
        print(f"ERROR: {e}")

if __name__ == "__main__":
    get_exact_headers("Population", os.path.join(NI_RAW_DIR, "phase1", "census-2021-ms-a01.xlsx"), sheet="DZ", skiprows=5)
    get_exact_headers("Households", os.path.join(NI_RAW_DIR, "phase1", "census-2021-ms-e01.xlsx"), sheet="DZ", skiprows=5)
    get_exact_headers("Ethnicity", os.path.join(NI_RAW_DIR, "ethnicity_dz.csv"), is_csv=True)
    get_exact_headers("Religion", os.path.join(NI_RAW_DIR, "religion_dz.csv"), is_csv=True)
    get_exact_headers("Labour", os.path.join(NI_RAW_DIR, "labour_dz.csv"), is_csv=True)
