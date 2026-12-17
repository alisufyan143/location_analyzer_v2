import zipfile
import os
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s | %(levelname)-8s | %(message)s')
logger = logging.getLogger(__name__)

NI_RAW_DIR = r"d:\Location-Analyzer-Prediction-\data\uk_data\ni_raw"

def list_zip_contents():
    zips = ["phase1.zip", "phase3.zip"]
    
    for zname in zips:
        path = os.path.join(NI_RAW_DIR, zname)
        if not os.path.exists(path):
            logger.error(f"File not found: {path}")
            continue
            
        logger.info(f"\n--- Contents of {zname} ---")
        try:
            with zipfile.ZipFile(path, 'r') as zip_ref:
                # Count and list first few files or specifically CSVs
                files = zip_ref.namelist()
                csv_files = [f for f in files if f.endswith('.csv')]
                logger.info(f"Total files: {len(files)}, CSV files: {len(csv_files)}")
                
                # Report relevant table candidates based on NISRA codes
                # Population: MS-A01, Ethnicity: MS-B01, Religion: MS-B21, Labour: MS-F01
                targets = ["MS-A01", "MS-B01", "MS-B21", "MS-F01"]
                for target in targets:
                    matches = [f for f in csv_files if target in f]
                    for m in matches:
                        logger.info(f"MATCH: {m}")
        except Exception as e:
            logger.error(f"Failed to read {zname}: {e}")

if __name__ == "__main__":
    list_zip_contents()
