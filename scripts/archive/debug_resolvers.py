import sys
import os
import logging
from datetime import datetime

# Setup logging to console
logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')
logger = logging.getLogger(__name__)

project_root = r"d:\Location-Analyzer-Prediction-"
sys.path.append(os.path.join(project_root, "src"))

try:
    from location_analyzer.data.united_resolver import UnitedResolver
    
    resolver = UnitedResolver()
    
    test_cases = ["B1 1BB", "EH1 1RE"]
    
    for pc in test_cases:
        logger.info(f"--- Testing Postcode: {pc} ---")
        try:
            features = resolver.get_features(pc)
            if not features:
                logger.error(f"FAILED: No features returned for {pc}")
                continue
                
            logger.info(f"SUCCESS: Resolved {len(features)} features.")
            logger.info(f"Sample: Rateable Value = {features.get('rateable_value')}")
            logger.info(f"Sample: Population = {features.get('population')}")
            
            # Check for V4 specific keys
            v4_keys = ["rateable_value", "ethnic_diversity_index", "distance_to_mcdonalds_kfc_mi"]
            for k in v4_keys:
                if k in features:
                    logger.info(f"  [V4] Found {k}: {features[k]}")
                else:
                    logger.error(f"  [V4] MISSING {k}")
                    
        except Exception as e:
            logger.error(f"CRASHED during {pc}: {e}")
            import traceback
            traceback.print_exc()

except Exception as e:
    logger.error(f"SETUP FAILED: {e}")
    import traceback
    traceback.print_exc()
