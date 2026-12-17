"""
Critical Feature Parity Verification Script
=============================================
Compares UnitedResolver output against V3 model's expected feature contract.
Tests England, Wales, and Scotland to ensure all 17 data features are present
and in the correct format (decimals 0.0-1.0, miles, integers).
"""
import sys, os, logging
sys.path.append(os.path.join(r"d:\Location-Analyzer-Prediction-", "src"))
logging.basicConfig(level=logging.WARNING)

from location_analyzer.data.united_resolver import UnitedResolver

# The 17 data features the V3 model expects from our data source
V3_EXPECTED_DATA_FEATURES = [
    "population",       # int (raw count)
    "households",       # int (raw count)
    "avg_household_income",  # int (£ per annum) - may be missing, handled by imputer
    "unemployment_rate", # float (0.0–1.0)
    "working",          # float (0.0–1.0)
    "unemployed",       # float (0.0–1.0)
    "ab",               # float (0.0–1.0)
    "c1/c2",            # float (0.0–1.0)
    "de",               # float (0.0–1.0)
    "white",            # float (0.0–1.0)
    "non-white",        # float (0.0–1.0)
    "percent_muslim",   # float (0.0–1.0)
    "Distance_to_Nearest_Station",     # float (miles)
    "Nearby_Station_Count",            # int
    "Nearest_Station_Type",            # str (e.g., "Rail", "Bus", "Underground")
    "Transport_Accessibility_Score",   # int (1–9)
]

# Also check these pipeline fields
PIPELINE_FIELDS = ["postcode", "outercode", "lat", "lng"]

def verify():
    resolver = UnitedResolver()
    test_cases = [
        {"name": "London (England)",     "pc": "SW1A 1AA"},
        {"name": "Manchester (England)", "pc": "M1 1AF"},
        {"name": "Cardiff (Wales)",      "pc": "CF10 1EP"},
        {"name": "Edinburgh (Scotland)", "pc": "EH1 1BB"},
    ]

    all_pass = True

    for case in test_cases:
        print(f"\n{'='*70}")
        print(f"  TESTING: {case['name']} ({case['pc']})")
        print(f"{'='*70}")
        
        feats = resolver.get_features(case['pc'])
        
        if not feats:
            print(f"  ❌ FAILED: No features returned!")
            all_pass = False
            continue

        # Check pipeline fields
        for key in PIPELINE_FIELDS:
            val = feats.get(key)
            status = "✅" if val is not None else "❌ MISSING"
            print(f"  {status} {key}: {val}")
            if val is None:
                all_pass = False

        # Check each V3 data feature
        print()
        for key in V3_EXPECTED_DATA_FEATURES:
            val = feats.get(key)
            
            if val is None:
                # avg_household_income is expected to be missing for offline mode
                if key == "avg_household_income":
                    print(f"  ⚠️  {key}: None (expected — will be imputed by V3 preprocessor)")
                else:
                    print(f"  ❌ {key}: MISSING!")
                    all_pass = False
                continue

            # Format validation
            if key in ("population", "households", "Nearby_Station_Count"):
                ok = isinstance(val, (int, float)) and val >= 0
                fmt = "int"
            elif key in ("Transport_Accessibility_Score",):
                ok = isinstance(val, int) and 1 <= val <= 9
                fmt = "int(1-9)"
            elif key in ("unemployment_rate", "working", "unemployed", "ab", "c1/c2", "de", "white", "non-white", "percent_muslim"):
                ok = isinstance(val, (int, float)) and 0.0 <= val <= 1.0
                fmt = "decimal(0-1)"
            elif key == "Distance_to_Nearest_Station":
                ok = isinstance(val, (int, float)) and val >= 0
                fmt = "float(miles)"
            elif key == "Nearest_Station_Type":
                ok = isinstance(val, str) and len(val) > 0
                fmt = "str"
            else:
                ok = True
                fmt = "any"

            status = "✅" if ok else "❌ BAD FORMAT"
            print(f"  {status} {key}: {val} [{fmt}]")
            if not ok:
                all_pass = False

        # Sanity checks
        print()
        w = feats.get("white", 0)
        nw = feats.get("non-white", 0)
        total_pct = round(w + nw, 2)
        print(f"  📊 white + non-white = {total_pct} (should be ~1.0)")
        
        ab = feats.get("ab", 0)
        c1c2 = feats.get("c1/c2", 0)
        de = feats.get("de", 0)
        total_soc = round(ab + c1c2 + de, 2)
        print(f"  📊 ab + c1/c2 + de = {total_soc} (should be ~1.0)")

    print(f"\n{'='*70}")
    if all_pass:
        print("  ✅ ALL FEATURES VERIFIED — V3 PARITY ACHIEVED")
    else:
        print("  ❌ SOME FEATURES FAILED — CHECK ABOVE")
    print(f"{'='*70}")

    resolver.close()

if __name__ == "__main__":
    verify()
