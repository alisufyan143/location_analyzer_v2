"""
Unit test for the production ScotlandResolver.
Verifies centralized config and feature resolution.
"""
import sys
import os
from datetime import date

# Add src to sys.path
sys.path.append(os.path.abspath("src"))

from location_analyzer.data.scotland_resolver import ScotlandResolver

def test_resolver():
    print("--- TESTING PRODUCTION SCOTLAND RESOLVER ---")
    resolver = ScotlandResolver()
    
    test_pc = "G1 1XW"
    print(f"[*] Testing Postcode: {test_pc}")
    
    # 1. Check Scottish Detection
    is_scot = resolver.is_scottish(test_pc)
    print(f"  - Is Scottish? {is_scot}")
    
    if is_scot:
        # 2. Resolve Features (with mock coords for G1 1XW)
        # G1 1XW coords approx: 55.861, -4.246
        features = resolver.get_features(test_pc, lat=55.861, lng=-4.246)
        
        print("\nResolved Features:")
        for k, v in features.items():
            print(f"  {k:30} | {v}")
            
        # 3. Unit Sanity Checks
        print("\nUnit Validation:")
        income = features.get("avg_household_income")
        dist = features.get("Distance_to_Nearest_Station")
        unemployment = features.get("unemployment_rate")
        
        print(f"  - Income exists and is float?   {isinstance(income, float)}")
        print(f"  - Distance < 1 mile?            {dist < 1.0 if dist != 'N/A' else 'N/A'}")
        print(f"  - Unemployment is decimal < 1?  {unemployment < 1.0 if unemployment != 'N/A' else 'N/A'}")
        
    print("\n--- TEST COMPLETE ---")

if __name__ == "__main__":
    test_resolver()
