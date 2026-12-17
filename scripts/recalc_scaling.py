
import pandas as pd
from pathlib import Path

V4_PATH = Path('d:/Location-Analyzer-Prediction-/data/processed/PHASE 3/v4_features_template.csv')

def calculate_scaling():
    df = pd.read_csv(V4_PATH)
    scot_prefixes = ('AB', 'G', 'IV', 'KA', 'EH', 'KY', 'DD', 'FK', 'KW', 'ZE', 'HS', 'PA', 'PH', 'ML')
    
    df['region'] = df['postcode'].apply(lambda x: 'Scot' if x.strip().upper().startswith(scot_prefixes) else 'EW')
    
    stats = df.groupby('region')['rateable_value'].agg(['mean', 'median', 'std', 'count'])
    print("\n--- Rateable Value Stats per Region ---")
    print(stats)
    
    ratio_mean = stats.loc['EW', 'mean'] / stats.loc['Scot', 'mean']
    ratio_med = stats.loc['EW', 'median'] / stats.loc['Scot', 'median']
    
    print(f"\nRecommended Scaling Factor (Mean-based): {ratio_mean:.2f}")
    print(f"Recommended Scaling Factor (Median-based): {ratio_med:.2f}")

if __name__ == "__main__":
    calculate_scaling()
