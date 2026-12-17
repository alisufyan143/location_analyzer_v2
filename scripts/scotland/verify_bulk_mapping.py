"""
Verify mapping of bulk Census 2022 Data Zone files to V3 Features.
"""
import csv
import os

BULK_DIR = r"d:\Location-Analyzer-Prediction-\data\scottish_data\Datazone2022"
TARGET_DZ = "S01010260" # Glasgow (G1 1XW)

FILES = {
    "NS-SeC": "Table UV607 - National Statistics Socio-economic Classification (NS-SeC).csv",
    "Ethnicity": "Table UV201 - Ethnic group.csv",
    "Religion": "Table UV205 - Religion.csv",
    "Economic": "Table UV601 - Economic activity.csv"
}

def verify_mapping():
    print(f"Verifying mapping for Data Zone: {TARGET_DZ}\n")
    
    # 1. NS-SeC -> Social Grade
    path = os.path.join(BULK_DIR, FILES["NS-SeC"])
    ab, c1c2, de = 0, 0, 0
    total_sec = 0
    
    print(f"--- Social Grade Mapping (UV607) ---")
    with open(path, "r", encoding="utf-8") as f:
        reader = csv.reader(f)
        for row in reader:
            if not row or row[0] != TARGET_DZ: continue
            
            cat = row[1]
            val_str = row[2].replace("-", "0").replace(",", "")
            val = int(val_str) if val_str.isdigit() else 0
            
            if cat == "All people aged 16 and over":
                total_sec = val
                continue
            
            # Mapping logic
            if any(x in cat for x in ["L1:", "L2:", "L3:"]):
                ab += val
            elif any(x in cat for x in ["L4:", "L5:", "L6:", "L7:", "L8:", "L9:", "L10:", "L11:"]):
                c1c2 += val
            elif any(x in cat for x in ["L12:", "L13:", "L14.1:", "L14.2:"]):
                de += val
    
    print(f"  Total 16+: {total_sec}")
    print(f"  AB (L1-L3): {ab} ({ab/total_sec*100:.1f}%)" if total_sec else "  AB: N/A")
    print(f"  C1/C2 (L4-L11): {c1c2} ({c1c2/total_sec*100:.1f}%)" if total_sec else "  C1/C2: N/A")
    print(f"  DE (L12-L14): {de} ({de/total_sec*100:.1f}%)" if total_sec else "  DE: N/A")
    print(f"  (Note: L15 Students excluded from these buckets)")

    # 2. Ethnicity
    print(f"\n--- Ethnicity Mapping (UV201) ---")
    path = os.path.join(BULK_DIR, FILES["Ethnicity"])
    total_eth, white = 0, 0
    with open(path, "r", encoding="utf-8") as f:
        reader = csv.reader(f)
        for row in reader:
            if not row or row[0] != TARGET_DZ: continue
            cat, val_str = row[1], row[2].replace("-", "0").replace(",", "")
            val = int(val_str) if val_str.isdigit() else 0
            if "All people" in cat: total_eth = val
            if "White: Total" in cat: white = val
    
    print(f"  Total: {total_eth}")
    print(f"  White: {white}")
    print(f"  Non-White: {total_eth - white} ({(total_eth - white)/total_eth*100:.1f}%)" if total_eth else "  Non-White: N/A")

    # 3. Religion
    print(f"\n--- Religion Mapping (UV205) ---")
    path = os.path.join(BULK_DIR, FILES["Religion"])
    muslim = 0
    with open(path, "r", encoding="utf-8") as f:
        reader = csv.reader(f)
        for row in reader:
            if not row or row[0] != TARGET_DZ: continue
            cat, val_str = row[1], row[2].replace("-", "0").replace(",", "")
            val = int(val_str) if val_str.isdigit() else 0
            if "Muslim" in cat: muslim = val
    
    print(f"  Muslim: {muslim} ({muslim/total_eth*100:.1f}%)" if total_eth else "  Muslim: N/A")

if __name__ == "__main__":
    verify_mapping()
