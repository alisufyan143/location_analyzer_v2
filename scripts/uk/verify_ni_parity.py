import sys
import os
import json

# Add src to path
sys.path.append(os.path.join(os.getcwd(), 'src'))

from location_analyzer.data.united_resolver import UnitedResolver

def verify_ni_parity():
    resolver = UnitedResolver()
    # Test Postcodes across different NI regions
    test_pcs = ["BT1 1AA", "BT48 6AA", "BT34 1AA", "BT23 4AA", "BT71 6AA"]
    print(f"Testing Northern Ireland Feature Parity for: {test_pcs}")
    
    overall_success = True
    for test_pc in test_pcs:
        print(f"\n{'='*20} Testing {test_pc} {'='*20}")
        features = resolver.get_features(test_pc)
        
        if not features:
            print(f"FAILED: No features returned for {test_pc}.")
            overall_success = False
            continue

        print(json.dumps(features, indent=2))

        # Required V3 Features List
        required = [
            "population", "households", "avg_household_income",
            "white", "non-white", "percent_muslim",
            "working", "unemployed", "unemployment_rate",
            "ab", "c1/c2", "de",
            "Distance_to_Nearest_Station", "Nearby_Station_Count", 
            "Nearest_Station_Type", "Transport_Accessibility_Score"
        ]
        
        missing = [f for f in required if f not in features]
        if missing:
            print(f"❌ FAILED: Missing features for {test_pc}: {missing}")
            overall_success = False
        else:
            print(f"✅ SUCCESS: 100% Feature Parity for {test_pc}")
            # Show snippet
            print(f"  Income: £{features['avg_household_income']:,.0f}")
            print(f"  Pop/HH: {features['population']}/{features['households']}")
            print(f"  Social Grade: AB:{features['ab']:.2f}, C1C2:{features['c1/c2']:.2f}, DE:{features['de']:.2f}")

    if overall_success:
        print("\n🎉 GLOBAL SUCCESS: All 5 Northern Ireland postcodes passed 100% parity checks.")
    else:
        print("\n❌ GLOBAL FAILURE: Some postcodes failed parity checks.")

if __name__ == "__main__":
    verify_ni_parity()
