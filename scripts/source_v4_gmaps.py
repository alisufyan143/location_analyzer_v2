"""
source_v4_gmaps.py
==================
Standalone script to execute Phase 4: Google Maps Scraping for V4 features.
"""

import pandas as pd
import json
import time
import re
import logging
from pathlib import Path

# ============================================================
# CONFIGURATION
# ============================================================
PROJECT_ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = Path(__file__).resolve().parents[1]
TEMPLATE_PATH = PROJECT_ROOT / 'data' / 'processed' / 'PHASE 3' / 'v4_features_template.csv'
PROGRESS_PATH = PROJECT_ROOT / 'data' / 'processed' / 'PHASE 3' / 'gmaps_progress.json'
QSR_CAP_MI = 3.1  # ~5km cap for McDonald's/KFC

# Setup Logging
log_dir = PROJECT_ROOT / 'logs'
log_dir.mkdir(exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler(log_dir / 'gmaps_scraper.log')
    ]
)

def _load_progress():
    """Load scraping progress to resume if interrupted."""
    if PROGRESS_PATH.exists():
        with open(PROGRESS_PATH, 'r') as f:
            return json.load(f)
    return {}

def _save_progress(progress):
    """Save scraping progress."""
    with open(PROGRESS_PATH, 'w') as f:
        json.dump(progress, f, indent=2)

def _parse_distance_miles(page_text):
    """Extract the first distance in miles from page text."""
    # Pattern 1: "X.X mi", "X.X mile", "X.X miles"
    mi_matches = re.findall(r'(\d+\.?\d*)\s*(?:mi|mile|miles)\b', page_text, re.IGNORECASE)
    if mi_matches:
        try:
            return float(mi_matches[0])
        except ValueError:
            pass

    # Pattern 2: "X.X km", "X.X kilometer" -> convert to miles
    km_matches = re.findall(r'(\d+\.?\d*)\s*(?:km|kilometer|kilometers)\b', page_text, re.IGNORECASE)
    if km_matches:
        try:
            return float(km_matches[0]) * 0.621371
        except ValueError:
            pass

    return None

