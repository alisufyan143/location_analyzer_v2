import zipfile
from pathlib import Path

zip_path = Path(r"d:\Location-Analyzer-Prediction-\data\uk_data\census2021-ts062.zip")
with zipfile.ZipFile(zip_path, 'r') as z:
    print("Files in census2021-ts062.zip:")
    for name in z.namelist():
        if "oa" in name.lower() or "metadata" in name.lower():
            print(f" - {name}")
