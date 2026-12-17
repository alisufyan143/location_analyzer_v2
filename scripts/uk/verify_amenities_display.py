import sys
import os
import json
from pathlib import Path

# Add src to path
root = Path(__file__).resolve().parents[2]
sys.path.append(str(root / "src"))

from location_analyzer.data.united_resolver import UnitedResolver

def test_amenities():
    resolver = UnitedResolver()
    
    test_cases = [
        {"name": "London (Westminster)", "pc": "SW1A 1AA"},
        {"name": "Cardiff (Center)", "pc": "CF10 1EP"},
        {"name": "Belfast (City Hall)", "pc": "BT1 1AA"},
        {"name": "Edinburgh (Old Town)", "pc": "EH1 1AA"},
        {"name": "Birmingham (Business District)", "pc": "B1 1BB"}
    ]

    print("--- OFFLINE AMENITIES VERIFICATION ---")
    
    for case in test_cases:
        print(f"\nProcessing: {case['name']} ({case['pc']})")
        display = resolver.get_display_data(case['pc'])
        
        if not display or "amenities" not in display:
            print(f"❌ Failed: No display data or amenities found for {case['pc']}")
            continue
            
        amenities = display["amenities"]
        restaurants = amenities.get("restaurants", [])
        pubs = amenities.get("pubs", [])
        
        print(f"✅ Success. Found {len(restaurants)} restaurants and {len(pubs)} pubs.")
        
        # Show top 3 of each
        if restaurants:
            print(" - Sample Restaurants:")
            for r in restaurants[:3]:
                print(f"   * {r['name']} ({r['distance']} miles)")
        if pubs:
            print(" - Sample Pubs:")
            for p in pubs[:3]:
                print(f"   * {p['name']} ({p['distance']} miles)")

if __name__ == "__main__":
    test_amenities()
