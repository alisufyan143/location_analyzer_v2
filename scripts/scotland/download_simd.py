import requests
import os

url = "https://www.opendata.nhs.scot/dataset/78d41fa9-1a62-4f7b-9edb-3e8522a93378/resource/acade396-8430-4b34-895a-b3e757fa346e/download/simd2020v2_22062020.csv"
output_path = "data/scottish_data/simd_2020v2.csv"

print(f"Downloading SIMD 2020v2 from: {url}")
try:
    response = requests.get(url, timeout=60)
    response.raise_for_status()
    with open(output_path, "wb") as f:
        f.write(response.content)
    print(f"Successfully saved to: {output_path}")
    print(f"File size: {os.path.getsize(output_path) / 1024:.2f} KB")
except Exception as e:
    print(f"Error: {e}")
