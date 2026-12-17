import sys
import os
import pandas as pd
import numpy as np
import joblib
import json
import re
import torch
from pytorch_tabnet.tab_model import TabNetRegressor
from sqlalchemy import text # Use text for health check if needed
# from sqlalchemy import create_session_factory # Removed incorrect import

# Add src to path
sys.path.append(os.path.join(os.getcwd(), 'src'))

from location_analyzer.ml.predict import PredictionService, V4EnsembleModel
from location_analyzer.data.repository import PostcodeRepository
from location_analyzer.data.database import create_session_factory
from location_analyzer.config import settings

def run_ultimate_diagnostic(postcode="LU1 2SE", branch_name="Pepe's"):
    print(f"\n{'='*80}")
    print(f"  V4 ULTIMATE PIPELINE TRACE: {postcode} | {branch_name}")
    print(f"{'='*80}")

    # --- STEP 1: DATABASE LOAD ---
    print("\n[STEP 1] DATABASE LOOKUP")
    session_factory = create_session_factory()
    with session_factory() as session:
        repo = PostcodeRepository(session)
        raw_db_features = repo.get_features_for_postcode(postcode)
        
    if not raw_db_features:
        print(f"❌ ERROR: No data found in DB for {postcode}. Prediction impossible.")
        return

    print("  RAW DB FIELDS FOUND:")
    for k, v in sorted(raw_db_features.items()):
        print(f"    - {k:<30}: {v}")

    # --- STEP 2: FEATURE ALIGNMENT & BRAND RESOLUTION ---
    print("\n[STEP 2] FEATURE ALIGNMENT & BRAND RESOLUTION")
    service = PredictionService(model_dir="models/v4")
    
    # Define the 30 columns the model expects
    training_cols = [
        'avg_household_income', 'unemployment_rate', 'Distance_to_Nearest_Station', 
        'Nearest_Station_Type', 'Transport_Accessibility_Score', 'is_logistics_strike', 
        'is_delivery_crackdown', 'is_payday_window', 'is_NYE', 'is_NYD', 'is_Christmas', 
        'is_month_start', 'percent_muslim', 'is_ramadan', 'is_eid_al_fitr', 
        'is_eid_al_adha', 'is_Boxing_Day', 'is_covid_lockdown', 'Inferred_Brand', 
        'Days_Since_Open', 'rateable_value', 'distance_to_nearest_station_mi', 
        'distance_to_mcdonalds_kfc_mi', 'distance_to_mosque_mi', 'distance_to_university_mi', 
        'workplace_to_resident_ratio', 'ethnic_diversity_index', 'Month', 
        'DayOfMonth', 'DayOfWeek'
    ]

    # Mocking the request format by merging DB features with defaults
    input_dict = {col: 0.0 for col in training_cols} # Default to 0
    input_dict.update(raw_db_features)
    
    # Set specific date/brand fields
    input_dict["branch_name"] = branch_name
    input_dict["Inferred_Brand"] = branch_name # MUST BE A STRING!
    input_dict["Days_Since_Open"] = 730 # MUST be mature, not 0!
    input_dict["Month"] = 4 
    input_dict["DayOfMonth"] = 1
    input_dict["DayOfWeek"] = 4 # Friday
    input_dict["Year"] = 2011 # For CPI
    
    # Flags (Mostly off)
    for flag in [c for c in training_cols if c.startswith('is_')]:
        input_dict[flag] = 0
    input_dict["is_month_start"] = 1

    df_raw = pd.DataFrame([input_dict])
    df_aligned = service._align_features(df_raw)
    
    print("  ALIGNED FEATURES (30 COLUMNS):")
    for col in df_aligned.columns:
        val = df_aligned[col].iloc[0]
        print(f"    - {col:<30}: {val} ({type(val).__name__})")

    # --- STEP 3: PREPROCESSING (Target Encoding & Scaling) ---
    print("\n[STEP 3] PREPROCESSING (ColumnTransformer)")
    X_processed = service.preprocessor.transform(df_aligned)
    
    # We can inspect the transformers individually
    # transformers_ is a list of (name, transformer, columns)
    categorical_cols = ['Nearest_Station_Type', 'Inferred_Brand', 'Month', 'DayOfMonth', 'DayOfWeek']
    
    print("  INTERNAL TRANSFORMATIONS:")
    # 3a. Target Encoding
    cat_vals = X_processed.filter(like='cat__')
    print("    -> Categorical (TargetEncoded Mean-Log-Sales):")
    for col in cat_vals.columns:
        print(f"       {col:<30}: {cat_vals[col].iloc[0]:.4f}")

    # 3b. Continuous Scaling
    num_vals = X_processed.filter(like='num__')
    print("\n    -> Continuous (RobustScaled + Yeo-Johnson):")
    for col in num_vals.columns:
        print(f"       {col:<30}: {num_vals[col].iloc[0]:.4f}")

    # --- STEP 4: INDIVIDUAL SUB-MODELS ---
    print("\n[STEP 4] SUB-MODEL INFERENCE (Real £ Space)")
    X_clean = X_processed.copy()
    X_clean.columns = [col.split('__')[-1] for col in X_clean.columns]
    X_clean = X_clean.fillna(0)
    
    ensemble = service.ensemble
    individual_results = {}
    for key, model in ensemble.models.items():
        if key == "tabnet":
            X_np = X_clean.values.astype(np.float32)
            log_p = model.predict(X_np).flatten()[0]
        else:
            log_p = model.predict(X_clean)[0]
        
        real_p = np.expm1(log_p)
        weight = ensemble.weights.get(f"{key}_weight", 0)
        individual_results[key] = (real_p, weight)
        print(f"    - {key:<10}: Log={log_p:.4f} -> Real=£{real_p:,.2f}  (Weight: {weight:.3f})")

    # --- STEP 5: ENSEMBLE WEIGHTING ---
    print("\n[STEP 5] ENSEMBLE BLENDING")
    p_base = ensemble.predict(X_clean)[0]
    print(f"    Weighted Arithmetic Average: £{p_base:,.2f} (2024 Price Level)")

    # --- STEP 6: NOMINAL SCALING (CPI) ---
    print("\n[STEP 6] NOMINAL SCALING (CPI DEFLATION)")
    y, m = 2011, 4
    multiplier = service._get_cpi_multiplier(y, m)
    final_val = p_base * multiplier
    
    print(f"    Target Date       : {y}-{m:02d}")
    print(f"    CPI Multiplier    : {multiplier:.4f}")
    print(f"    Final Daily Sale  : £{final_val:,.2f}")
    print(f"    Final Monthly Sale: £{final_val * 30:,.2f}")

    print(f"\n{'='*80}")
    print("  DIAGNOSTIC COMPLETE")
    print(f"{'='*80}\n")

if __name__ == "__main__":
    # If a postcode is passed as arg, use it
    target_pc = sys.argv[1] if len(sys.argv) > 1 else "LU1 2SE"
    run_ultimate_diagnostic(target_pc)
