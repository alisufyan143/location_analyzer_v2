import pandas as pd
import os

file_path = r"d:\Location-Analyzer-Prediction-\data\uk_data\datasetfinal.xlsx"

try:
    xl = pd.ExcelFile(file_path)
    print(f"Sheet names: {xl.sheet_names}")
    
    # Usually the data is in the first few sheets. Let's look at the first few rows of sheets that look relevant.
    for sheet in xl.sheet_names:
        if "data" in sheet.lower() or "table" in sheet.lower() or "1" in sheet:
            print(f"\n--- Head of sheet: {sheet} ---")
            df = pd.read_excel(file_path, sheet_name=sheet, nrows=10)
            print(df.to_string())
except Exception as e:
    print(f"Error reading XLSX: {e}")
