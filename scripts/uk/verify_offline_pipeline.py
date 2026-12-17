"""
Verification script for the new InferencePipeline with UnitedResolver.
Checks all 4 nations (England, Wales, Scotland, NI).
"""
import sys
import os
import logging
from pathlib import Path

# Setup logging to see the [PHASE 0] logs
logging.basicConfig(level=logging.INFO, format='%(message)s')
logger = logging.getLogger()

# Add src to path
root = Path(__file__).resolve().parents[2]
sys.path.append(str(root / "src"))

from location_analyzer.pipeline.inference_pipeline import InferencePipeline

def test():
    pipeline = InferencePipeline()
    
    test_postcodes = {
        "England": "SW1A 1AA",
        "Wales": "CF10 1AA",
        "Scotland": "EH1 1AA",
        "NI": "BT1 1AA"
    }

    print("Testing InferencePipeline with UnitedResolver (Offline-First)...")
    
    for nation, pc in test_postcodes.items():
        print(f"\n{'='*60}")
        print(f"Testing {nation}: {pc}")
        print(f"{'='*60}")
        
        features = pipeline.run(pc)
        
        if not features:
            print(f"  ❌ FAILED: No features returned for {pc}")
            continue
            
        if "population" in features and features["population"] > 0:
            print(f"  ✅ SUCCESS: Features resolved for {pc}")
            print(f"    - Population: {features.get('population')}")
            print(f"    - Income: £{features.get('avg_household_income'):,.2f}")
            print(f"    - White %: {features.get('white')}")
            print(f"    - Lat/Lng: {features.get('lat')}, {features.get('lng')}")
            
            # Check for _display enrichment
            display = features.get("_display", {})
            if display:
                print(f"    - _display: ✅ (Sections: {list(display.get('ethnicity', {}).get('sections', {}).keys())})")
                if "amenities" in display and display["amenities"]:
                    print(f"    - Hybrid Enrichment (Amenities): ✅ ({len(display['amenities'].get('restaurants', []))} restaurants)")
                else:
                    print(f"    - Hybrid Enrichment (Amenities): ⚠ (No data or scraper failed)")
            else:
                print(f"    - _display: ❌ Missing")
        else:
            print(f"  ❌ FAILED: Invalid features for {pc}")

if __name__ == "__main__":
    test()
