import requests
import os
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s | %(levelname)-8s | %(message)s')
logger = logging.getLogger(__name__)

DATA_DIR = r"d:\Location-Analyzer-Prediction-\data\uk_data"
NI_RAW_DIR = os.path.join(DATA_DIR, "ni_raw")

URLS = {
    "phase1": "https://www.nisra.gov.uk/system/files/statistics/census-2021-main-statistics-for-northern-ireland-phase-1-all-tables.zip",
    "phase3": "https://www.nisra.gov.uk/system/files/statistics/census-2021-main-statistics-for-northern-ireland-phase-3-all-tables.zip"
}

def download_ni_data():
    os.makedirs(NI_RAW_DIR, exist_ok=True)
    
    for key, url in URLS.items():
        dest = os.path.join(NI_RAW_DIR, f"{key}.zip")
        logger.info(f"Downloading {key} from {url}...")
        
        try:
            # Using a head request first to get size
            head = requests.head(url, timeout=10)
            head.raise_for_status()
            content_length = int(head.headers.get('content-length', 0))
            logger.info(f"Target file size: {content_length / 1024 / 1024:.2f} MB")

            r = requests.get(url, stream=True, timeout=30)
            r.raise_for_status()
            
            with open(dest, 'wb') as f:
                for chunk in r.iter_content(chunk_size=65536):
                    f.write(chunk)
            
            actual_size = os.path.getsize(dest)
            if actual_size == content_length:
                logger.info(f"Successfully downloaded {key}.zip ({actual_size} bytes)")
            else:
                logger.error(f"Size mismatch for {key}.zip: Expected {content_length}, got {actual_size}")
                
        except Exception as e:
            logger.error(f"Failed to download {key}: {e}")

if __name__ == "__main__":
    download_ni_data()
