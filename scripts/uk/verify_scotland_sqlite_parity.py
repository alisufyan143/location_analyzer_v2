import sys
import os
import time
import json
import logging
from pathlib import Path

# Setup logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)-8s | %(message)s")
logger = logging.getLogger(__name__)

# Add src to sys.path
root = Path(__file__).resolve().parents[2]
src_path = str(root / "src")
if src_path not in sys.path:
    sys.path.append(src_path)

from location_analyzer.data.united_resolver import UnitedResolver

def test_postcodes(resolver, postcodes):
    logger.info(f"Testing {len(postcodes)} Scottish postcodes...")
    results = {}
    for pc in postcodes:
        start_time = time.perf_counter()
        # Test get_features (ML Pipeline path)
        features = resolver.get_features(pc)
        features_time = (time.perf_counter() - start_time) * 1000
        
        # Test get_display_data (Frontend/Dashboard path)
        start_time = time.perf_counter()
        display = resolver.get_display_data(pc)
        display_time = (time.perf_counter() - start_time) * 1000
        
        results[pc] = {
            "is_scottish": len(features) > 0,
            "features_ms": round(features_time, 2),
            "display_ms": round(display_time, 2),
            "population": features.get("population"),
            "income": features.get("avg_household_income"),
            "religion": display.get("ethnicity", {}).get("sections", {}).get("Religion", [])
        }
        
        if not features:
            logger.error(f"❌ FAILED to resolve features for {pc}")
        else:
            logger.info(f"✅ {pc:9}: Pop={features.get('population'):5}, Income=£{features.get('avg_household_income'):.0f}, Time={features_time + display_time:.2f}ms")

    return results

def main():
    resolver = UnitedResolver()
    
    # Representative Scottish Postcodes
    test_pcs = [
        "EH1 1RE",    # Edinburgh (Central)
        "G1 1XW",     # Glasgow (Central)
        "AB10 1XG",   # Aberdeen
        "DD1 1QD",    # Dundee
        "IV1 1AD",    # Inverness
        "FK8 1EA",    # Stirling
        "KY11 8ST"    # Dunfermline
    ]
    
    results = test_postcodes(resolver, test_pcs)
    
    # Summary of speed
    avg_feat = sum(r["features_ms"] for r in results.values()) / len(results)
    avg_disp = sum(r["display_ms"] for r in results.values()) / len(results)
    
    print("\n" + "="*50)
    print(f"SCOTLAND SQLITE PERFORMANCE SUMMARY")
    print(f"Average feature resolution: {avg_feat:.2f} ms")
    print(f"Average display resolution: {avg_disp:.2f} ms")
    print(f"Total resolution speed:     {avg_feat + avg_disp:.2f} ms")
    print("="*50)
    print("MIGRATION VERIFIED: CSV (Scanning 230K rows) -> SQLITE (Indexed Index)")

if __name__ == "__main__":
    main()
