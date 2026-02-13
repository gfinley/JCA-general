import csv
import os
import math
import matplotlib.pyplot as plt
import numpy as np

BASE_DOCS = r"..\Base Documents"
FILES = {
    "150_Ships": os.path.join(BASE_DOCS, "150_ship_routes.csv"),
    "50_Ships": os.path.join(BASE_DOCS, "50_ship_routes.csv"),
    "Convoy": os.path.join(BASE_DOCS, "convoy_routes.csv")
}
OUTPUT_DIR = "plots"

# Constants
TICKS_PER_DAY = 82 # 150 ships
# Ticks per day might differ? 
# run_analysis detected:
# 150 Ships: 328 steps -> 82 ticks/day
# 50 Ships: 262 steps -> ~65 ticks/day?
# Let's re-detect ticks per day based on max step count assuming 4 days.

def haversine_nm(lat1, lon1, lat2, lon2):
    R = 3440.065 # Radius of Earth in NM
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = math.sin(dlat / 2)**2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon / 2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return R * c

def analyze_file(name, filepath):
    if not os.path.exists(filepath):
        print(f"File not found: {filepath}")
        return

    # Load Tracks
    tracks = {}
    max_step_global = 0
    with open(filepath, 'r') as f:
        reader = csv.DictReader(f)
        for row in reader:
            ship_id = row['Ship_ID']
            step = int(row['Step_Index'])
            lat = float(row['Latitude'])
            lon = float(row['Longitude'])
            
            if step > max_step_global: max_step_global = step
            
            if ship_id not in tracks:
                tracks[ship_id] = []
            tracks[ship_id].append((step, lat, lon))
            
    # Estimate Ticks/Day
    if max_step_global == 0: max_step_global = 1
    ticks_per_day = max(1, int(max_step_global / 4))
    hours_per_step = 24.0 / ticks_per_day
    print(f"[{name}] Max Step: {max_step_global}, Est Ticks/Day: {ticks_per_day}, Hours/Step: {hours_per_step:.4f}")

    ship_speeds = []
    
    for ship_id, points in tracks.items():
        points.sort(key=lambda x: x[0])
        
        total_dist = 0
        total_time = 0
        
        for i in range(1, len(points)):
            s1, lat1, lon1 = points[i-1]
            s2, lat2, lon2 = points[i]
            
            steps = s2 - s1
            if steps == 0: continue
            
            dist = haversine_nm(lat1, lon1, lat2, lon2)
            time = steps * hours_per_step
            
            total_dist += dist
            total_time += time
            
        if total_time > 0:
            avg_speed = total_dist / total_time
            ship_speeds.append(avg_speed)

    # Stats
    mean_speed = np.mean(ship_speeds)
    median_speed = np.median(ship_speeds)
    min_speed = np.min(ship_speeds)
    max_speed = np.max(ship_speeds)
    
    print(f"[{name}] Analyzed {len(ship_speeds)} ships.")
    print(f"  Mean Speed: {mean_speed:.2f} kts")
    print(f"  Median Speed: {median_speed:.2f} kts")
    print(f"  Min Speed: {min_speed:.2f} kts")
    print(f"  Max Speed: {max_speed:.2f} kts")
    
    # Plot Histogram
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    plt.figure(figsize=(10, 6))
    plt.hist(ship_speeds, bins=20, color='skyblue', edgecolor='black')
    plt.axvline(mean_speed, color='red', linestyle='dashed', linewidth=1, label=f'Mean: {mean_speed:.2f} kts')
    plt.title(f"{name} Fleet - Average Speed Distribution")
    plt.xlabel("Speed (knots)")
    plt.ylabel("Number of Ships")
    plt.legend()
    plt.grid(True, alpha=0.3)
    
    out_path = os.path.join(OUTPUT_DIR, f"{name}_Speed_Histogram.png")
    plt.savefig(out_path)
    print(f"  Saved histogram to {out_path}")
    plt.close()

def main():
    for name, path in FILES.items():
        analyze_file(name, path)

if __name__ == "__main__":
    main()
