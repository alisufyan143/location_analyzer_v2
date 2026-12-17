import pandas as pd
import os
import glob

NI_RAW_DIR = r"d:\Location-Analyzer-Prediction-\data\uk_data\ni_raw"

# We found these files in the previous step
FILES_TO_INSPECT = {
    "Population": os.path.join(NI_RAW_DIR, "phase1", "census-2021-ms-a01.xlsx"),
    "Ethnicity": os.path.join(NI_RAW_DIR, "phase1", "census-2021-ms-b01.xlsx"),
    "Households": os.path.join(NI_RAW_DIR, "phase1", "census-2021-ms-e01.xlsx"),
    "Economic": os.path.join(NI_RAW_DIR, "phase3", "census-2021-ms-f01.xlsx"),
}

def identify_religion_file():
    phase1_dir = os.path.join(NI_RAW_DIR, "phase1")
    potential_files = glob.glob(os.path.join(phase1_dir, "census-2021-ms-b*.xlsx"))
    
    print(f"\nSearching for Religion Table in {len(potential_files)} files...")
    for f in potential_files:
        try:
            xl = pd.ExcelFile(f)
            # Check the first sheet title or name
            df = pd.read_excel(f, sheet_name=xl.sheet_names[0], nrows=5, header=None)
            full_text = df.to_string().lower()
            if "religion" in full_text:
                print(f"✅ FOUND Religion table: {os.path.basename(f)}")
                return f
        except:
            continue
    return None

def inspect_headers(name, path):
    print(f"\n--- Inspecting {name} ({os.path.basename(path)}) ---")
    try:
        xl = pd.ExcelFile(path)
        # We need to find the "Small Area" or "SA" sheet
        sa_sheet = next((s for s in xl.sheet_names if "Small Area" in s or "SA" in s), None)
        
        if not sa_sheet:
            print(f"❌ Could not find Small Area sheet in {xl.sheet_names}")
            return
            
        print(f"Using sheet: {sa_sheet}")
        # Read with header discovery (usually row 3-5)
        df = pd.read_excel(path, sheet_name=sa_sheet, nrows=10)
        
        # Print column names
        print(f"Columns: {df.columns.tolist()[:10]} ...")
        # Print first 2 data rows
        print("Data Preview:")
        print(df.head(2).to_string())
        
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    rel_file = identify_religion_file()
    if rel_file:
        FILES_TO_INSPECT["Religion"] = rel_file
        
    for name, path in FILES_TO_INSPECT.items():
        if os.path.exists(path):
            inspect_headers(name, path)
        else:
            print(f"Missing file: {path}")
