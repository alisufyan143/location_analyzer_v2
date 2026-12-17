"""
Shadow Test: Verifies that the InferencePipeline correctly handles both
England and Scotland postcodes after the ScotlandResolver integration.
"""
import sys
import os
import json
import logging

# Ensure src is in path
sys.path.append(os.path.abspath("src"))

from location_analyzer.pipeline.inference_pipeline import InferencePipeline

# Setup basic logging to see the Phase transitions
logging.basicConfig(level=logging.INFO, format='%(message)s')

def shadow_test():
    print("=== PIPELINE SHADOW TEST START ===")
    pipeline = InferencePipeline()
    
    # 1. England Postcode (Should trigger scrapers/Nomis)
    england_pc = "B1 1BB"
    print(f"\n[TEST 1] ENGLAND: {england_pc}")
    england_features = pipeline.run(england_pc)
    print(f"  - Source: Scrapers (Nomis/Doogal/CrystalRoof)")
    print(f"  - Population: {england_features.get('population')}")
    print(f"  - Income: {england_features.get('avg_household_income')}")
    print(f"  - white: {england_features.get('white')}")

    # 2. Scotland Postcode (Should trigger Phase 0 Resolver)
    scotland_pc = "G1 1XW"
    print(f"\n[TEST 2] SCOTLAND: {scotland_pc}")
    scotland_features = pipeline.run(scotland_pc)
    print(f"  - Source: Local Resolver (SIMD/Census 2022)")
    print(f"  - Population: {scotland_features.get('population')}")
    print(f"  - Income: {scotland_features.get('avg_household_income')}")
    print(f"  - white: {scotland_features.get('white')}")

    # 3. SCHEMA INTEGRITY CHECK
    print("\n[TEST 3] SCHEMA INTEGRITY")
    keys_to_check = [
        "population", "avg_household_income", "unemployment_rate", 
        "ab", "c1/c2", "de", "white", "non-white",
        "Distance_to_Nearest_Station", "Nearby_Station_Count", "Nearest_Station_Type"
    ]
    
    print(f"{'Feature':<30} | {'England':<15} | {'Scotland':<15}")
    print("-" * 65)
    for k in keys_to_check:
        e_val = england_features.get(k, "MISSING")
        s_val = scotland_features.get(k, "MISSING")
        print(f"{k:<30} | {str(e_val):<15} | {str(s_val):<15}")

    print("\n=== SHADOW TEST COMPLETE ===")

if __name__ == "__main__":
    shadow_test()
