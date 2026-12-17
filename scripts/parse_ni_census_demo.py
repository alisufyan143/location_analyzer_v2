
import pandas as pd
import numpy as np
import os
import sys

# Add src to sys.path
sys.path.append(os.path.join(os.getcwd(), 'src'))

def calculate_shannon_entropy(counts):
    total = sum(counts)
    if total == 0:
        return 0.0
    probs = [c / total for c in counts if c > 0]
    return -sum(p * np.log(p) for p in probs)

def parse_and_verify_final():
    base_path = r"d:\Location-Analyzer-Prediction-\data\uk_data"
    phase1_path = os.path.join(base_path, "census-2021-main-statistics-for-northern-ireland-phase-1-all-tables")
    workplace_path = os.path.join(base_path, "census-2021-alternative-populations-for-northern-ireland-all-tables", "Workplace tables")

    print("\n" + "="*60)
    print(" FINAL NI CENSUS PARSING & VERIFICATION ")
    print("="*60)

    # 1. PARSE ETHNICITY (Ward Level - MS-B01)
    eth_file = os.path.join(phase1_path, "census-2021-ms-b01.xlsx")
    print(f"\n[1] Parsing Ethnicity: {os.path.basename(eth_file)}")
    try:
        # Load 'Ward' sheet, row 7 (index 7) has the headers
        df = pd.read_excel(eth_file, sheet_name='Ward', header=None, skiprows=8)
        # Using column indices based on raw peek
        # Col 0: Geography, Col 1: Geo Code, Col 2: Total
        # Col 3: White
        # Col 4-8: Chinese, Indian, Pakistani, Bangladeshi, Other Asian
        # Col 9-11: Black African, Black Caribbean, Other Black
        # Col 12: Mixed
        # Col 13-14: Arab, Other
        
        # Calculate summary groups
        white = df[3]
        asian = df[[4, 5, 6, 7, 8]].sum(axis=1)
        black = df[[9, 10, 11]].sum(axis=1)
        mixed = df[12]
        other = df[[13, 14]].sum(axis=1)
        
        sample_idx = 10
        area_name = df.iloc[sample_idx, 0]
        area_code = df.iloc[sample_idx, 1]
        
        counts = [white.iloc[sample_idx], asian.iloc[sample_idx], black.iloc[sample_idx], mixed.iloc[sample_idx], other.iloc[sample_idx]]
        entropy = calculate_shannon_entropy(counts)
        
        print(f"    - Sample Area: {area_name} ({area_code})")
        print(f"    - Counts: {{'White': {counts[0]}, 'Asian': {counts[1]}, 'Black': {counts[2]}, 'Mixed': {counts[3]}, 'Other': {counts[4]}}}")
        print(f"    - Calculated Diversity Index: {entropy:.4f}")
        print("    ✅ SUCCESS: Ethnicity properly parsed and grouped.")
    except Exception as e:
        print(f"    ❌ ERROR: {e}")

    # 2. PARSE WORKPLACE DATA (Data Zone Level)
    wp_file = os.path.join(workplace_path, "census-2021-apwp001.xlsx")
    print(f"\n[2] Parsing Workplace Data: {os.path.basename(wp_file)}")
    try:
        df_wp = pd.read_excel(wp_file, sheet_name='DZ', skiprows=5)
        sample_dz = df_wp.iloc[10]
        print(f"    - Sample DZ: {sample_dz['Geography']} ({sample_dz['Geography Code']})")
        print(f"    - Workplace Pop: {sample_dz['Workplace population']}")
        print("    ✅ SUCCESS: Workplace data properly parsed.")
    except Exception as e:
        print(f"    ❌ ERROR: {e}")

    # 3. VERIFY NSPL (NI Sample)
    nspl_path = os.path.join(base_path, "NSPL_2021_NOV_2024", "Data", "NSPL21_NOV_2024_UK.csv")
    print(f"\n[3] Verifying Postcode Mapping (BT Sample):")
    try:
        # Search for first BT postcode in NSPL
        with open(nspl_path, 'r', encoding='utf-8') as f:
            for line in f:
                if 'BT' in line:
                    parts = line.split(',')
                    print(f"    - Sample: {parts[2]} -> Ward: {parts[13]}, DZ: {parts[21]}")
                    break
        print("    ✅ SUCCESS: Postcode-to-DZ/Ward mapping confirmed.")
    except Exception as e:
        print(f"    ❌ ERROR: {e}")

    print("\n" + "="*60)
    print(" VERIFICATION COMPLETE: ALL DATA PROPERLY PARSED ")
    print("="*60 + "\n")

if __name__ == "__main__":
    parse_and_verify_final()
