"""
Complete gap analysis: What the model expects vs what the pipeline provides.
"""
import joblib
import json
from pathlib import Path

PROD_DIR = Path('d:/Location-Analyzer-Prediction-/notebooks/models/production')

# 1. Model's exact feature list (30 features)
preprocessor = joblib.load(PROD_DIR / 'prod_preprocessor.joblib')
model_features = list(preprocessor.feature_names_in_)

# 2. What UnitedResolver currently outputs (from code analysis)
# E/W path returns these keys:
ew_resolver_output = {
    'postcode', 'outercode', 'msoa', 'lat', 'lng',
    'population', 'households', 'avg_household_income',
    'white', 'non-white', 'percent_muslim',
    'unemployment_rate', 'working', 'unemployed',
    'ab', 'c1/c2', 'de',
    # Transport
    'Distance_to_Nearest_Station', 'Nearby_Station_Count',
    'Nearest_Station_Type', 'Transport_Accessibility_Score',
}

# Scotland path returns these keys:
scot_resolver_output = {
    'postcode', 'dz2011', 'dz2022', 'outercode', 'lat', 'lng',
    'unemployment_rate', 'unemployed', 'working', 'population',
    'Transport_Accessibility_Score',
    'avg_household_income', 'households',
    'white', 'non-white', 'percent_muslim',
    'ab', 'c1/c2', 'de',
    'Distance_to_Nearest_Station', 'Nearby_Station_Count', 'Nearest_Station_Type',
}

pipeline_output = ew_resolver_output | scot_resolver_output

# 3. Features NOT in pipeline output but required by model
print("=" * 70)
print("MODEL vs PIPELINE GAP ANALYSIS")
print("=" * 70)

print(f"\nModel expects {len(model_features)} features:")
for f in model_features:
    in_pipeline = f in pipeline_output
    status = "✅ IN PIPELINE" if in_pipeline else "❌ MISSING FROM PIPELINE"
    print(f"  {f:<40} {status}")

missing = [f for f in model_features if f not in pipeline_output]
available = [f for f in model_features if f in pipeline_output]

print(f"\n{'=' * 70}")
print(f"SUMMARY: {len(available)}/{len(model_features)} features available in pipeline")
print(f"MISSING: {len(missing)} features need resolution")
print(f"{'=' * 70}")

for f in missing:
    print(f"\n  ❌ {f}")
    if f in ('rateable_value', 'workplace_to_resident_ratio', 'ethnic_diversity_index'):
        print(f"     -> IN area_metrics TABLE but NOT wired into UnitedResolver.get_features()")
    elif f in ('distance_to_nearest_station_mi', 'distance_to_mcdonalds_kfc_mi', 
               'distance_to_mosque_mi', 'distance_to_university_mi'):
        print(f"     -> Distance feature. NOT in DB. Needs spatial data or GMaps.")
    elif f in ('Month', 'DayOfMonth', 'DayOfWeek'):
        print(f"     -> Calendar/temporal feature. Computed at inference time from target date.")
    elif f in ('Days_Since_Open',):
        print(f"     -> Store-specific. Needs store opening date (external input).")
    elif f in ('Inferred_Brand',):
        print(f"     -> Store-specific. Needs brand classification (external input).")
    elif f.startswith('is_'):
        print(f"     -> Calendar event flag. Computed at inference time from target date.")
    else:
        print(f"     -> UNKNOWN SOURCE. Needs investigation.")

print(f"\n{'=' * 70}")
print("DB TABLE STATUS for area_metrics:")
print("  rateable_value:  LSOA/MSOA level only (VOA file has NO OA data, [c] markers)")
print("  workplace_ratio: MSOA level for E/W, DZ level for Scotland")
print("  diversity_index: OA level for E/W, DZ level for Scotland")
