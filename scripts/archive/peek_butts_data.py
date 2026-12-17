import pandas as pd
import os

files = [
    r"d:\Location-Analyzer-Prediction-\Dataset\Missing Data\Rios Data\Rio's Piri Piri - Coventry (Butts) - CV1 3GJ\2021\Jan.xls",
    r"d:\Location-Analyzer-Prediction-\Dataset\Missing Data\Rios Data\Rio's Piri Piri - Coventry (Butts) - CV1 3GJ\2022\Jan.xls",
    r"d:\Location-Analyzer-Prediction-\Dataset\Missing Data\Rios Data\Rio's Piri Piri - Coventry (Butts) - CV1 3GJ\2023\Jan.xls",
    r"d:\Location-Analyzer-Prediction-\Dataset\Missing Data\Rios Data\Rio's Piri Piri - Coventry (Butts) - CV1 3GJ\2024\Jan.xls"
]

def peek():
    for f in files:
        if os.path.exists(f):
            print(f"\n--- {f} ---")
            try:
                df = pd.read_excel(f, header=None)
                print(df.head(5))
            except Exception as e:
                print(f"Error reading {f}: {e}")
        else:
            print(f"File not found: {f}")

if __name__ == "__main__":
    peek()
