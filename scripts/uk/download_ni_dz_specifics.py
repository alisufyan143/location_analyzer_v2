import requests
import os
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s | %(levelname)-8s | %(message)s')
logger = logging.getLogger(__name__)

NI_RAW_DIR = r"d:\Location-Analyzer-Prediction-\data\uk_data\ni_raw"

# Direct links obtained from NISRA Flexible Table Builder (Data Zone DZ21 level)
URLS = {
    "ethnicity_dz.csv": "https://build.nisra.gov.uk/en/custom/table.csv?d=PEOPLE&v=DZ21&v=ETHNIC_GROUP_INTERMEDIATE",
    "religion_dz.csv": "https://build.nisra.gov.uk/en/custom/table.csv?d=PEOPLE&v=DZ21&v=RELIGION_BELONG_TO_DVO",
    "labour_dz.csv": "https://build.nisra.gov.uk/en/custom/table.csv?d=PEOPLE&v=DZ21&v=ECONOMIC_ACTIVITY_FTB"
}

def download_dz_files():
    os.makedirs(NI_RAW_DIR, exist_ok=True)
    
    for filename, url in URLS.items():
        dest = os.path.join(NI_RAW_DIR, filename)
        logger.info(f"Downloading {filename} from {url}...")
        
        try:
            r = requests.get(url, stream=True, timeout=60)
            r.raise_for_status()
            
            with open(dest, 'wb') as f:
                for chunk in r.iter_content(chunk_size=65536):
                    f.write(chunk)
            
            logger.info(f"Successfully downloaded {filename} ({os.path.getsize(dest)} bytes)")
                
        except Exception as e:
            logger.error(f"Failed to download {filename}: {e}")

if __name__ == "__main__":
    download_dz_files()
