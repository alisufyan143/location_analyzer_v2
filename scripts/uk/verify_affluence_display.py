import sys
import os
from pathlib import Path

# Add src to path
root = Path(__file__).resolve().parents[2]
sys.path.append(str(root / "src"))

from location_analyzer.data.united_resolver import UnitedResolver

def test_affluence():
    resolver = UnitedResolver()
    
    test_cases = [
        {"name": "London (Rich)", "pc": "SW1A 1AA"}, # Westminster
        {"name": "London (Middle)", "pc": "CR0 1AA"}, # Croydon
        {"name": "Cardiff (Center)", "pc": "CF10 1EP"},
        {"name": "Belfast (Center)", "pc": "BT1 1AA"},
        {"name": "Edinburgh (Old Town)", "pc": "EH1 1AA"},
        {"name": "Birmingham (Business District)", "pc": "B1 1BB"}
    ]

    print("--- OFFLINE AFFLUENCE VERIFICATION (1-10 RATINGS) ---")
    
    for case in test_cases:
        print(f"\nProcessing: {case['name']} ({case['pc']})")
        display = resolver.get_display_data(case['pc'])
        
        if not display or "affluence" not in display:
            print(f"❌ Failed: No display data found for {case['pc']}")
            continue
            
        aff = display["affluence"]
        print(f"✅ Success.")
        print(f"   * Income P/A: £{aff['income_pa']:,}")
        print(f"   * Affluence Rating: {aff['rating']} / 10")

if __name__ == "__main__":
    test_affluence()
