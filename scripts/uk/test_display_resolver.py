"""
Verification script for UnitedResolver.get_display_data()
Checks all 4 nations (England, Wales, Scotland, NI).
"""
import sys
import os
import json
from pathlib import Path

# Add src to path
root = Path(__file__).resolve().parents[2]
sys.path.append(str(root / "src"))

from location_analyzer.data.united_resolver import UnitedResolver

def test():
    resolver = UnitedResolver()
    
    test_postcodes = {
        "England": "SW1A 1AA",
        "Wales": "CF10 1AA",
        "Scotland": "EH1 1AA",
        "NI": "BT1 1AA"
    }

    print("Testing UnitedResolver.get_display_data()...")
    
    for nation, pc in test_postcodes.items():
        print(f"\nNation: {nation} ({pc})")
        display = resolver.get_display_data(pc)
        
        if not display:
            print(f"  ❌ FAILED: No data returned")
            continue
            
        print(f"  ✅ SUCCESS: Data returned")
        
        # Check critical keys
        required_keys = ["ethnicity", "affluence", "transport", "occupation", "amenities"]
        for key in required_keys:
            status = "✅" if key in display else "❌"
            print(f"    - {key}: {status}")
            
        # Specific check for ethnicity sections
        if "ethnicity" in display and "sections" in display["ethnicity"]:
            print(f"    - ethnicity.sections: ✅ ({list(display['ethnicity']['sections'].keys())})")
        else:
            print(f"    - ethnicity.sections: ❌")
            
        # Income check
        income = display.get("affluence", {}).get("income_pa", 0)
        print(f"    - income_pa: {income}")
        
    resolver.close()

if __name__ == "__main__":
    test()
