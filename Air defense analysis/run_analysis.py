import json
import os
import numpy as np
import matplotlib.pyplot as plt
import cartopy.crs as ccrs
import cartopy.feature as cfeature
from sklearn.cluster import KMeans
from math import radians, cos, sin, asin, sqrt

# Configuration
import csv

# Configuration
# Ticks per day is dynamic for CSV, default 1440 for JSON
DEFAULT_TICKS_PER_DAY = 1440 
ASBM_RADIUS_NM = 250
ASCM_RADIUS_NM = 20
FILES = {
    # JSON Files (Legacy) - Commented out to prioritize CSVs
    # "50_Ships_JSON": r"..\Base Documents\tracks_50.json",
    # "150_Ships_JSON": r"..\Base Documents\tracks_150.json",
    # CSV Files (lines/routes)
    "Convoy_CSV": r"..\Base Documents\convoy_routes.csv",
    "50_Ships_CSV": r"..\Base Documents\50_ship_routes.csv",
    "150_Ships_CSV": r"..\Base Documents\150_ship_routes.csv"
}
OUTPUT_DIR = "plots"

def haversine(lon1, lat1, lon2, lat2):
    """
    Calculate the great circle distance between two points 
    on the earth (specified in decimal degrees)
    """
    # convert decimal degrees to radians 
    lon1, lat1, lon2, lat2 = map(radians, [lon1, lat1, lon2, lat2])

    # haversine formula 
    dlon = lon2 - lon1 
    dlat = lat2 - lat1 
    a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
    c = 2 * asin(sqrt(a)) 
    r = 3440.065 # Radius of earth in nautical miles
    return c * r

def load_tracks_from_file(filepath):
    """
    Load tracks from JSON or CSV.
    Returns: 
        dict: {ship_id: [[lat, lon], ...]}
        int: estimated_ticks_per_day
    """
    ext = os.path.splitext(filepath)[1].lower()
    
    if ext == '.json':
        with open(filepath, 'r') as f:
            data = json.load(f)
        return data, DEFAULT_TICKS_PER_DAY
        
    elif ext == '.csv':
        tracks = {}
        max_step = 0
        with open(filepath, 'r') as f:
            reader = csv.DictReader(f)
            for row in reader:
                ship_id = row['Ship_ID']
                lat = float(row['Latitude'])
                lon = float(row['Longitude'])
                step = int(row['Step_Index'])
                
                if ship_id not in tracks:
                    tracks[ship_id] = []
                
                # Ensure list is long enough (CSVs usually ordered, but good to be safe)
                # We'll just append for now and sort/fill later? 
                # Actually, simpler: tracks[id] is just a list of points in order.
                # Assuming CSV is sorted by Step_Index for each ship.
                tracks[ship_id].append([lat, lon])
                
                if step > max_step:
                    max_step = step
                    
        # Estimate ticks per day based on 4-day assumption
        # If max_step is small (e.g. 262), assume that covers the full 4 days
        # ticks_per_day = max_step / 4
        # Guard against zero division
        if max_step == 0: max_step = 1
        est_ticks = max(1, int(max_step / 4))
        print(f"  CSV detected. Max step: {max_step}. Estimated steps/day: {est_ticks}")
        return tracks, est_ticks
        
    else:
        raise ValueError(f"Unsupported file extension: {ext}")

