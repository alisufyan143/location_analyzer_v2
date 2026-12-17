import zipfile
import os
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s | %(levelname)-8s | %(message)s')
logger = logging.getLogger(__name__)

NI_RAW_DIR = r"d:\Location-Analyzer-Prediction-\data\uk_data\ni_raw"

# The specific files we confirmed exist and need for our features
TARGET_FILES = {
    "phase1.zip": [
        "census-2021-ms-a01.xlsx", # Population
        "census-2021-ms-b01.xlsx", # Ethnicity
        "census-2021-ms-b21.xlsx", # Religion
    ],
    "phase3.zip": [
        "census-2021-ms-f01.xlsx", # Economic Activity
    ]
}

def extract_target_files():
    for zname, files in TARGET_FILES.items():
        zip_path = os.path.join(NI_RAW_DIR, zname)
        if not os.path.exists(zip_path):
            logger.error(f"Zip not found: {zip_path}")
            continue
            
        logger.info(f"Processing {zname}...")
        try:
            with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                for fname in files:
                    logger.info(f"  Extracting {fname}...")
                    zip_ref.extract(fname, NI_RAW_DIR)
            logger.info(f"Finished {zname}")
        except Exception as e:
            logger.error(f"Failed to process {zname}: {e}")

if __name__ == "__main__":
    extract_target_files()
