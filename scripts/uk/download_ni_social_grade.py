import requests
import os
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s | %(levelname)-8s | %(message)s')
logger = logging.getLogger(__name__)

NI_RAW_DIR = r"d:\Location-Analyzer-Prediction-\data\uk_data\ni_raw"
URL = "https://build.nisra.gov.uk/en/custom/table.csv?d=PEOPLE&v=DZ21&v=SOCIAL_GRADE"
FILENAME = "social_grade_dz.csv"

def download_social_grade():
    os.makedirs(NI_RAW_DIR, exist_ok=True)
    dest = os.path.join(NI_RAW_DIR, FILENAME)
    logger.info(f"Downloading Social Grade data from {URL}...")
    
    try:
        r = requests.get(URL, stream=True, timeout=60)
        r.raise_for_status()
        
        with open(dest, 'wb') as f:
            for chunk in r.iter_content(chunk_size=65536):
                f.write(chunk)
        
        logger.info(f"Successfully downloaded {FILENAME} ({os.path.getsize(dest)} bytes)")
            
    except Exception as e:
        logger.error(f"Failed to download {FILENAME}: {e}")

if __name__ == "__main__":
    download_social_grade()
