import sys
import os
import pandas as pd
import numpy as np
import joblib
from unittest.mock import MagicMock

# Add src to path
sys.path.append(os.path.join(os.getcwd(), 'src'))

from location_analyzer.ml.predict import PredictionService, V4EnsembleModel

def test_pipeline_alignment():
    print("\n--- Verifying V4 Pipeline Alignment ---")
    
    # 1. Mock the artifacts loading to avoid needing real files
    PredictionService._load_artifacts = MagicMock()
    V4EnsembleModel._load_ensemble = MagicMock()
    
    service = PredictionService(model_dir="/tmp/models")
    service.preprocessor = MagicMock()
    # Mock preprocessor to return a dummy dataframe with correct columns
    dummy_out = pd.DataFrame(np.random.randn(1, 30))
    service.preprocessor.transform.return_value = dummy_out
    
    service.ensemble = V4EnsembleModel(model_dir="/tmp/models")
    service.ensemble.weights = {"lgb_weight": 1.0}
    service.ensemble.models = {"lgb": MagicMock()}
    
    # Test Data: January 1st
    raw_data = [{
        "branch_name": "Pepe's",
        "Month": 1,
        "DayOfMonth": 1,
        "DayOfWeek": 5,
        "avg_household_income": 50000,
        "unemployment_rate": 5.0,
        "Distance_to_Nearest_Station": 0.5,
        "Nearest_Station_Type": "Underground",
        "Transport_Accessibility_Score": 8,
        "is_logistics_strike": 0,
        "is_delivery_crackdown": 0,
        "is_payday_window": 0,
        "is_NYE": 0,
        "is_NYD": 1,
        "is_Christmas": 0,
        "is_month_start": 1,
        "percent_muslim": 15,
        "is_ramadan": 0,
        "is_eid_al_fitr": 0,
        "is_eid_al_adha": 0,
        "is_Boxing_Day": 0,
        "is_covid_lockdown": 0,
        "Inferred_Brand": "Pepe's",
        "Days_Since_Open": 1000,
        "rateable_value": 20000,
        "distance_to_nearest_station_mi": 0.3,
        "distance_to_mcdonalds_kfc_mi": 1.2,
        "distance_to_mosque_mi": 0.5,
        "distance_to_university_mi": 2.1,
        "workplace_to_resident_ratio": 1.5,
        "ethnic_diversity_index": 0.6
    }]
    
    # 2. Check Categorical Forcing
    df_raw = pd.DataFrame(raw_data)
    df_aligned = service._align_features(df_raw)
    
    month_dtype = str(df_aligned['Month'].dtype)
    print(f"1. Month Dtype: {month_dtype} (Expected: object/string)")
    print(f"2. DayOfMonth Dtype: {df_aligned['DayOfMonth'].dtype} (Expected: object/string)")
    print(f"3. DayOfWeek Dtype: {df_aligned['DayOfWeek'].dtype} (Expected: object/string)")
    
    # In modern pandas, .astype(str) might return 'str' or 'object' or 'string'
    categorical_ok = any(t in month_dtype for t in ['str', 'object', 'string'])
    print(f"CATEGORICAL FORCING: {'✅ PASS' if categorical_ok else '❌ FAIL'}")

    # 3. Check Log Averaging Mathematics
    # Model A: Log(10) -> Real 9
    # Model B: Log(20) -> Real 19
    # Weight A=0.5, B=0.5
    # Expected Real Average: (9*0.5 + 19*0.5) = 14
    
    mock_model_a = MagicMock()
    mock_model_a.predict.return_value = np.array([np.log1p(10.0)]) # log1p of 10
    
    mock_model_b = MagicMock()
    mock_model_b.predict.return_value = np.array([np.log1p(20.0)]) # log1p of 20
    
    ensemble = V4EnsembleModel(model_dir="/tmp/models")
    ensemble.models = {"a": mock_model_a, "b": mock_model_b}
    ensemble.weights = {"a_weight": 0.5, "b_weight": 0.5}
    
    result = ensemble.predict(pd.DataFrame())
    print(f"4. Ensemble Output (Mock): {result[0]:.2f} (Expected: ~15.0 for arithmetic mean of 10 and 20)")
    
    # Logic: expm1(log1p(10)) = 10. expm1(log1p(20)) = 20. (10+20)/2 = 15.
    math_ok = abs(result[0] - 15.0) < 0.01
    print(f"LOG REVERSAL MATH: {'✅ PASS' if math_ok else '❌ FAIL'}")

if __name__ == "__main__":
    test_pipeline_alignment()
