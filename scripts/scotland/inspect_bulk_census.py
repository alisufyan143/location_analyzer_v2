"""
Inspect the column headers of the user-provided bulk Census 2022 CSVs.
"""
import csv
import os

BULK_DIR = r"d:\Location-Analyzer-Prediction-\data\scottish_data\Datazone2022"
FILES_TO_INSPECT = {
    "Ethnicity": "Table UV201 - Ethnic group.csv",
    "Religion": "Table UV205 - Religion.csv",
    "NS-SeC": "Table UV607 - National Statistics Socio-economic Classification (NS-SeC).csv",
    "Economic Activity": "Table UV601 - Economic activity.csv"
}

def inspect_columns():
    print(f"Inspecting bulk Census 2022 files in: {BULK_DIR}\n")
    
    for label, filename in FILES_TO_INSPECT.items():
        path = os.path.join(BULK_DIR, filename)
        if not os.path.exists(path):
            print(f"[ERR] File not found: {filename}")
            continue
            
        print(f"--- {label} ({filename}) ---")
        with open(path, "r", encoding="utf-8") as f:
            # Check for SuperWEB2 format (metadata at top)
            # We'll read first few lines to find the header row
            lines = []
            for _ in range(20):
                line = f.readline()
                if not line: break
                lines.append(line.strip())
            
            # Find the row that looks like a header (starts with geography or variable names)
            header_row = -1
            for i, line in enumerate(lines):
                if "Data Zone" in line or "DataZone" in line or "Geography" in line:
                    header_row = i
                    break
            
            if header_row != -1:
                # Re-parse as CSV from the header row
                f.seek(0)
                for _ in range(header_row):
                    f.readline()
                reader = csv.reader(f)
                headers = next(reader)
                print(f"Header Row (Index {header_row}):")
                for idx, h in enumerate(headers):
                    if h.strip():
                        print(f"  [{idx}] {h.strip()}")
                
                # Sample data
                try:
                    sample = next(reader)
                    print(f"Sample Data (First Data Zone):")
                    print(f"  {sample[:10]}...")
                except StopIteration:
                    print("  [WARN] No data rows found.")
            else:
                print("  [ERR] Could not identify header row in first 20 lines.")
                print("  First 5 lines raw:")
                for l in lines[:5]:
                    print(f"    {l}")
        print("\n")

if __name__ == "__main__":
    inspect_columns()
