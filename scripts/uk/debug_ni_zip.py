import zipfile
import os
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s | %(levelname)-8s | %(message)s')
logger = logging.getLogger(__name__)

NI_RAW_DIR = r"d:\Location-Analyzer-Prediction-\data\uk_data\ni_raw"

def list_all_zip_contents():
    zips = ["phase1.zip", "phase3.zip"]
    
    for zname in zips:
        path = os.path.join(NI_RAW_DIR, zname)
        if not os.path.exists(path):
            continue
            
        logger.info(f"\n--- Full list for {zname} ---")
        try:
            with zipfile.ZipFile(path, 'r') as zip_ref:
                files = zip_ref.namelist()
                for f in files[:20]: # Print first 20 entries
                    logger.info(f"Entry: {f}")
                if len(files) > 20:
                    logger.info(f"... and {len(files)-20} more.")
        except Exception as e:
            logger.error(f"Failed: {e}")

if __name__ == "__main__":
    list_all_zip_contents()
