import logging
import sys
import os
import traceback
from datetime import datetime
import pandas as pd

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Add src to path
project_root = r"d:\Location-Analyzer-Prediction-"
sys.path.append(os.path.join(project_root, "src"))

try:
    from location_analyzer.ml.predict import PredictionService
    from location_analyzer.data.united_resolver import UnitedResolver
    from location_analyzer.utils.calendar_utils import CalendarUtility

    # 1. Test PredictionService loading
    model_dir = os.path.join(project_root, "models", "v4")
    logger.info(f"Initialising PredictionService with {model_dir}...")
    service = PredictionService(model_dir)
    logger.info("✅ PredictionService initialized successfully.")

    # Feature Source Mapping for the 30 V4 Features
    FEATURE_METADATA = {
        'avg_household_income': 'UnitedResolver (UK Master DB)',
        'unemployment_rate': 'UnitedResolver (UK Master DB)',
        'Distance_to_Nearest_Station': 'UnitedResolver (UK Master DB / SQL)',
        'Nearest_Station_Type': 'UnitedResolver (UK Master DB / SQL)',
        'Transport_Accessibility_Score': 'UnitedResolver (UK Master DB)',
        'is_logistics_strike': 'CalendarUtility (Logic/Strikes Index)',
        'is_delivery_crackdown': 'CalendarUtility (Logic/Index)',
        'is_payday_window': 'CalendarUtility (Date Logic)',
        'is_NYE': 'CalendarUtility (Date Logic)',
        'is_NYD': 'CalendarUtility (Date Logic)',
        'is_Christmas': 'CalendarUtility (Date Logic)',
        'is_month_start': 'CalendarUtility (Date Logic)',
        'percent_muslim': 'UnitedResolver (Census 2021)',
        'is_ramadan': 'CalendarUtility (Hijri Calculation)',
        'is_eid_al_fitr': 'CalendarUtility (Hijri Calculation)',
        'is_eid_al_adha': 'CalendarUtility (Hijri Calculation)',
        'is_Boxing_Day': 'CalendarUtility (Date Logic)',
        'is_covid_lockdown': 'CalendarUtility (Historical Logic)',
        'Inferred_Brand': 'Pipeline Injection (Branch Matcher)',
        'Days_Since_Open': 'Pipeline Injection (Maturation Logic)',
        'rateable_value': 'UnitedResolver (VOA Data)',
        'distance_to_nearest_station_mi': 'UnitedResolver (Geo Calculation)',
        'distance_to_mcdonalds_kfc_mi': 'UnitedResolver (Geo Calculation)',
        'distance_to_mosque_mi': 'UnitedResolver (Geo Calculation)',
        'distance_to_university_mi': 'UnitedResolver (Geo Calculation)',
        'workplace_to_resident_ratio': 'UnitedResolver (Demographics)',
        'ethnic_diversity_index': 'UnitedResolver (Demographics)',
        'Month': 'CalendarUtility (Temporal)',
        'DayOfMonth': 'CalendarUtility (Temporal)',
        'DayOfWeek': 'CalendarUtility (Temporal)'
    }

    # 2. Regional Test Cases
    test_cases = [
        {"name": "England", "postcode": "B1 1BB"},
        {"name": "Wales", "postcode": "CF10 1AA"},
        {"name": "Scotland", "postcode": "EH1 1RE"},
        {"name": "Northern Ireland", "postcode": "BT1 1AA"}
    ]

    resolver = UnitedResolver()
    temporal = CalendarUtility.get_features_for_date(datetime.now())

    for case in test_cases:
        region = case["name"]
        pc = case["postcode"]
        logger.info(f"\n{'='*60}")
        logger.info(f" TESTING REGION: {region} ({pc})")
        logger.info(f"{'='*60}")
        
        try:
            # Resolve features
            feat = resolver.get_features(pc)
            
            # Prepare full 30-feature vector
            test_input = feat.copy()
            test_input.update(temporal)
            test_input["Inferred_Brand"] = 1
            test_input["Days_Since_Open"] = 1000
            
            # Print Feature Breakdown for ALL cases
            logger.info(f"\n[V4 FEATURE INPUT BREAKDOWN: {region} ({pc})]")
            header = f"{'Feature Name':<35} | {'Source':<35} | {'Value':<15}"
            logger.info("-" * len(header))
            logger.info(header)
            logger.info("-" * len(header))
            
            for f_name, source in FEATURE_METADATA.items():
                val = test_input.get(f_name, "MISSING!")
                if isinstance(val, float):
                    val_str = f"{val:.4f}"
                else:
                    val_str = str(val)
                logger.info(f"{f_name:<35} | {source:<35} | {val_str:<15}")
            logger.info("-" * len(header))

            # Run prediction
            preds = service.predict([test_input])
            logger.info(f"\n✅ Prediction result: £{preds[0]:,.2f}")

        except Exception as e:
            logger.error(f"❌ Verification failed for {region}: {e}")
            traceback.print_exc()

    logger.info("\n✅ Regional verification complete.")

except Exception as e:
    logger.error(f"Verification setup failed: {e}")
    traceback.print_exc()
    sys.exit(1)
