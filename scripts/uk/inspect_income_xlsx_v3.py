import pandas as pd
import os

file_path = r"d:\Location-Analyzer-Prediction-\data\uk_data\datasetfinal.xlsx"

try:
    # ONS files often have headers around row 4 (index 4)
    df = pd.read_excel(file_path, sheet_name='Total annual income', skiprows=4)
    print("\n--- Columns ---")
    print(df.columns.tolist())
    print("\n--- First 5 rows ---")
    print(df.head().to_string())
    
except Exception as e:
    print(f"Error reading XLSX: {e}")
