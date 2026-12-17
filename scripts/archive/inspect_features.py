import pandas as pd

df = pd.read_csv(r'd:\Location-Analyzer-Prediction-\data\processed\v3_master_combined.csv')
print(f"Shape: {df.shape}")
print(f"\n{'='*80}")
print("ALL COLUMNS AND THEIR BASIC STATS")
print(f"{'='*80}\n")

for col in df.columns:
    if df[col].dtype in ['float64', 'int64', 'float32', 'int32']:
        mn = df[col].min()
        mx = df[col].max()
        mean = df[col].mean()
        print(f"  {col:40s}  dtype={str(df[col].dtype):8s}  min={mn:>12.4f}  max={mx:>12.4f}  mean={mean:>12.4f}")
    else:
        nunique = df[col].nunique()
        sample = df[col].dropna().iloc[0] if len(df[col].dropna()) > 0 else 'N/A'
        print(f"  {col:40s}  dtype={str(df[col].dtype):8s}  unique={nunique:>6d}  sample='{sample}'")
