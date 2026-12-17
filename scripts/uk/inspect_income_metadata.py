import pandas as pd
import os

file_path = r"d:\Location-Analyzer-Prediction-\data\uk_data\datasetfinal.xlsx"

try:
    # Read the 'Metadata' or 'Notes' sheet to understand the figures
    metadata = pd.read_excel(file_path, sheet_name='Metadata')
    print("\n--- Metadata ---")
    print(metadata.to_string())
    
    notes = pd.read_excel(file_path, sheet_name='Notes')
    print("\n--- Notes ---")
    print(notes.to_string())
    
except Exception as e:
    print(f"Error reading Metadata/Notes: {e}")
