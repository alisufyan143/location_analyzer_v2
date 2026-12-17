import sys
import os
import pandas as pd
import numpy as np
import joblib
import logging

# Add src to path
sys.path.append(os.path.join(os.getcwd(), 'src'))

from location_analyzer.ml.predict import PredictionService, V4EnsembleModel
from location_analyzer.config import settings

def run_deep_diagnostic():
    print("\n--- INITIATING V4 DEEP DIAGNOSTIC ---")
    
    model_dir = "models/v4"
    if not os.path.exists(model_dir):
        print(f"Error: Model directory {model_dir} not found.")
        return

    # 1. Load Service
    service = PredictionService(model_dir=model_dir)
    
    # 2. Mock a typical request for April 2011
    # This matches the user's input: postcode=LU1 2SE, branch=Pepe's
    raw_data = [{
        "branch_name": "Pepe's",
        "Month": 4,
        "DayOfMonth": 1,
        "DayOfWeek": 4, # Friday
        "Year": 2011,
        "avg_household_income": 45000,
        "unemployment_rate": 6.2,
        "Distance_to_Nearest_Station": 0.4,
        "Nearest_Station_Type": "Railway Station",
        "Transport_Accessibility_Score": 7,
        "is_logistics_strike": 0,
        "is_delivery_crackdown": 0,
        "is_payday_window": 0,
        "is_NYE": 0,
        "is_NYD": 0,
        "is_Christmas": 0,
        "is_month_start": 1,
        "percent_muslim": 12.5,
        "is_ramadan": 0,
        "is_eid_al_fitr": 0,
        "is_eid_al_adha": 0,
        "is_Boxing_Day": 0,
        "is_covid_lockdown": 0,
        "Inferred_Brand": "Pepe's",
        "Days_Since_Open": 730,
        "rateable_value": 15000,
        "distance_to_nearest_station_mi": 0.25,
        "distance_to_mcdonalds_kfc_mi": 0.8,
        "distance_to_mosque_mi": 0.4,
        "distance_to_university_mi": 1.5,
        "workplace_to_resident_ratio": 1.2,
        "ethnic_diversity_index": 0.45
    }]
    
    df_raw = pd.DataFrame(raw_data)
    df_aligned = service._align_features(df_raw)
    X_df = service.preprocessor.transform(df_aligned)
    X_df.columns = [col.split('__')[-1] for col in X_df.columns]
    X_df = X_df.fillna(0)
    
    print("\n[PHASE 1] Individual Model Predictions (Pre-Weighting, Real £ Space):")
    
    ensemble = service.ensemble
    individual_preds = {}
    for key, model in ensemble.models.items():
        if key == "tabnet":
            X_array = X_df.values.astype(np.float32)
            log_p = model.predict(X_array).flatten()
        else:
            log_p = model.predict(X_df)
        
        real_p = np.expm1(log_p[0])
        individual_preds[key] = real_p
        weight = ensemble.weights.get(f"{key}_weight", 0.0)
        print(f"  - {key:<8}: £{real_p:>10.2f} (Weight: {weight:.3f})")

    # 3. Ensemble Result
    p_base = ensemble.predict(X_df)[0]
    print(f"\n[PHASE 2] Ensemble Baseline (2024 Prices): £{p_base:.2f}")
    
    # 4. CPI Scaling
    y, m = 2011, 4
    multiplier = service._get_cpi_multiplier(y, m)
    final_val = p_base * multiplier
    
    print(f"\n[PHASE 3] CPI Multiplier Analysis:")
    print(f"  - Target Date: {y}-{m:02d}")
    print(f"  - Multiplier : {multiplier:.4f}")
    print(f"  - Final Sales: £{final_val:.2f} (Daily)")
    print(f"  - Monthly Est: £{final_val * 30:.2f}")

if __name__ == "__main__":
    run_deep_diagnostic()
