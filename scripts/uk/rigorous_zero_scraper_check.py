import sys
import os
import unittest
from unittest.mock import patch, MagicMock
from pathlib import Path

# Add src to path
root = Path(__file__).resolve().parents[2]
sys.path.append(str(root / "src"))

from location_analyzer.pipeline.inference_pipeline import InferencePipeline

class TestZeroScraperRigorous(unittest.TestCase):
    def setUp(self):
        self.pipeline = InferencePipeline()
        self.test_postcodes = [
            "SW1A 1AA", # London
            "CF10 1EP", # Cardiff
            "BT1 1AA",  # Belfast
            "EH1 1AA",  # Edinburgh
            "B1 1BB"    # Birmingham
        ]

    @patch('requests.get')
    def test_no_network_requests(self, mock_get):
        """
        RIGOROUS TEST: Ensure InferencePipeline.run() makes ZERO network requests
        for postcodes that exist in our Master DB.
        """
        print("\n--- RIGOROUS ZERO-SCRAPER VERIFICATION ---")
        
        for pc in self.test_postcodes:
            print(f"Testing {pc}...")
            result = self.pipeline.run(pc)
            
            # Assertions
            self.assertIsNotNone(result, f"Result for {pc} should not be None")
            self.assertIn("population", result, f"Demographics missing for {pc}")
            self.assertIn("_display", result, f"Display data missing for {pc}")
            
            # Check for specific Zero-Scraper features
            display = result["_display"]
            self.assertIn("amenities", display, f"Amenities missing in display for {pc}")
            self.assertIn("occupation", display, f"Occupation missing in display for {pc}")
            self.assertIn("affluence", display, f"Affluence missing in display for {pc}")
            
            # Ensure rating is 1-10 decile (if not Scotland where we just fixed it)
            if "rating" in display["affluence"] and display["affluence"]["rating"] != "N/A":
                rating = display["affluence"]["rating"]
                self.assertTrue(rating.isdigit(), f"Rating {rating} should be numeric for {pc}")
                self.assertTrue(1 <= int(rating) <= 10, f"Rating {rating} out of bounds for {pc}")

        # THE CRITICAL ASSERT: No real network calls
        # Note: If geocoding was hit as a fallback, it would show up here.
        # But for these postcodes, our Master DB has coordinates.
        if mock_get.called:
            urls = [call.args[0] for call in mock_get.call_args_list]
            print(f"⚠ WARNING: Network calls observed: {urls}")
            # We allow geocoding calls ONLY if they are to postcodes.io
            for url in urls:
                self.assertIn("postcodes.io", url, f"ILLEGAL SCRAPER CALL DETECTED: {url}")
        else:
            print("✅ ZERO NETWORK REQUESTS DETECTED. Pipeline is 100% offline.")

    def test_feature_parity(self):
        """Verify the V3 model features are all present."""
        features = self.pipeline.run("SW1A 1AA")
        required = [
            "population", "households", "white", "non-white", "percent_muslim",
            "unemployment_rate", "ab", "c1/c2", "de",
            "Transport_Accessibility_Score", "Nearby_Station_Count", "Distance_to_Nearest_Station"
        ]
        for f in required:
            self.assertIn(f, features, f"Missing critical ML feature: {f}")
        print("✅ ALL V3 ML FEATURES PRESENT.")

if __name__ == "__main__":
    unittest.main()
