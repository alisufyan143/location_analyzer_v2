import os
import requests
import logging
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Dict

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s | %(levelname)-8s | %(message)s'
)
logger = logging.getLogger(__name__)

# Config
DATA_DIR = r"d:\Location-Analyzer-Prediction-\data\uk_data"
MAX_WORKERS = 4  # Adjust based on bandwidth

DATASETS = {
    "census_ts001": "https://www.nomisweb.co.uk/output/census/2021/census2021-ts001.zip",
    "census_ts021": "https://www.nomisweb.co.uk/output/census/2021/census2021-ts021.zip",
    "census_ts030": "https://www.nomisweb.co.uk/output/census/2021/census2021-ts030.zip",
    "census_ts066": "https://www.nomisweb.co.uk/output/census/2021/census2021-ts066.zip",
    "imd_2019": "https://assets.publishing.service.gov.uk/media/5dc407b440f0b6379a7acc8d/File_7_-_All_IoD2019_Scores__Ranks__Deciles_and_Population_Denominators_3.csv"
}

def download_file(name: str, url: str) -> bool:
    """Download a single file and return success status."""
    filename = url.split('/')[-1]
    if name == "imd_2019":
        filename = "imd_2019_england.csv"
    
    dest_path = os.path.join(DATA_DIR, filename)
    
    try:
        logger.info(f"Starting download: {name} from {url}")
        response = requests.get(url, stream=True, timeout=60)
        response.raise_for_status()
        
        with open(dest_path, 'wb') as f:
            for chunk in response.iter_content(chunk_size=8192):
                if chunk:
                    f.write(chunk)
        
        file_size = os.path.getsize(dest_path)
        logger.info(f"Finished download: {filename} ({file_size} bytes)")
        return True
    
    except Exception as e:
        logger.error(f"Failed to download {name}: {e}")
        return False

def verify_downloads() -> Dict[str, bool]:
    """Verify that all files exist and have non-trivial size."""
    results = {}
    logger.info("--- Verification Report ---")
    
    for name, url in DATASETS.items():
        filename = url.split('/')[-1]
        if name == "imd_2019":
            filename = "imd_2019_england.csv"
        
        path = os.path.join(DATA_DIR, filename)
        exists = os.path.exists(path)
        size = os.path.getsize(path) if exists else 0
        
        # Valid if exists and > 1KB
        is_valid = exists and size > 1024
        results[name] = is_valid
        
        status = "OK" if is_valid else "FAILED"
        logger.info(f"{name:<15}: {status} ({size} bytes)")
    
    return results

def main():
    os.makedirs(DATA_DIR, exist_ok=True)
    
    logger.info(f"Starting parallel download of {len(DATASETS)} datasets...")
    
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        futures = {executor.submit(download_file, name, url): name for name, url in DATASETS.items()}
        
        for future in as_completed(futures):
            name = futures[future]
            try:
                success = future.result()
                if success:
                    logger.info(f"Completed: {name}")
                else:
                    logger.warning(f"Failed: {name}")
            except Exception as e:
                logger.error(f"Error processing {name}: {e}")

    # Final Verification
    verify_downloads()

if __name__ == "__main__":
    main()
