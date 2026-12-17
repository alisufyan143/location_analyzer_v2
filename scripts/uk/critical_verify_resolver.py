import logging
import sys
import os

# Add src to path
sys.path.append(os.path.join(r"d:\Location-Analyzer-Prediction-", "src"))

from location_analyzer.data.united_resolver import UnitedResolver

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')

def test_resolver():
    resolver = UnitedResolver()
    
    # Test Cases: England, Wales, Scotland
    test_cases = [
        {"name": "London (England)", "pc": "SW1A1AA"},
        {"name": "Manchester (England)", "pc": "M11AF"},
        {"name": "Cardiff (Wales)", "pc": "CF101EP"},
        {"name": "Edinburgh (Scotland)", "pc": "EH11BB"}
    ]
    
    print(f"{'Location':<20} | {'PC':<8} | {'Pop':<6} | {'%White':<6} | {'%Muslim':<6} | {'Unemp%':<6} | {'Station':<20} | {'Dist'}")
    print("-" * 110)
    
    for case in test_cases:
        try:
            feats = resolver.get_features(case['pc'])
            if not feats:
                print(f"{case['name']:<20} | {case['pc']:<8} | {'FAILED':<64}")
                continue
            
            p = feats.get('population', 0)
            w = feats.get('white', 0) * 100
            m = feats.get('percent_muslim', 0) * 100
            u = feats.get('unemployment_rate', 0) * 100
            st = feats.get('Nearest_Station_Type', 'N/A')
            d = feats.get('Distance_to_Nearest_Station', 0)
            
            print(f"{case['name']:<20} | {case['pc']:<8} | {p:<6} | {w:>5.1f}% | {m:>6.1f}% | {u:>5.1f}% | {st:<20} | {d:>5.2f}mi")
            
            # Critical validation of Social Grade (AB, C1/C2, DE)
            if 'ab' in feats:
                ab, c1c2, de = feats['ab']*100, feats['c1/c2']*100, feats['de']*100
                print(f"  -> Social Grade: AB={ab:.1f}%, C1/C2={c1c2:.1f}%, DE={de:.1f}%")
            
        except Exception as e:
            print(f"Error testing {case['pc']}: {e}")

    resolver.close()

if __name__ == "__main__":
    test_resolver()
