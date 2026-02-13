import json
import os
import math

# Constants from asw_runner.py
YARDS_TO_NM = 0.000493737
RADIUS_4NM = 8000 * YARDS_TO_NM   # ~3.95 nm (Hull/active)
AREA_P8_NM2 = 100.0

# User Heuristic: "Area * 48" (every 30 mins)
def calculate_daily_capacity_per_group():
    # 1. DDGs (2 per group)
    # Area = Pi * R^2
    area_instant = math.pi * (RADIUS_4NM ** 2)
    ddg_daily = 2 * (area_instant * 48)
    
    # 2. SSNs (2 per group - wait, asw_runner says GROUP_SSNS=2? Let's check. 
    # Yes line 30: GROUP_SSNS = 2)
    ssn_daily = 2 * (area_instant * 48) 
    
    # 3. Helos (1 per DDG = 2 per group)
    # asw_runner: "8 * Area of Dip"
    helo_daily = 2 * (8 * area_instant)
    
    # 4. P-8 (1 per group)
    p8_daily = 1 * AREA_P8_NM2
    
    total = ddg_daily + ssn_daily + helo_daily + p8_daily
    return total

def main():
    json_path = "plots/Logistics_Exposure/exposure_summary.json"
    if not os.path.exists(json_path):
        print(f"Error: {json_path} not found.")
        return
        
    with open(json_path, 'r') as f:
        data = json.load(f)
        
    capacity_1_group = calculate_daily_capacity_per_group()
    capacity_2_groups = capacity_1_group * 2
    
    print(f"--- ASW Search Capacity (2 Groups) ---")
    print(f"Heuristic: Area * 48 (30 min intervals)")
    print(f"Detection Radius: {RADIUS_4NM:.2f} nm (Active/Hull)")
    print(f"Daily Capacity (1 Group): {capacity_1_group:,.2f} nm2")
    print(f"Daily Capacity (2 Groups): {capacity_2_groups:,.2f} nm2")
    print("-" * 40)
    
    scenarios = ["Convoy_CSV", "50_Ships_CSV", "150_Ships_CSV"]
    
    for scn in scenarios:
        if scn not in data: continue
        
        # Determine groups based on scenario
        if "Convoy" in scn:
            groups = 1
            capacity = capacity_1_group
        else:
            groups = 2
            capacity = capacity_2_groups
            
        print(f"\nScenario: {scn} ({groups} Group{'s' if groups > 1 else ''})")
        stats = data[scn]
        for day_stat in stats:
            day = day_stat['Day']
            exposed = day_stat['Exposed_Area_NM2']
            
            pct = (capacity / exposed) * 100
            if pct > 100: pct = 100.0
            
            print(f"  Day {day}: Exposed {exposed:,.0f} nm2 -> Detected {pct:.1f}%")
            
    # Save Detection Rates to JSON
    detection_rates = {}
    for scn in scenarios:
        if scn not in data: continue
        
        # Determine capacity again (or refactor, but this is simple enough)
        capacity = capacity_1_group if "Convoy" in scn else capacity_2_groups
        
        scn_rates = {}
        for day_stat in data[scn]:
            day = day_stat['Day']
            exposed = day_stat['Exposed_Area_NM2']
            pct = (capacity / exposed) 
            if pct > 1.0: pct = 1.0
            scn_rates[str(day)] = round(pct, 4)
            
        # Clean scenario name for key
        key = scn.replace("_CSV", "")
        detection_rates[key] = scn_rates
        
    output_json = "plots/Logistics_Exposure/detection_rates.json"
    with open(output_json, 'w') as f:
        json.dump(detection_rates, f, indent=4)
    print(f"\nDetection rates saved to {output_json}")

if __name__ == "__main__":
    main()