def phase4_google_maps(geo_df):
    """Scrape Google Maps for McDonald's/KFC, mosque, university distances."""
    logging.info("=" * 60)
    logging.info("PHASE 4: Google Maps Scraping (Playwright) - STANDALONE")
    logging.info("=" * 60)

    from playwright.sync_api import sync_playwright

    searches = {
        'distance_to_mcdonalds_kfc_mi': ["McDonald's", "KFC"],
        'distance_to_mosque_mi': ["mosque"],
        'distance_to_university_mi': ["university"],
    }

    # Initialize columns if they don't exist
    for col in searches:
        if col not in geo_df.columns:
            geo_df[col] = None

    progress = _load_progress()

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        context = browser.new_context(locale='en-GB', viewport={'width': 1280, 'height': 800})
        page = context.new_page()

        # Accept Google consent
        try:
            page.goto('https://www.google.com/maps', timeout=15000)
            page.wait_for_timeout(2000)
            consent = page.locator('button:has-text("Accept all")')
            if consent.is_visible(timeout=3000):
                consent.click()
                page.wait_for_timeout(1000)
        except Exception as e:
            logging.error(f"Consent handling: {e}")

        total = len(geo_df)
        for idx, row in geo_df.iterrows():
            postcode = row['postcode']
            pc_key = postcode.replace(" ", "")

            # Skip if already fully scraped for this postcode
            if pc_key in progress and all(k in progress[pc_key] for k in searches):
                logging.info(f"[{idx + 1}/{total}] {postcode} - CACHED")
                for col, val in progress[pc_key].items():
                    geo_df.at[idx, col] = val
                continue

            # Skip if phase 1 never resolved coordinates for this PC
            # Note: We still scrape strictly on postcode, but checking lat just to ensure it's valid
            if hasattr(row, 'lat') and pd.isna(row['lat']):
                logging.warning(f"[{idx + 1}/{total}] {postcode} - SKIP (not geocoded)")
                continue

            logging.info(f"[{idx + 1}/{total}] Scraping {postcode}...")
            pc_progress = progress.get(pc_key, {})

            for col_name, terms in searches.items():
                if col_name in pc_progress:
                    geo_df.at[idx, col_name] = pc_progress[col_name]
                    continue

                best_distance = None
                for term in terms:
                    try:
                        # 1. Start at maps home
                        page.goto('https://www.google.com/maps', timeout=15000, wait_until='domcontentloaded')
                        page.wait_for_timeout(2000)

                        # 2. Enter Search exactly as requested: "Term Near [Postcode]"
                        # Robust fallback locating
                        search_box = page.locator('input#searchboxinput')
                        if not search_box.is_visible(timeout=5000):
                            search_box = page.get_by_label("Search Google Maps")
                        if not search_box.is_visible(timeout=3000):
                            search_box = page.locator('input[name="q"]')
                        
                        query = f"{term} Near {postcode}"
                        search_box.fill(query)
                        page.wait_for_timeout(500)
                        
                        # Trigger search explicitly
                        page.keyboard.press('Enter')
                        page.wait_for_timeout(500)
                        
                        search_trigger = page.locator('button#searchbox-searchbutton')
                        if search_trigger.is_visible():
                            search_trigger.click()
                        
                        # Wait for results to load
                        page.wait_for_timeout(4000)
                        
                        # Check if it's a list or direct hit
                        is_list = page.locator('div[role="feed"]').is_visible(timeout=3000)
                        
                        if is_list:
                            # 3. Click the FIRST result from the list
                            logging.info(f"  {term}: Clicking first result from list...")
                            # Using the specific class 'hfpxzc' identified by the subagent for the clickable link overlay
                            first_result = page.locator('div[role="feed"] a.hfpxzc').first
                            if first_result.is_visible():
                                first_result.click(timeout=5000)
                            else:
                                page.locator('div[role="feed"] a').first.click(timeout=5000)
                            page.wait_for_timeout(3000)
                        else:
                            logging.info(f"  {term}: Direct hit (no list)")

                        # 4. Click Directions
                        dir_btn = page.locator('button[data-value="Directions"]').first
                        if dir_btn.is_visible(timeout=5000):
                            logging.info(f"  {term}: Clicking Directions...")
                            dir_btn.click()
                            page.wait_for_timeout(3000)

                            # 5. Put Starting Location as Postcode
                            logging.info(f"  {term}: Entering starting location...")
                            # Using placeholder or aria-label as identified by subagent
                            start_input = page.locator('input[aria-label^="Choose starting point"]').first
                            if not start_input.is_visible():
                                start_input = page.get_by_placeholder("Choose starting point").first
                            if not start_input.is_visible():
                                start_input = page.locator('input.tactile-searchbox-input').first

                            start_input.fill(postcode)
                            page.wait_for_timeout(500)
                            page.keyboard.press('Enter')
                            page.wait_for_timeout(1500)
                            
                            # The subagent noted sometimes Enter isn't enough, so we also click the search icon next to it
                            search_start_btn = page.locator('button[aria-label="Search"]').nth(0) # Usually the top search button
                            if search_start_btn.is_visible():
                                search_start_btn.click()
                                
                            page.wait_for_timeout(4000)

                            # 6. Select "Walking"
                            # 3 is walking in GMaps DOM travel_mode
                            walk_btn = page.locator('button[data-travel_mode="3"]') 
                            if not walk_btn.is_visible():
                                walk_btn = page.locator('button[aria-label*="walking"]')
                            
                            if walk_btn.is_visible(timeout=3000):
                                logging.info(f"  {term}: Selecting walking mode...")
                                walk_btn.click()
                                
                            # Wait for route cards to appear (class ivS36e identified by subagent)
                            try:
                                page.wait_for_selector('div.ivS36e', timeout=10000)
                            except:
                                pass # Fallback to time wait
                            page.wait_for_timeout(2000)

                            # 7. Extract text and parse distance
                            body_text = page.evaluate('() => document.body.innerText')
                            dist = _parse_distance_miles(body_text)

                            if dist is not None:
                                if best_distance is None or dist < best_distance:
                                    best_distance = dist
                                logging.info(f"  {term}: Found distance {dist:.2f} mi")
                            else:
                                logging.warning(f"  {term}: No walking distance found on page")
                        else:
                            logging.warning(f"  {term}: Directions button not found")

                    except Exception as e:
                        logging.error(f"  {term}: SCRAPE ERROR - {e}")

                    time.sleep(1.5)  # Rate limiting

                # Apply QSR cap
                if 'mcdonalds_kfc' in col_name and best_distance is None:
                    best_distance = QSR_CAP_MI

                geo_df.at[idx, col_name] = round(best_distance, 3) if best_distance else None
                pc_progress[col_name] = round(best_distance, 3) if best_distance else None

            progress[pc_key] = pc_progress
            _save_progress(progress)

        browser.close()

    filled = {col: geo_df[col].notna().sum() for col in searches}
    for col, count in filled.items():
        logging.info(f"{col}: {count}/{total} filled")

    return geo_df

def main():
    logging.info("=" * 60)
    logging.info("  STANDALONE GMAPS SCRAPER")
    logging.info("=" * 60)

    # Load template
    template = pd.read_csv(str(TEMPLATE_PATH))
    logging.info(f"Loaded {len(template)} postcodes from template.")

    # Phase 4: Google Maps scraping
    template = phase4_google_maps(template)

    # Save
    template.to_csv(str(TEMPLATE_PATH), index=False)
    logging.info("=" * 60)
    logging.info("  TEMPLATE SAVED")
    logging.info("=" * 60)
    logging.info(f"Path: {TEMPLATE_PATH}")

if __name__ == "__main__":
    main()
