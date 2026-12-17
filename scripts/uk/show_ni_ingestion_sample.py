import pandas as pd
import os

NI_RAW_DIR = r"d:\Location-Analyzer-Prediction-\data\uk_data\ni_raw"

FILES = {
    "Population": (os.path.join(NI_RAW_DIR, "phase1", "census-2021-ms-a01.xlsx"), "DZ"),
    "Households": (os.path.join(NI_RAW_DIR, "phase1", "census-2021-ms-e01.xlsx"), "DZ"),
    "Ethnicity": (os.path.join(NI_RAW_DIR, "ethnicity_dz.csv"), None),
    "Religion": (os.path.join(NI_RAW_DIR, "religion_dz.csv"), None),
    "Labour": (os.path.join(NI_RAW_DIR, "labour_dz.csv"), None),
}

def show_samples():
    for name, (path, sheet) in FILES.items():
        print(f"\n{'='*20} {name} Sample {'='*20}")
        if not os.path.exists(path):
            print(f"File missing: {path}")
            continue
            
        try:
            if path.endswith('.xlsx'):
                # Skip ONS headers (usually 5 rows)
                df = pd.read_excel(path, sheet_name=sheet, skiprows=5)
            else:
                df = pd.read_csv(path)
            
            print(f"Total Rows: {len(df)}")
            print("Columns:", df.columns.tolist())
            print("\nFirst 3 rows:")
            print(df.head(3).to_string(index=False))
            
            # For pivoted data (Ethnicity, Religion, Labour), show unique categories
            if "Label" in "".join(df.columns) or "all usual residents" not in "".join(df.columns).lower():
                label_col = [c for c in df.columns if "Label" in c]
                if label_col:
                    print(f"\nUnique Categories in {label_col[0]}:")
                    print(df[label_col[0]].unique().tolist())
                    
        except Exception as e:
            print(f"Error reading {name}: {e}")

if __name__ == "__main__":
    show_samples()
