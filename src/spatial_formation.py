
import os
import math
import random
import sys
from collections import defaultdict

# Helper for K-Means
def latlon_to_nm(lat, lon, ref_lat=13.5, ref_lon=144.0):
    """Converts Lat/Lon to X/Y (NM) relative to reference (Guam)."""
    y_nm = (lat - ref_lat) * 60.0
    avg_lat_rad = math.radians(ref_lat)
    x_nm = (lon - ref_lon) * 60.0 * math.cos(avg_lat_rad)
    return x_nm, y_nm

TRACKS_CACHE = {}

def load_ship_routes(num_ships):
    """
    Loads ship tracks for '50' or '150' ships.
    Returns {step_index: [(x, y), ...]}
    """
    global TRACKS_CACHE
    if num_ships in TRACKS_CACHE: return TRACKS_CACHE[num_ships]
    
    filename = f"{num_ships}_ship_routes.csv"
    # Assuming run from src/scenarios or root, try to find Base Documents
    # We'll look relative to the current script or hardcoded specific paths
    base_paths = [
        os.path.join(os.getcwd(), "Base Documents"),
        os.path.join(os.path.dirname(__file__), "..", "..", "Base Documents"), # From src
        os.path.join(os.getcwd(), "..", "..", "Base Documents") # From src/scenarios
    ]
    
    csv_path = None
    for p in base_paths:
        try_path = os.path.join(p, filename)
        if os.path.exists(try_path):
            csv_path = try_path
            break
            
    if not csv_path:
        print(f"ERROR: Could not find {filename} in {base_paths}")
        return {}

    print(f"Loading ship tracks from {csv_path}...")
    tracks = {}
    try:
        with open(csv_path, 'r') as f:
            header = f.readline()
            for line in f:
                parts = line.strip().split(',')
                if len(parts) < 4: continue
                try:
                    lat = float(parts[1])
                    lon = float(parts[2])
                    step = int(parts[3])
                    x, y = latlon_to_nm(lat, lon)
                    if step not in tracks: tracks[step] = []
                    tracks[step].append((x, y))
                except ValueError: continue
        
        TRACKS_CACHE[num_ships] = tracks
        print(f"Loaded {len(tracks)} steps for {num_ships} ships.")
        return tracks
    except Exception as e:
        print(f"Error loading CSV: {e}")
        return {}

def apply_daily_positions(fleet, day, num_ships):
    """
    Updates transport positions based on a random time step from the CSV tracks.
    """
    tracks = load_ship_routes(num_ships)
    if not tracks:
        print("Warning: No tracks loaded, skipping spatial update.")
        return

    steps = list(tracks.keys())
    if not steps: return
    
    random_step = random.choice(steps)
    positions = tracks[random_step]
    
    transports = [s for s in fleet.ships if "Transport" in s.ship_type]
    
    for i, t_ship in enumerate(transports):
        if i < len(positions):
            t_ship.x = positions[i][0]
            t_ship.y = positions[i][1]
        else:
            # Fallback
            t_ship.x = random.uniform(-50, 50)
            t_ship.y = random.uniform(-50, 50)

def perform_kmeans_clustering(fleet, k_val):
    """
    Clusters transports into K groups and places DDGs at centroids.
    """
    transports = [s for s in fleet.ships if "Transport" in s.ship_type]
    if not transports: return

    # 1. Get Transport Positions
    points = [(t.x, t.y) for t in transports]
    
    # 2. Initialize Centroids (Random Points)
    if len(points) < k_val:
        centroids = points + [points[0]] * (k_val - len(points))
    else:
        centroids = random.sample(points, k_val)
        
    # 3. K-Means Iteration (Simple 5 iterations)
    for _ in range(5):
        clusters = [[] for _ in range(k_val)]
        for p in points:
            # Find nearest centroid based on distance squared
            distances = [(p[0]-c[0])**2 + (p[1]-c[1])**2 for c in centroids]
            nearest_idx = distances.index(min(distances))
            clusters[nearest_idx].append(p)
            
        # Update Centroids
        new_centroids = []
        for cluster in clusters:
            if cluster:
                avg_x = sum([p[0] for p in cluster]) / len(cluster)
                avg_y = sum([p[1] for p in cluster]) / len(cluster)
                new_centroids.append((avg_x, avg_y))
            else:
                # Re-init empty cluster
                new_centroids.append(random.choice(points))
        centroids = new_centroids

    # 4. Assign DDGs to Centroids
    ddgs = [s for s in fleet.ships if "DDG" in s.ship_type]
    # If we have more DDGs than K, multiple DDGs might share a centroid (or we just use K DDGs)
    # The requirement is usually 1 DDG per cluster or distributed evenly.
    # In SCN scenarios, we have explicit DDG objects.
    
    # We will distribute DDGs evenly among centroids
    for i, ddg in enumerate(ddgs):
        centroid_idx = i % k_val
        cx, cy = centroids[centroid_idx]
        ddg.x = cx
        ddg.y = cy
