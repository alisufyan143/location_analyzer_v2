"""
Verification: Rich Dashboard Support for Scotland.
Checks that _display data contains the full hierarchy required for the UI.
"""
import sys
import os
import json
import logging

# Ensure src is in path and takes precedence
sys.path.insert(0, os.path.abspath("src"))

from location_analyzer.pipeline.inference_pipeline import InferencePipeline

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(message)s')
logging.getLogger("location_analyzer").setLevel(logging.INFO)

def test_rich_dashboard():
    print("=== RICH DASHBOARD VERIFICATION START ===")
    pipeline = InferencePipeline()
    
    # Scotland Postcode (G1 1XW - Glasgow City Center)
    postcode = "G1 1XW"
    print(f"\n[TEST] Testing Scotland Postcode: {postcode}")
    
    result = pipeline.run(postcode)
    display = result.get("_display", {})
    
    # 1. Check Ethnicity Section
    print("\n1. ETHNICITY SECTIONS:")
    sections = display.get("ethnicity", {}).get("sections", {})
    for section_name, items in sections.items():
        print(f"   - {section_name}: {len(items)} items")
        if items:
            print(f"     Example: {items[0]['name']} = {items[0]['pct']}%")

    # 2. Check Occupation
    print("\n2. OCCUPATION BREAKDOWN:")
    occ = display.get("occupation", {})
    for k, v in occ.items():
        print(f"   - {k}: {v}%")

    # 3. Check Transport (Stations)
    print("\n3. TRANSPORT:")
    stations = display.get("transport", {}).get("stations", [])
    print(f"   - Stations found: {len(stations)}")
    for s in stations[:3]:
        print(f"     * {s['name']} ({s['distance']} mi)")

    # 4. Check Amenities (Hybrid Scraper)
    print("\n4. HYBRID AMENITIES (Scraped from CrystalRoof):")
    amenities = display.get("amenities", {})
    rests = amenities.get("restaurants", [])
    pubs = amenities.get("pubs", [])
    print(f"   - Restaurants items: {len(rests)}")
    print(f"   - Pubs items: {len(pubs)}")
    
    # Validation
    assert len(sections.get("Age", [])) > 0, "Age section missing!"
    assert len(sections.get("Ethnicity", [])) > 0, "Ethnicity section missing!"
    assert len(sections.get("Education (Highest Qualification)", [])) > 0, "Education section missing!"
    assert occ.get("managerial and professional") is not None, "Occupation missing!"
    assert len(stations) > 0, "Stations missing!"
    assert len(rests) > 0 or len(pubs) > 0, "Amenities missing! (Hybrid scrape might have failed or POIs are zero)"

    print("\n=== VERIFICATION SUCCESSFUL ===")

if __name__ == "__main__":
    test_rich_dashboard()
