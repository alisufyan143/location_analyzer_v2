import logging
import json
from location_analyzer.data.united_resolver import UnitedResolver

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def test_occupation_resolution():
    resolver = UnitedResolver()
    
    test_cases = [
        {"name": "London (E)", "pc": "SW1A 1AA"},
        {"name": "Cardiff (W)", "pc": "CF10 1EP"},
        {"name": "Belfast (N)", "pc": "BT1 1AA"}
    ]
    
    print("\n--- OCCUPATION RESOLUTION TEST ---")
    for case in test_cases:
        print(f"\nProcessing: {case['name']} ({case['pc']})")
        display = resolver.get_display_data(case['pc'])
        occ = display.get("occupation", {})
        
        if occ and "sections" in occ:
            print(f"✅ Success. Found {len(occ['sections'])} sections.")
            print(json.dumps(occ, indent=2))
        else:
            print(f"❌ Failed. No occupation data found.")

if __name__ == "__main__":
    test_occupation_resolution()
