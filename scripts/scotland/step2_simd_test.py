import requests
import json
import time
import random
from location_analyzer.config import settings
from playwright.sync_api import sync_playwright

def _proxy_for_playwright(proxy_url: str) -> dict[str, str]:
    proxy_url = proxy_url.strip()
    if proxy_url.count(":") == 3 and not proxy_url.startswith("http"):
        parts = proxy_url.split(":", 3)
        host, port, username, password = parts
        server = f"http://{host}:{port}"
        return {"server": server, "username": username, "password": password}
    if "@" in proxy_url:
        auth_part, server_part = proxy_url.rsplit("@", 1)
        server = "http://" + server_part if not server_part.startswith("http") else server_part
        if "://" in auth_part:
            auth_part = auth_part.split("://", 1)[1]
        if ":" in auth_part:
            username, password = auth_part.split(":", 1)
            return {"server": server, "username": username, "password": password}
        return {"server": server}
    server = proxy_url if proxy_url.startswith("http") else "http://" + proxy_url
    return {"server": server}

def get_simd_data(data_zone):
    """
    Fetch SIMD 2020v2 data using Playwright + Rotating Proxy.
    """
    url = "https://statistics.gov.scot/sparql"
    
    query = f"""
    PREFIX qb: <http://purl.org/linked-data/cube#>
    PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>

    SELECT ?domain ?rank ?decile WHERE {{
      ?s qb:dataSet <http://statistics.gov.scot/data/scottish-index-of-multiple-deprivation> ;
         <http://statistics.gov.scot/def/dimension/relative-area> <http://statistics.gov.scot/id/statistical-geography/{data_zone}> ;
         <http://statistics.gov.scot/def/dimension/simd-domain> ?domain_uri ;
         <http://statistics.gov.scot/def/measure-properties/rank> ?rank ;
         <http://statistics.gov.scot/def/measure-properties/decile> ?decile .
      
      ?domain_uri rdfs:label ?domain .
      ?s <http://purl.org/dc/terms/date> "2020"^^<http://www.w3.org/2001/XMLSchema#gYear> .
    }}
    """
    
    full_url = f"{url}?query={requests.utils.quote(query)}&format=json"
    
    proxy_raw = random.choice(settings.scraper.doogal_proxies) if settings.scraper.doogal_proxies else None
    proxy = _proxy_for_playwright(proxy_raw) if proxy_raw else None
    
    start_time = time.time()
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(
                proxy=proxy,
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
            )
            page = context.new_page()
            
            # Navigate to the JSON-returning URL
            page.goto(full_url, timeout=60000)
            
            # Wait for content or error
            content = page.locator("pre").text_content() if page.locator("pre").is_visible() else page.content()
            
            # Clean up browser
            browser.close()
            
            # Parse results
            elapsed = time.time() - start_time
            
            # If it's wrapped in <pre> or just raw JSON text in the body
            try:
                # Try to extract JSON from the body text
                json_text = content
                if "<pre" in content:
                    soup_text = content.split(">", 1)[1].split("</pre")[0]
                    json_text = soup_text

                data = json.loads(json_text)
                bindings = data.get("results", {}).get("bindings", [])
                
                results = {}
                for b in bindings:
                    label = b.get("domain", {}).get("value")
                    rank = b.get("rank", {}).get("value")
                    decile = b.get("decile", {}).get("value")
                    if label:
                        results[label] = {
                            "rank": int(rank) if rank else None,
                            "decile": int(decile) if decile else None
                        }
                return results, elapsed
            except json.JSONDecodeError:
                if "Access Denied" in content or "403" in content:
                    return None, "Access Denied (403)"
                return None, f"Failed to parse JSON content: {content[:200]}"
                
    except Exception as e:
        return None, str(e)

def test_simd_collection():
    test_zones = {
        "G1 1XW (Glasgow)": "S01017410",
        "EH1 1RE (Edinburgh)": "S01014714"
    }
    
    print("="*60)
    print("SCOTLAND STEP 2: SIMD DATA COLLECTION (PLAYWRIGHT + PROXY)")
    print("="*60)
    
    for label, zone in test_zones.items():
        print(f"\n[Fetching SIMD for {label} - Zone: {zone}]")
        data, info = get_simd_data(zone)
        
        if data:
            print(f"  - Request Time: {info:.2f}s")
            for domain, vals in data.items():
                print(f"  - {domain}: Rank {vals['rank']}, Decile {vals['decile']}")
            
            if "Income" in data and "Employment" in data:
                print("  [SUCCESS] Necessary features captured.")
        else:
            print(f"  [ERROR] {info}")

    print("\n" + "="*60)
    print("STEP 2 CONCLUSION")
    print("="*60)

if __name__ == "__main__":
    test_simd_collection()

