"""
Confirm column structure and sample data from the 2022 Bulk Census directory.
This script uses 2022 Data Zone codes (e.g., S01013482) found in your files.
"""
import csv
import os

BULK_DIR = r"d:\Location-Analyzer-Prediction-\data\scottish_data\Datazone2022"
# These are the files we need for Step 3 demographics
FILES_TO_CHECK = {
    "Ethnicity": "Table UV201 - Ethnic group.csv",
    "Religion": "Table UV205 - Religion.csv",
    "Social Grade": "Table UV607 - National Statistics Socio-economic Classification (NS-SeC).csv"
}

# Example 2022 Data Zone code found in your files
SAMPLE_DZ_2022 = "S01013482"

def confirm_columns():
    print(f"CONFIRMING COLUMNS FOR 2022 DATA ZONES")
    print("=" * 60)
    
    results = {}

    for label, filename in FILES_TO_CHECK.items():
        path = os.path.join(BULK_DIR, filename)
        if not os.path.exists(path):
            print(f"[ERR] File not found: {filename}")
            continue
            
        print(f"\nFILE: {filename}")
        print("-" * 40)
        
        with open(path, "r", encoding="utf-8-sig") as f:
            reader = csv.reader(f)
            data_rows = []
            
            # Find rows for our sample 2022 Data Zone
            for row in reader:
                if row and row[0].strip() == SAMPLE_DZ_2022:
                    data_rows.append(row)
            
            if data_rows:
                print(f"SUCCESS: Found data for 2022 Zone {SAMPLE_DZ_2022}")
                print(f"Captured Columns (Category | Value):")
                for r in data_rows:
                    category = r[1]
                    value = r[2]
                    print(f"  - {category.ljust(50)} : {value}")
                
                results[label] = "OK"
            else:
                print(f"[ERR] No data found for {SAMPLE_DZ_2022}. Check file format.")
                results[label] = "FAILED"

    print("\n" + "=" * 60)
    print("SUMMARY")
    for lab, res in results.items():
        print(f"  {lab.ljust(15)} : {res}")
    print("=" * 60)

if __name__ == "__main__":
    confirm_columns()
