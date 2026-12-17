"""Cross-reference Data Zone codes between postcodes.io, SIMD ranks CSV, and SIMD indicators CSV."""
import csv

# 1. Check SIMD Indicators CSV
codes_ind = []
with open("data/scottish_data/simd_2020v2_indicators.csv", "r") as f:
    reader = csv.DictReader(f)
    for row in reader:
        codes_ind.append(row["Data_Zone"])

codes_ind_set = set(codes_ind)
codes_ind_sorted = sorted(codes_ind)
print(f"SIMD Indicators CSV:")
print(f"  Total Data Zones: {len(codes_ind)}")
print(f"  First 5: {codes_ind_sorted[:5]}")
print(f"  Last 5:  {codes_ind_sorted[-5:]}")
print(f"  S01017410 (Glasgow from postcodes.io): {'FOUND' if 'S01017410' in codes_ind_set else 'NOT FOUND'}")
print(f"  S01014714 (Edinburgh from postcodes.io): {'FOUND' if 'S01014714' in codes_ind_set else 'NOT FOUND'}")

# 2. Check SIMD Overall Ranks CSV
codes_rank = []
with open("data/scottish_data/simd_2020v2.csv", "r") as f:
    reader = csv.DictReader(f)
    for row in reader:
        codes_rank.append(row["DataZone"])

codes_rank_set = set(codes_rank)
codes_rank_sorted = sorted(codes_rank)
print(f"\nSIMD Overall Ranks CSV:")
print(f"  Total Data Zones: {len(codes_rank)}")
print(f"  First 5: {codes_rank_sorted[:5]}")
print(f"  Last 5:  {codes_rank_sorted[-5:]}")
print(f"  S01017410 (Glasgow): {'FOUND' if 'S01017410' in codes_rank_set else 'NOT FOUND'}")
print(f"  S01014714 (Edinburgh): {'FOUND' if 'S01014714' in codes_rank_set else 'NOT FOUND'}")

# 3. Compare the two sets
overlap = codes_ind_set & codes_rank_set
only_ind = codes_ind_set - codes_rank_set
only_rank = codes_rank_set - codes_ind_set
print(f"\nCross-reference:")
print(f"  Overlap: {len(overlap)}")
print(f"  Only in Indicators: {len(only_ind)}")
print(f"  Only in Ranks: {len(only_rank)}")

# 4. Find Glasgow council area zones in indicators
glasgow_zones = []
with open("data/scottish_data/simd_2020v2_indicators.csv", "r") as f:
    reader = csv.DictReader(f)
    for row in reader:
        if row["Council_area"] == "Glasgow City":
            glasgow_zones.append(row["Data_Zone"])

print(f"\nGlasgow City zones in indicators: {len(glasgow_zones)}")
if glasgow_zones:
    print(f"  First 5: {sorted(glasgow_zones)[:5]}")
    print(f"  Last 5:  {sorted(glasgow_zones)[-5:]}")
