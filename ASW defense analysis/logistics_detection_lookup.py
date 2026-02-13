import json
import os

# Path relative to where this script is run (or absolute)
JSON_PATH = r"plots/Logistics_Exposure/detection_rates.json"

_RATES_CACHE = None

def load_rates():
    global _RATES_CACHE
    if _RATES_CACHE is not None:
        return _RATES_CACHE
        
    if not os.path.exists(JSON_PATH):
        # Fallback to absolute if simple relative fails
        abs_path = os.path.join(os.path.dirname(__file__), JSON_PATH)
        if not os.path.exists(abs_path):
            print(f"Warning: Detection rates file not found at {JSON_PATH}")
            return {}
        else:
            with open(abs_path, 'r') as f:
                _RATES_CACHE = json.load(f)
    else:
        with open(JSON_PATH, 'r') as f:
            _RATES_CACHE = json.load(f)
            
    return _RATES_CACHE

def get_detection_chance(scenario_type, day):
    """
    Get detection chance (0.0 - 1.0) for a given scenario and day.
    
    Args:
        scenario_type (str): "Convoy", "50_Ships", or "150_Ships"
        day (int or str): Day (1-4)
        
    Returns:
        float: Detection probability (e.g. 0.77). Returns 0.0 if not found.
    """
    rates = load_rates()
    day_str = str(day)
    
    # Normalize scenario names
    key = None
    if "convoy" in scenario_type.lower():
        key = "Convoy"
    elif "50" in scenario_type and "150" not in scenario_type:
        key = "50_Ships"
    elif "150" in scenario_type:
        key = "150_Ships"
        
    if key and key in rates:
        return rates[key].get(day_str, 0.0)
        
    return 0.0

if __name__ == "__main__":
    # Test
    print("Testing Lookup:")
    print(f"Convoy Day 1: {get_detection_chance('Convoy', 1)}")
    print(f"50 Ships Day 3: {get_detection_chance('50_Ships', 3)}")
    print(f"150 Ships Day 4: {get_detection_chance('150_Ships', 4)}")
