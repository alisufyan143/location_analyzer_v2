"""Convert SIMD XLSX to CSV and verify key columns exist."""
import openpyxl
import csv
import os

# Convert XLSX -> CSV
print("Converting XLSX to CSV...")
wb = openpyxl.load_workbook("data/scottish_data/simd_2020v2_indicators.xlsx", read_only=True)
ws = wb["Data"]
with open("data/scottish_data/simd_2020v2_indicators.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    for row in ws.iter_rows(values_only=True):
        writer.writerow(row)
wb.close()

size = os.path.getsize("data/scottish_data/simd_2020v2_indicators.csv")
print(f"Converted to CSV: {size/1024:.1f} KB")

# Verify: lookup Glasgow Data Zone S01017410
print("\n--- Verification: Glasgow Data Zone S01017410 ---")
with open("data/scottish_data/simd_2020v2_indicators.csv", "r") as f:
    reader = csv.DictReader(f)
    for row in reader:
        if row["Data_Zone"] == "S01017410":
            print(f"  Council_area:      {row['Council_area']}")
            print(f"  Total_population:  {row['Total_population']}")
            print(f"  Income_rate:       {row['Income_rate']}")
            print(f"  Income_count:      {row['Income_count']}")
            print(f"  Employment_rate:   {row['Employment_rate']}")
            print(f"  Employment_count:  {row['Employment_count']}")
            print(f"  crime_rate:        {row['crime_rate']}")
            print(f"  drive_GP:          {row['drive_GP']}")
            break

# Also verify Edinburgh
print("\n--- Verification: Edinburgh Data Zone S01014714 ---")
with open("data/scottish_data/simd_2020v2_indicators.csv", "r") as f:
    reader = csv.DictReader(f)
    for row in reader:
        if row["Data_Zone"] == "S01014714":
            print(f"  Council_area:      {row['Council_area']}")
            print(f"  Total_population:  {row['Total_population']}")
            print(f"  Income_rate:       {row['Income_rate']}")
            print(f"  Income_count:      {row['Income_count']}")
            print(f"  Employment_rate:   {row['Employment_rate']}")
            print(f"  Employment_count:  {row['Employment_count']}")
            print(f"  crime_rate:        {row['crime_rate']}")
            print(f"  drive_GP:          {row['drive_GP']}")
            break

print("\n[DONE] SIMD 2020v2 indicators data is ready for local lookup.")
