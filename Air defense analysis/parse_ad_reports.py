import os
import json
import re

BASE_DIR = r"c:\Users\matth_yliidp5\OneDrive\01 School\JCA general\Air defense analysis\plots"
OUTPUT_JSON = os.path.join(BASE_DIR, "detection_rates_air_defense.json")

SCENARIOS = {
    "Convoy": "Convoy_CSV",
    "50_Ships": "50_Ships_CSV",
    "150_Ships": "150_Ships_CSV"
}

def parse_report(filepath):
    """Parses a Coverage_Report.txt file."""
    if not os.path.exists(filepath):
        print(f"Warning: File not found: {filepath}")
        return {}

    data = {}
    current_day = None
    
    with open(filepath, 'r') as f:
        for line in f:
            line = line.strip()
            
            # Detect Day
            day_match = re.match(r"--- Day (\d+) ---", line)
            if day_match:
                current_day = int(day_match.group(1))
                data[current_day] = {}
                continue
                
            # Skip headers/separators
            if "ASBM Cov" in line or "---" in line or not line:
                continue
                
            # Parse Data Line: K | ASBM | ASCM | Combined
            # Example: 1     | 0.9992          | 0.0308          | 0.5150
            parts = [p.strip() for p in line.split('|')]
            if len(parts) >= 3:
                try:
                    k = int(parts[0])
                    asbm = float(parts[1])
                    ascm = float(parts[2])
                    
                    data[current_day][k] = {
                        "ASBM": asbm,
                        "ASCM": ascm
                    }
                except ValueError:
                    continue
                    
    return data

def main():
    all_data = {}
    
    for friendly_name, folder_name in SCENARIOS.items():
        report_path = os.path.join(BASE_DIR, folder_name, "Coverage_Report.txt")
        print(f"Parsing {friendly_name} from {report_path}...")
        
        scenario_data = parse_report(report_path)
        all_data[friendly_name] = scenario_data
        
    with open(OUTPUT_JSON, 'w') as f:
        json.dump(all_data, f, indent=4)
        
    print(f"Successfully exported Air Defense rates to {OUTPUT_JSON}")

if __name__ == "__main__":
    main()
