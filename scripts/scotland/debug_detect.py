import sys
import os
import csv
from pathlib import Path

# Ensure src is in path
sys.path.append(os.path.abspath("src"))

from location_analyzer.data.scotland_resolver import ScotlandResolver
from location_analyzer.config import settings

def debug_scotland():
    resolver = ScotlandResolver()
    pc = "G1 1XW"
    print(f"Checking postcode: {pc}")
    result = resolver.is_scottish(pc)
    print(f"is_scottish: {result}")
    
    # Check manualy
    pc_clean = pc.replace(" ", "").upper()
    print(f"Clean postcode: {pc_clean}")
    
    sspl_path = settings.scotland.sspl_path
    print(f"SSPL Path: {sspl_path}")
    
    if os.path.exists(sspl_path):
        print("SSPL file exists.")
        with open(sspl_path, "r", encoding="utf-8-sig") as f:
            reader = csv.reader(f)
            header = next(reader)
            count = 0
            for row in reader:
                count += 1
                if row[0].replace(" ", "").upper() == pc_clean:
                    print(f"FOUND in SSPL! Row: {row}")
                    return
        print(f"Checked {count} rows. NOT FOUND.")
    else:
        print("SSPL file NOT FOUND!")

if __name__ == "__main__":
    debug_scotland()
