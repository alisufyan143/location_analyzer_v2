import pandas as pd
import os
import glob

NI_RAW_DIR = r"d:\Location-Analyzer-Prediction-\data\uk_data\ni_raw"

def get_xlsx_mapping(path):
    print(f"\nScanning: {os.path.basename(path)}")
    try:
        xl = pd.ExcelFile(path)
        sheet_name = "DZ" if "DZ" in xl.sheet_names else "Data Zone" if "Data Zone" in xl.sheet_names else None
        if not sheet_name:
            # Fallback: check all sheets for "N20" pattern
            for s in xl.sheet_names:
                df_peek = pd.read_excel(path, sheet_name=s, nrows=20, header=None)
                if df_peek.to_string().find("N20") != -1:
                    sheet_name = s
                    break
        
        if not sheet_name:
            print("❌ No Data Zone sheet found.")
            return

        # Find the header row (has 'Geography Code')
        df_full = pd.read_excel(path, sheet_name=sheet_name, nrows=20, header=None)
        header_row = -1
        for i, row in df_full.iterrows():
            if any("geography code" in str(val).lower() for val in row):
                header_row = i
                break
        
        if header_row == -1:
            print("❌ Could not find 'Geography Code' header.")
            return

        df = pd.read_excel(path, sheet_name=sheet_name, skiprows=header_row)
        print(f"Header Row: {header_row}")
        print(f"Columns: {df.columns.tolist()}")
        print("Data Row 0:")
        print(df.iloc[0].to_dict())
        
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    # Check Phase 1 and Phase 3 folders
    folders = [os.path.join(NI_RAW_DIR, "phase1"), os.path.join(NI_RAW_DIR, "phase3")]
    
    # Files we definitely need
    targets = [
        "ms-a01", # Pop
        "ms-b01", # Ethnicity
        "ms-b21", # Religion (if found)
        "ms-f01", # Economic
        "ms-h16", # Social Grade (if found)
    ]
    
    for folder in folders:
        if not os.path.exists(folder): continue
        for target in targets:
            matches = glob.glob(os.path.join(folder, f"*{target}*.xlsx"))
            for match in matches:
                get_xlsx_mapping(match)
