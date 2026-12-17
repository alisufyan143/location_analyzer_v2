import pandas as pd
import os
import glob

NI_RAW_DIR = r"d:\Location-Analyzer-Prediction-\data\uk_data\ni_raw"

def scan_all_sheets():
    files = glob.glob(os.path.join(NI_RAW_DIR, "**", "*.xlsx"), recursive=True)
    print(f"Found {len(files)} XLSX files.")
    
    results = []
    for f in files:
        try:
            xl = pd.ExcelFile(f)
            dz_sheets = [s for s in xl.sheet_names if "DZ" in s or "Data Zone" in s or "Small Area" in s or "SA" in s]
            if dz_sheets:
                results.append({
                    "file": os.path.basename(f),
                    "dz_sheets": dz_sheets,
                    "all_sheets": xl.sheet_names
                })
        except:
            continue
            
    df = pd.DataFrame(results)
    print("\n--- Files with Data Zone Sheets ---")
    print(df.to_string())

if __name__ == "__main__":
    scan_all_sheets()
