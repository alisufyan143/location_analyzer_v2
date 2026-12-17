import pandas as pd
import os

file_path = r"d:\Location-Analyzer-Prediction-\data\uk_data\datasetfinal.xlsx"

try:
    df = pd.read_excel(file_path, sheet_name='Total annual income', nrows=10, header=None)
    for i, row in df.iterrows():
        print(f"Row {i}: {row.tolist()}")
    
except Exception as e:
    print(f"Error reading XLSX: {e}")