def extract_points_by_day(tracks_data, ticks_per_day):
    points_by_day = {1: [], 2: [], 3: [], 4: []}
    
    for ship_id, track in tracks_data.items():
        # track is list of [lat, lon]
        for tick, pos in enumerate(track):
            day = (tick // ticks_per_day) + 1
            if day <= 4:
                points_by_day[day].append(pos)
            else:
                # If we exceed 4 days due to rounding, just put in Day 4?
                # Or ignore. Let's ignore extra to be safe or put in Day 4.
                pass
                
    return points_by_day

def calculate_coverage(points, centroids, radius_nm):
    covered_count = 0
    total_points = len(points)
    
    if total_points == 0:
        return 0.0
        
    for lat, lon in points:
        min_dist = float('inf')
        for c_lat, c_lon in centroids:
            dist = haversine(lon, lat, c_lon, c_lat)
            if dist < min_dist:
                min_dist = dist
        
        if min_dist <= radius_nm:
            covered_count += 1
            
    return covered_count / total_points

def plot_results(dataset_name, day, k, points, centroids, coverage_asbm, coverage_ascm):
    fig = plt.figure(figsize=(10, 8))
    ax = fig.add_subplot(1, 1, 1, projection=ccrs.PlateCarree())
    # Adjusted extent: Pan down (lower lat min) and zoom out (wider range)
    # Previous: [120, 150, 10, 30]
    # New: [115, 155, 5, 35]
    ax.set_extent([115, 155, 5, 35], crs=ccrs.PlateCarree())
    
    ax.add_feature(cfeature.LAND)
    ax.add_feature(cfeature.OCEAN)
    ax.add_feature(cfeature.COASTLINE)
    ax.add_feature(cfeature.BORDERS, linestyle=':')

    # Plot points
    lats, lons = zip(*points)
    ax.scatter(lons, lats, c='blue', s=1, alpha=0.1, transform=ccrs.PlateCarree())
    
    # Plot centroids
    c_lats, c_lons = zip(*centroids)
    ax.scatter(c_lons, c_lats, c='red', s=100, marker='x', transform=ccrs.PlateCarree())
    
    # Draw coverage circles (visual approximation)
    # Note: Tissot's indicatrix suggests circles distort, but for viz this is acceptible
    for c_lat, c_lon in centroids:
        # ASBM
        ax.add_patch(plt.Circle((c_lon, c_lat), ASBM_RADIUS_NM/60, color='red', alpha=0.1, transform=ccrs.PlateCarree()))
        # ASCM
        ax.add_patch(plt.Circle((c_lon, c_lat), ASCM_RADIUS_NM/60, color='orange', alpha=0.3, transform=ccrs.PlateCarree()))

    plt.title(f"{dataset_name} - Day {day} - K={k}\nASBM Cov: {coverage_asbm:.2%} | ASCM Cov: {coverage_ascm:.2%}")
    
    save_dir = os.path.join(OUTPUT_DIR, dataset_name, f"Day_{day}")
    os.makedirs(save_dir, exist_ok=True)
    plt.savefig(os.path.join(save_dir, f"K_{k}.png"))
    plt.close()

def main():
    if not os.path.exists(OUTPUT_DIR):
        os.makedirs(OUTPUT_DIR)

    for name, filepath in FILES.items():
        print(f"Processing {name}...")
        try:
            data, ticks_per_day = load_tracks_from_file(filepath)
        except Exception as e:
            print(f"  Error loading {filepath}: {e}")
            continue
            
        points_by_day = extract_points_by_day(data, ticks_per_day)
        
        coverage_stats_asbm = {day: [] for day in range(1, 5)}
        coverage_stats_ascm = {day: [] for day in range(1, 5)}
        
        # Store centroids for export
        # Structure: centroids_data[day][k] = [[lat, lon], ...]
        centroids_data = {day: {} for day in range(1, 5)}
        
        for day in range(1, 5):
            points = points_by_day[day]
            if not points:
                print(f"  No points for Day {day}")
                continue
                
            X = np.array(points)
            # Need to store results to plot coverage vs K later
            
            # Determine max K based on available points (avoid error if len(points) < 20)
            max_k = min(20, len(points))
            if max_k < 1:
                continue

            print(f"  Day {day}: Running K-Means for K=1..{max_k}")
            for k in range(1, max_k + 1): 
                # Optimization: n_init=3 (vs 10), algorithm='elkan' usually faster for dense
                kmeans = KMeans(n_clusters=k, random_state=42, n_init=3)
                kmeans.fit(X)
                centroids = kmeans.cluster_centers_
                
                # Store centroids
                centroids_data[day][k] = centroids.tolist()
                
                cov_asbm = calculate_coverage(points, centroids, ASBM_RADIUS_NM)
                cov_ascm = calculate_coverage(points, centroids, ASCM_RADIUS_NM)
                
                coverage_stats_asbm[day].append(cov_asbm)
                coverage_stats_ascm[day].append(cov_ascm)
                
                # Generate plot for this K
                # Optimization: Don't plot every single one if user allows, but they asked for it.
                # We'll stick to it.
                plot_results(name, day, k, points, centroids, cov_asbm, cov_ascm)
                
        # EXPORT DATA
        json_path = os.path.join(OUTPUT_DIR, name, "escort_analysis_data.json")
        with open(json_path, 'w') as f:
            json.dump(centroids_data, f, indent=4)
        print(f"  Exported escort data to {json_path}")

        # Plot Summary Coverage vs K for this dataset
        plt.figure(figsize=(12, 6))
        for day in range(1, 5):
            plt.plot(range(1, 21), coverage_stats_asbm[day], marker='o', label=f'Day {day}')
        plt.xlabel('K (Number of Defense Units)')
        plt.ylabel('Effective Coverage Ratio')
        plt.title(f'{name} - ASBM Defense Coverage ({ASBM_RADIUS_NM} nm)')
        plt.legend()
        plt.grid(True)
        plt.savefig(os.path.join(OUTPUT_DIR, name, "ASBM_Coverage_Summary.png"))
        plt.close()

        plt.figure(figsize=(12, 6))
        for day in range(1, 5):
            plt.plot(range(1, 21), coverage_stats_ascm[day], marker='o', label=f'Day {day}')
        plt.xlabel('K (Number of Defense Units)')
        plt.ylabel('Effective Coverage Ratio')
        plt.title(f'{name} - ASCM Defense Coverage ({ASCM_RADIUS_NM} nm)')
        plt.legend()
        plt.grid(True)
        plt.savefig(os.path.join(OUTPUT_DIR, name, "ASCM_Coverage_Summary.png"))
        plt.close()

        # Combined Plot (Equal Weight)
        plt.figure(figsize=(12, 6))
        for day in range(1, 5):
            combined_scores = [(a + b) / 2 for a, b in zip(coverage_stats_asbm[day], coverage_stats_ascm[day])]
            plt.plot(range(1, 21), combined_scores, marker='o', label=f'Day {day}')
        plt.xlabel('K (Number of Defense Units)')
        plt.ylabel('Combined Coverage Score (Equal Weight)')
        plt.title(f'{name} - Combined Defense Coverage (Equal Weight)')
        plt.legend()
        plt.grid(True)
        plt.savefig(os.path.join(OUTPUT_DIR, name, "Combined_Coverage_Summary.png"))
        plt.close()

        # Generate Text Report
        with open(os.path.join(OUTPUT_DIR, name, "Coverage_Report.txt"), "w") as f:
            f.write(f"=== Coverage Analysis Report: {name} ===\n\n")
            for day in range(1, 5):
                f.write(f"--- Day {day} ---\n")
                f.write(f"{'K':<5} | {'ASBM Cov':<15} | {'ASCM Cov':<15} | {'Combined':<15}\n")
                f.write("-" * 60 + "\n")
                asbm = coverage_stats_asbm[day]
                ascm = coverage_stats_ascm[day]
                combined = [(a + b) / 2 for a, b in zip(asbm, ascm)]
                
                for k in range(1, 21):
                    # Lists are 0-indexed, so k=1 is index 0
                    idx = k - 1
                    if idx < len(asbm):
                        f.write(f"{k:<5} | {asbm[idx]:<15.4f} | {ascm[idx]:<15.4f} | {combined[idx]:<15.4f}\n")
                f.write("\n")

if __name__ == "__main__":
    main()
