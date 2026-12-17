
import pandas as pd
import os

def inspect_excel():
    base_path = r"d:\Location-Analyzer-Prediction-\data\uk_data"
    
    # 1. Ethnicity File
    ethnicity_file = os.path.join(base_path, "census-2021-main-statistics-for-northern-ireland-phase-1-all-tables", "census-2021-ms-b16.xlsx")
    print(f"\n--- INSPECTING: {os.path.basename(ethnicity_file)} ---")
    try:
        xl = pd.ExcelFile(ethnicity_file)
        print(f"Sheets: {xl.sheet_names}")
        # Typically the second sheet (index 1) has the data
        df = pd.read_excel(xl, sheet_name=1, nrows=5)
        print("Columns:", df.columns.tolist())
        print(df.head())
    except Exception as e:
        print(f"Error: {e}")

    # 2. Workplace File
    workplace_file = os.path.join(base_path, "census-2021-alternative-populations-for-northern-ireland-all-tables", "Workplace tables", "census-2021-apwp001.xlsx")
    print(f"\n--- INSPECTING: {os.path.basename(workplace_file)} ---")
    try:
        xl = pd.ExcelFile(workplace_file)
        print(f"Sheets: {xl.sheet_names}")
        df = pd.read_excel(xl, sheet_name=1, nrows=5)
        print("Columns:", df.columns.tolist())
        print(df.head())
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    inspect_excel()
