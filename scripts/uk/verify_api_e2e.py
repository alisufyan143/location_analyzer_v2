import requests
import json

def test_api():
    url = "http://127.0.0.1:8000/predict"
    postcodes = ["SW1A 1AA", "EH1 1AA", "BT1 1AA"]
    
    for pc in postcodes:
        print(f"\nTesting {pc} via API...")
        try:
            response = requests.post(url, json={"postcode": pc}, timeout=60)
            if response.status_code == 200:
                data = response.json()
                print(f"  ✅ SUCCESS: HTTP 200")
                # print(json.dumps(data, indent=2)[:500] + "...")
                
                # Check for critical fields
                features = data.get("features", {})
                display = data.get("display_data", {})
                
                if features.get("population") and features.get("population") > 0:
                    print(f"    - Population: {features['population']}")
                else:
                    print(f"    - ❌ Population missing or zero")
                    
                if display.get("ethnicity"):
                    print(f"    - Display Data (Ethnicity): ✅")
                else:
                    print(f"    - ❌ Display Data missing")
            else:
                print(f"  ❌ FAILED: HTTP {response.status_code}")
                print(response.text)
        except Exception as e:
            print(f"  ❌ ERROR: {e}")

if __name__ == "__main__":
    test_api()
