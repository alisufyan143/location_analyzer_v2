import pandas as pd
import os

NI_RAW_DIR = r"d:\Location-Analyzer-Prediction-\data\uk_data\ni_raw"

def get_clean_sample(name, path, sheet=None, skiprows=0, is_csv=False):
    try:
        if is_csv:
            df = pd.read_csv(path, nrows=5)
        else:
            df = pd.read_excel(path, sheet_name=sheet, skiprows=skiprows, nrows=5)
        
        print(f"\n--- {name} ({os.path.basename(path)}) ---")
        print(f"Columns: {df.columns.tolist()}")
        print("First Row Data:")
        print(df.iloc[0].to_dict())
        
        if "Label" in df.columns:
            print(f"Unique Labels (first 10): {df.iloc[:, df.columns.get_loc('Label' if 'Label' in df.columns else df.columns[-2])].unique().tolist()}")
            
    except Exception as e:
        print(f"Error {name}: {e}")

if __name__ == "__main__":
    get_clean_sample("Population", os.path.join(NI_RAW_DIR, "phase1", "census-2021-ms-a01.xlsx"), sheet="DZ", skiprows=5)
    get_clean_sample("Households", os.path.join(NI_RAW_DIR, "phase1", "census-2021-ms-e01.xlsx"), sheet="DZ", skiprows=5)
    get_clean_sample("Ethnicity", os.path.join(NI_RAW_DIR, "ethnicity_dz.csv"), is_csv=True)
    get_clean_sample("Religion", os.path.join(NI_RAW_DIR, "religion_dz.csv"), is_csv=True)
    get_clean_sample("Labour", os.path.join(NI_RAW_DIR, "labour_dz.csv"), is_csv=True)
