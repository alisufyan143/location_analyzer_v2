"""Verify end-to-end data retrieval: Postcode -> 2011 DZ -> SIMD Indicators."""
import csv
import os

def verify():
    bulk_path = "data/scottish_data/simd_2020v2_postcode_lookup_bulk.csv"
    ind_path = "data/scottish_data/simd_2020v2_indicators.csv"

    if not os.path.exists(bulk_path) or not os.path.exists(ind_path):
        print("Required CSV files missing!")
        return

    # 1. Postcode to DZ lookup
    print("Loading postcode lookup...")
    pc_to_dz = {}
    with open(bulk_path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            pc_to_dz[row["Postcode"].replace(" ", "").upper()] = row["DZ"]

    # 2. DZ to Indicators lookup
    print("Loading indicators...")
    dz_to_data = {}
    with open(ind_path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            dz_to_data[row["Data_Zone"]] = row

    # Test postcodes
    test_pcs = ["G1 1XW", "EH1 1RE", "AB10 1AQ", "DD1 1XA"]
    print("\n" + "="*60)
    print("END-TO-END VERIFICATION")
    print("="*60)
    
    for pc in test_pcs:
        clean_pc = pc.replace(" ", "").upper()
        dz2011 = pc_to_dz.get(clean_pc)
        print(f"\nPostcode: {pc}")
        print(f"  Mapped 2011 Data Zone: {dz2011}")
        
        if dz2011 and dz2011 in dz_to_data:
            d = dz_to_data[dz2011]
            print(f"  Council Area:    {d['Council_area']}")
            print(f"  Income Rate:     {d['Income_rate']}%")
            print(f"  Employment Rate: {d['Employment_rate']}%")
            print(f"  Income Count:    {d['Income_count']}")
            print(f"  Employ. Count:   {d['Employment_count']}")
            print("  [SUCCESS] Full economic profile captured.")
        else:
            print("  [ERROR] Data lookup failed for this postcode.")

    print("\n" + "="*60)

if __name__ == "__main__":
    verify()
