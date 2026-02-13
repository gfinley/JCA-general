import json
import os

# Path relative to Air Defense Analysis folder (or absolute)
JSON_PATH = r"plots/detection_rates_air_defense.json"

_AD_RATES_CACHE = None

def load_rates():
    global _AD_RATES_CACHE
    if _AD_RATES_CACHE is not None:
        return _AD_RATES_CACHE
        
    if not os.path.exists(JSON_PATH):
        # Fallback to absolute if simple relative fails
        abs_path = os.path.join(os.path.dirname(__file__), JSON_PATH)
        if not os.path.exists(abs_path):
            print(f"Warning: AD rates file not found at {JSON_PATH}")
            return {}
        else:
            with open(abs_path, 'r') as f:
                _AD_RATES_CACHE = json.load(f)
    else:
        with open(JSON_PATH, 'r') as f:
            _AD_RATES_CACHE = json.load(f)
            
    return _AD_RATES_CACHE

def get_air_defense_rate(scenario_type, day, k, threat_type):
    """
    Get Air Defense detection rate (0.0 - 1.0).
    
    Args:
        scenario_type (str): "Convoy", "50", "50_Ships", "150", "150_Ships"
        day (int): Day (1-4)
        k (int): Number of escorts/groups (1-20)
        threat_type (str): "ASCM" or "ASBM"
        
    Returns:
        float: Detection rate. Returns 0.0 if not found.
    """
    rates = load_rates()
    day_str = str(day)
    k_str = str(k)
    threat_key = threat_type.upper()
    
    # Normalize scenario names to match JSON keys
    key = None
    scn_lower = str(scenario_type).lower()
    
    if "convoy" in scn_lower:
        key = "Convoy"
    elif "50" in scn_lower and "150" not in scn_lower:
        key = "50_Ships"
    elif "150" in scn_lower:
        key = "150_Ships"
        
    if not key or key not in rates:
        return 0.0
        
    day_data = rates[key].get(day_str)
    if not day_data:
        return 0.0
        
    k_data = day_data.get(k_str)
    if not k_data:
        return 0.0
        
    return k_data.get(threat_key, 0.0)

if __name__ == "__main__":
    # Test
    print("Testing AD Lookup:")
    print(f"Convoy Day 1, K=1, ASCM: {get_air_defense_rate('Convoy', 1, 1, 'ASCM')}")
    print(f"50 Ships Day 3, K=5, ASBM: {get_air_defense_rate('50', 3, 5, 'ASBM')}")
    print(f"150 Ships Day 4, K=10, ASCM: {get_air_defense_rate('150', 4, 10, 'ASCM')}")
