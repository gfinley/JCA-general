import csv
import os
from collections import defaultdict

BASE_DOCS = r"..\Base Documents"
FILES = {
    "150_Ships": os.path.join(BASE_DOCS, "150_ship_routes.csv"),
    "50_Ships": os.path.join(BASE_DOCS, "50_ship_routes.csv")
}

def analyze_file(name, filepath):
    if not os.path.exists(filepath):
        print(f"[{name}] File not found: {filepath}")
        return

    max_steps = defaultdict(int)
    all_ships = set()
    
    # Analyze Final Positions
    final_lats = []
    final_lons = []
    
    # Reload to get final positions efficiently or store them in first pass
    # Let's adjust first pass
    final_positions = {} # ship_id -> (lat, lon)
    
    with open(filepath, 'r') as f:
        reader = csv.DictReader(f)
        for row in reader:
            ship_id = row['Ship_ID']
            step = int(row['Step_Index'])
            lat = float(row['Latitude'])
            lon = float(row['Longitude'])
            
            all_ships.add(ship_id)
            
            # Update max step
            if step >= max_steps[ship_id]:
                max_steps[ship_id] = step
                final_positions[ship_id] = (lat, lon)
    
    # Destination Centroid (Cebu approx)
    # Let's just look at the cluster of arrival points
    # Avg final lat/lon
    avg_final_lat = sum(p[0] for p in final_positions.values()) / len(final_positions)
    avg_final_lon = sum(p[1] for p in final_positions.values()) / len(final_positions)
    
    print(f"--- {name} ---")
    print(f"Total Ships: {len(all_ships)}")
    print(f"Avg Final Position: {avg_final_lat:.4f}, {avg_final_lon:.4f}")
    
    # Define "Arrival" as being within reasonable distance of the group average final position
    # or check bounds.
    # Let's just print range of final positions
    lats = [p[0] for p in final_positions.values()]
    lons = [p[1] for p in final_positions.values()]
    
    print(f"Final Lat Range: {min(lats):.4f} to {max(lats):.4f}")
    print(f"Final Lon Range: {min(lons):.4f} to {max(lons):.4f}")
    
    # Arrival Stats (Time)
    arrival_steps = [max_steps[s] for s in all_ships]
    min_step = min(arrival_steps)
    max_step = max(arrival_steps)
    
    if name == "150_Ships": ticks_per_day = 82
    else: ticks_per_day = 76
    
    min_hours = min_step * (24.0 / ticks_per_day)
    max_hours = max_step * (24.0 / ticks_per_day)
    
    print(f"Earliest Arrival: Step {min_step} ({min_hours:.2f} hrs / {min_hours/24:.2f} days)")
    print(f"Latest Arrival:   Step {max_step} ({max_hours:.2f} hrs / {max_hours/24:.2f} days)")
    print(f"Time Spread: {(max_hours - min_hours):.2f} hours")
    print("")

def main():
    for name, path in FILES.items():
        analyze_file(name, path)

if __name__ == "__main__":
    main()
