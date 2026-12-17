"""
Final Verification of Step 3 using SSPL 2026 and Bulk Census data.
"""
import csv
import os

SSPL_PATH = r"d:\Location-Analyzer-Prediction-\data\scottish_data\sspl-2026-1\SingleRecord.csv"
BULK_DIR = r"d:\Location-Analyzer-Prediction-\data\scottish_data\Datazone2022"
TARGET_PC = "G1 1XW"

FILES = {
    "Ethnicity": "Table UV201 - Ethnic group.csv",
    "Religion": "Table UV205 - Religion.csv",
    "NS-SeC": "Table UV607 - National Statistics Socio-economic Classification (NS-SeC).csv"
}

def get_mapping(postcode):
    pc_clean = postcode.replace(" ", "").upper()
    with open(SSPL_PATH, "r", encoding="utf-8-sig") as f:
        reader = csv.reader(f)
        next(reader) # skip headers
        for row in reader:
            if row[0].replace(" ", "").upper() == pc_clean:
                return {
                    "dz2011": row[13],
                    "dz2022": row[12],
                    "oa2022": row[10]
                }
    return None

def verify():
    print(f"STEP 3 FINAL VERIFICATION: {TARGET_PC}")
    print("=" * 60)
    
    mapping = get_mapping(TARGET_PC)
    if not mapping:
        print("[ERR] Postcode not found in SSPL.")
        return
    
    dz22 = mapping["dz2022"]
    print(f"Resolved mapping: {TARGET_PC} -> 2022 Data Zone: {dz22}")
    
    results = {}

    # 1. Ethnicity
    with open(os.path.join(BULK_DIR, FILES["Ethnicity"]), "r", encoding="utf-8-sig") as f:
        reader = csv.reader(f)
        total, white = 0, 0
        for row in reader:
            if not row or row[0] != dz22: continue
            cat = row[1]
            val = int(row[2].replace("-", "0").replace(",", ""))
            if "All People" in cat: total = val
            if "White: Total" in cat: white = val
        results["population"] = total
        results["white"] = white
        results["non-white"] = total - white

    # 2. Religion
    with open(os.path.join(BULK_DIR, FILES["Religion"]), "r", encoding="utf-8-sig") as f:
        reader = csv.reader(f)
        muslim = 0
        for row in reader:
            if not row or row[0] != dz22: continue
            if "Muslim" in row[1]:
                muslim = int(row[2].replace("-", "0").replace(",", ""))
        results["muslim"] = muslim

    # 3. Social Grade (AB, C1/C2, DE)
    with open(os.path.join(BULK_DIR, FILES["NS-SeC"]), "r", encoding="utf-8-sig") as f:
        reader = csv.reader(f)
        total_16plus = 0
        ab, c1c2, de = 0, 0, 0
        for row in reader:
            if not row or row[0] != dz22: continue
            cat = row[1]
            val = int(row[2].replace("-", "0").replace(",", ""))
            if "All people aged 16 and over" in cat: total_16plus = val
            elif any(x in cat for x in ["L1:", "L2:", "L3:"]): ab += val
            elif any(x in cat for x in ["L4:", "L5:", "L6:", "L7:", "L8:", "L9:", "L10:", "L11:"]): c1c2 += val
            elif any(x in cat for x in ["L12:", "L13:", "L14.1:", "L14.2:"]): de += val
        
        results["total_16plus"] = total_16plus
        results["ab"] = ab
        results["c1/c2"] = c1c2
        results["de"] = de

    print("\nDEMOGRAPHIC FINDINGS:")
    print(f"  Population (2022): {results['population']}")
    print(f"  White:            {results['white']}")
    print(f"  Non-White:        {results['non-white']} ({results['non-white']/results['population']*100:.1f}%)")
    print(f"  Muslim:           {results['muslim']} ({results['muslim']/results['population']*100:.1f}%)")
    print(f"  Social Grade (16+ Total: {results['total_16plus']})")
    print(f"    AB:             {results['ab']} ({results['ab']/results['total_16plus']*100:.1f}%)")
    print(f"    C1/C2:          {results['c1/c2']} ({results['c1/c2']/results['total_16plus']*100:.1f}%)")
    print(f"    DE:             {results['de']} ({results['de']/results['total_16plus']*100:.1f}%)")
    print("=" * 60)

if __name__ == "__main__":
    verify()
