import joblib
import pandas as pd
import numpy as np
import os

project_root = r"d:\Location-Analyzer-Prediction-"
prep_path = os.path.join(project_root, "models", "v4", "prod_preprocessor.joblib")

if os.path.exists(prep_path):
    prep = joblib.load(prep_path)
    
    # Generate dummy data matching the input schema
    required_features = [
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
    df_dummy = pd.DataFrame(np.random.rand(1, 30), columns=required_features)
    # Ensure categorical columns are strings if needed (Nearest_Station_Type)
    df_dummy['Nearest_Station_Type'] = 'Railway Station'
    
    try:
        X_out = prep.transform(df_dummy)
        print(f"Transform output type: {type(X_out)}")
        print(f"Transform output shape: {X_out.shape}")
        
        if hasattr(prep, 'get_feature_names_out'):
            names = prep.get_feature_names_out()
            print(f"Feature Names Out ({len(names)}):")
            print(names.tolist())
        else:
            print("get_feature_names_out not supported.")
            
    except Exception as e:
        print(f"Transform failed: {e}")
else:
    print(f"Preprocessor not found at {prep_path}")
