import os
import requests
import logging

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s | %(levelname)-8s | %(message)s'
)
logger = logging.getLogger(__name__)

# Config
DATA_DIR = r"d:\Location-Analyzer-Prediction-\data\uk_data"
NAPTAN_URL = "https://naptan.api.dft.gov.uk/v1/access-nodes?dataFormat=csv"
DEST_PATH = os.path.join(DATA_DIR, "naptan_full.csv")

def download_naptan():
    """Download the full NaPTAN dataset."""
    os.makedirs(DATA_DIR, exist_ok=True)
    
    try:
        logger.info(f"Starting download of NaPTAN from {NAPTAN_URL}")
        # Standard timeout might be too short for 100MB+, but NaPTAN API is usually fast
        response = requests.get(NAPTAN_URL, stream=True, timeout=120)
        response.raise_for_status()
        
        with open(DEST_PATH, 'wb') as f:
            for chunk in response.iter_content(chunk_size=8192):
                if chunk:
                    f.write(chunk)
        
        file_size = os.path.getsize(DEST_PATH)
        logger.info(f"Successfully downloaded NaPTAN: {DEST_PATH} ({file_size} bytes)")
        
        if file_size < 10_000_000: # Expected size is ~96MB
             logger.warning("Downloaded file size seems too small. Please check integrity.")
             return False
        return True
        
    except Exception as e:
        logger.error(f"Failed to download NaPTAN: {e}")
        return False

if __name__ == "__main__":
    download_naptan()
