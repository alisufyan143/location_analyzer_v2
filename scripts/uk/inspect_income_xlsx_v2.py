import pandas as pd
import os

file_path = r"d:\Location-Analyzer-Prediction-\data\uk_data\datasetfinal.xlsx"

try:
    # Read the 'Total annual income' sheet
    # ONS sheets usually have headers in rows 4 or 5. Let's find the header.
    df = pd.read_excel(file_path, sheet_name='Total annual income', nrows=15)
    print("\n--- Rows 0-15 of 'Total annual income' ---")
    print(df.to_string())
    
except Exception as e:
    print(f"Error reading XLSX: {e}")
