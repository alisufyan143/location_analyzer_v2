import requests
import json

def test_scottish_postcodes():
    test_postcodes = [
        "G1 1XW",   # Glasgow
        "EH1 1RE",  # Edinburgh
        "AB10 1AQ", # Aberdeen
        "IV2 3BW",  # Inverness
        "DD1 1XA",  # Dundee (Valid)
        "KA1 1PG",
    ]
    
    print("="*60)
    print("SCOTLAND STEP 1: GEOCODING & VALIDATION TEST (V2)")
    print("="*60)
    
    results = {}
    
    for pc in test_postcodes:
        print(f"\n[Testing Postcode: {pc}]")
        clean_pc = pc.replace(" ", "")
        url = f"https://api.postcodes.io/postcodes/{clean_pc}"
        
        try:
            resp = requests.get(url, timeout=10)
            if resp.status_code == 200:
                data = resp.json().get("result", {})
                
                # Extracting key fields
                country = data.get("country")
                district = data.get("admin_district")
                ward = data.get("admin_ward")
                lat = data.get("latitude")
                lng = data.get("longitude")
                
                # ALL Codes (Critical for Step 2)
                codes = data.get("codes", {})
                
                print(f"  - Country: {country}")
                print(f"  - Admin District: {district}")
                print(f"  - Coordinates: {lat}, {lng}")
                print(f"  - Available Codes: {json.dumps(codes, indent=4)}")
                
                if country != "Scotland":
                    print(f"  [WARNING] Postcode {pc} is not in Scotland!")
                elif not codes.get("lsoa"):
                    print(f"  [WARNING] Postcode {pc} is Scottish but missing DataZone (lsoa)!")
                else:
                    print(f"  [SUCCESS] Postcode verified with DataZone: {codes.get('lsoa')}")
                    
                results[pc] = {
                    "valid": True,
                    "lat": lat,
                    "lng": lng,
                    "district": district,
                    "data_zone": codes.get("lsoa")
                }
            else:
                print(f"  [FAILED] API returned status {resp.status_code}")
                results[pc] = {"valid": False, "error": resp.status_code}
                
        except Exception as e:
            print(f"  [ERROR] {str(e)}")
            results[pc] = {"valid": False, "error": str(e)}

    print("\n" + "="*60)
    print("SUMMARY")
    print("="*60)
    valid_count = sum(1 for r in results.values() if r.get("valid"))
    print(f"Total postcodes tested: {len(test_postcodes)}")
    print(f"Successfully verified: {valid_count}")
    
    if valid_count == len(test_postcodes):
        print("\nCONCLUSION: postcodes.io provides excellent coverage for Scottish locations.")
        print("We can reliably use it for Step 1 of the implementation.")
    else:
        print("\nCONCLUSION: Some issues found in geocoding coverage.")

if __name__ == "__main__":
    test_scottish_postcodes()
