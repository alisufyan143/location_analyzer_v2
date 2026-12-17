"""
Inspect the user-provided Stops.csv for transport coordinates.
"""
import csv
import os

STOPS_PATH = r"d:\Location-Analyzer-Prediction-\data\scottish_data\Stops.csv"

def inspect_stops():
    if not os.path.exists(STOPS_PATH):
        print(f"[ERR] File not found: {STOPS_PATH}")
        return

    print(f"Inspecting File: {STOPS_PATH}\n")
    
    with open(STOPS_PATH, "r", encoding="utf-8-sig") as f:
        # We'll load the file into memory to easily access middle/tail
        reader = list(csv.reader(f))
        total_rows = len(reader)
        
        if total_rows == 0:
            print("[ERR] File is empty.")
            return
            
        print(f"Total Rows: {total_rows}")
        
        # 1. Header and Head
        print("\n--- HEAD (Top 10) ---")
        for i in range(min(10, total_rows)):
            print(f"{i}: {reader[i]}")
            
        # 2. Middle
        print("\n--- MIDDLE (5 rows) ---")
        mid = total_rows // 2
        for i in range(max(0, mid-2), min(total_rows, mid+3)):
            print(f"{i}: {reader[i]}")
            
        # 3. Tail
        print("\n--- TAIL (Bottom 10) ---")
        for i in range(max(0, total_rows-10), total_rows):
            print(f"{i}: {reader[i]}")

if __name__ == "__main__":
    inspect_stops()
