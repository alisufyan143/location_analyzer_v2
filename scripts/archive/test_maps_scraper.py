from playwright.sync_api import sync_playwright
import time
import re

def parse_distance_miles(page_text):
    mi_matches = re.findall(r'(\d+\.?\d*)\s*mi\b', page_text)
    if mi_matches:
        try: return float(mi_matches[0])
        except ValueError: pass
    
    km_matches = re.findall(r'(\d+\.?\d*)\s*km\b', page_text)
    if km_matches:
        try: return float(km_matches[0]) * 0.621371
        except ValueError: pass
    return None

with sync_playwright() as p:
    browser = p.chromium.launch(headless=False)
    page = browser.new_page()
    page.goto('https://www.google.com/maps', timeout=15000)
    
    try:
        page.locator('button:has-text("Accept all")').click(timeout=3000)
    except:
        pass

    # 1. Search Destination
    query = "McDonald's near AB24 4RZ"
    page.locator('input#searchboxinput').fill(query)
    page.locator('input#searchboxinput').press('Enter')
    page.wait_for_timeout(4000)

    # 2. Click first result if list
    is_list = page.locator('div[role="feed"]').is_visible(timeout=3000)
    if is_list:
        page.locator('div[role="feed"] a').first.click()
        page.wait_for_timeout(3000)

    # 3. Click Directions
    dir_btn = page.locator('button[data-value="Directions"]')
    if dir_btn.is_visible(timeout=5000):
        dir_btn.click()
        page.wait_for_timeout(3000)

        # 4. Fill Starting Point
        # In directions view, the inputs are usually two accessible inputs.
        # The empty one or the first one is the starting point.
        inputs = page.locator('input.tactile-searchbox-input').all()
        if len(inputs) > 0:
            inputs[0].fill('AB24 4RZ')
            inputs[0].press('Enter')
            page.wait_for_timeout(4000)

            # 5. Select Walking
            walk_btn = page.locator('button[data-travel_mode="3"]') 
            if not walk_btn.is_visible():
                walk_btn = page.locator('button[aria-label*="walking"]')
            if walk_btn.is_visible():
                walk_btn.click()
                page.wait_for_timeout(4000)
            
            # Extract distance
            body_text = page.evaluate('() => document.body.innerText')
            dist = parse_distance_miles(body_text)
            print(f"Extracted Distance: {dist} mi")
            
            # Also print the specific route text block for debugging
            try:
                # The route list usually has a role="listbox" or similar, 
                # or specifically class names like section-directions-trip-distance
                route_texts = page.locator('div[data-trip-index]').all_inner_texts()
                print("Routes found:")
                for i, r in enumerate(route_texts):
                    print(f"Route {i+1}: {r.split(chr(10))[0:3]}") # Print first 3 lines of each route
            except Exception as e:
                print("Failed to get route detailed texts")
        else:
            print("Could not find input boxes for directions")
    else:
        print("Directions button not found")

    browser.close()
