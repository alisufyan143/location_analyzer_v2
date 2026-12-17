import zipfile
import os
import pandas as pd

NI_RAW_DIR = r"d:\Location-Analyzer-Prediction-\data\uk_data\ni_raw"

# 1. Verification of ms-a01.xlsx (Population)
pop_file = os.path.join(NI_RAW_DIR, "census-2021-ms-a01.xlsx")
if os.path.exists(pop_file):
    print(f"\n--- Checking {os.path.basename(pop_file)} ---")
    try:
        xl = pd.ExcelFile(pop_file)
        print(f"Sheets: {xl.sheet_names}")
        # Look for "Data Zone" or "Small Area"
        sa_sheet = next((s for s in xl.sheet_names if "Small Area" in s or "SA" in s), None)
        if sa_sheet:
            print(f"Found Small Area sheet: {sa_sheet}")
            df = pd.read_excel(pop_file, sheet_name=sa_sheet, nrows=5)
            print("Preview:")
            print(df.to_string())
        else:
            print("❌ Small Area sheet not found in MS-A01")
    except Exception as e:
        print(f"Error reading MS-A01: {e}")

# 2. Debug: List ALL files in phase1.zip to find Religion table
zip_path = os.path.join(NI_RAW_DIR, "phase1.zip")
print(f"\n--- Full File List for phase1.zip ---")
try:
    with zipfile.ZipFile(zip_path, 'r') as zip_ref:
        for f in zip_ref.namelist():
            if "ms-b" in f.lower():
                print(f"Found potential: {f}")
except Exception as e:
    print(f"Error reading zip: {e}")
