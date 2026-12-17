
import joblib
import pandas as pd
from pathlib import Path

MODEL_DIR = Path('d:/Location-Analyzer-Prediction-/models/v4')

def inspect_v4_models():
    print("=" * 70)
    print("V4 MODEL INSPECTION")
    print("=" * 70)
    
    try:
        # Check Preprocessor
        print("\n1. Preprocessor Features:")
        pre = joblib.load(MODEL_DIR / 'prod_preprocessor.joblib')
        if hasattr(pre, 'feature_names_in_'):
            print(f"Names In ({len(pre.feature_names_in_)}): {pre.feature_names_in_.tolist()}")
        
        # Check LGBM
        print("\n2. LGBM Model Columns:")
        lgb = joblib.load(MODEL_DIR / 'prod_lgb_model.joblib')
        # LGBM usually stores feature names
        if hasattr(lgb, 'feature_name_'):
            print(f"LGBM Features ({len(lgb.feature_name_)}): {lgb.feature_name_}")
        
    except Exception as e:
        print(f"ERROR: {e}")

if __name__ == "__main__":
    inspect_v4_models()
