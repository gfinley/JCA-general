import h3
import json
import csv
import os
import matplotlib.pyplot as plt
import cartopy.crs as ccrs
import cartopy.feature as cfeature
import numpy as np
from math import radians, cos, sin, asin, sqrt, pi

# --- Configuration ---
# Ground Truth Ranges (Nautical Miles)
RANGE_YU4_NM = 4.0
RANGE_YJ82_NM = 20.0
RED_THREAT_RANGE_NM = RANGE_YJ82_NM 

# Sensors
YARDS_TO_NM = 0.000493737
RADIUS_DDG_HULL_NM = 8000 * YARDS_TO_NM   # ~3.95 nm
RADIUS_DDG_CZ_NM = 40000 * YARDS_TO_NM    # ~19.75 nm
DDG_CZ_ANNULUS_PCT = 0.10                 # 10% width
RADIUS_HELO_DIP_NM = 8000 * YARDS_TO_NM   # ~3.95 nm
RADIUS_SSN_ASW_NM = 8000 * YARDS_TO_NM    # ~3.95 nm
AREA_P8_NM2 = 100.0                       # Search area per P-8
RADIUS_P8_NM = sqrt(AREA_P8_NM2 / pi)     # ~5.64 nm

# ASW Group Composition
GROUP_DDGS = 2
GROUP_HELOS_PER_DDG = 1
GROUP_SSNS = 2
GROUP_P8 = 1

# H3 Resolution
H3_RES = 7 

# Paths
BASE_DOCS = r"..\Base Documents"
PLOTS_DIR = r"..\Air defense analysis\plots"
OUTPUT_DIR = "plots"

# Inputs
DATASETS = {
    "Convoy": {
        "ships_csv": os.path.join(BASE_DOCS, "convoy_routes.csv"),
        "escorts_json": os.path.join(PLOTS_DIR, "Convoy_CSV", "escort_analysis_data.json"),
        "group_counts": [1] # Only analyse 1 group for convoy
    },
    "50_Ships": {
        "ships_csv": os.path.join(BASE_DOCS, "50_ship_routes.csv"),
        "escorts_json": os.path.join(PLOTS_DIR, "50_Ships_CSV", "escort_analysis_data.json"),
        "group_counts": [1, 2, 3, 4, 5]
    },
    "150_Ships": {
        "ships_csv": os.path.join(BASE_DOCS, "150_ship_routes.csv"),
        "escorts_json": os.path.join(PLOTS_DIR, "150_Ships_CSV", "escort_analysis_data.json"),
        "group_counts": [1, 2, 3, 4, 5]
    }
}

def nm_to_km(nm):
    return nm * 1.852

def get_hexes_in_buffer(lat, lon, radius_nm, res=H3_RES):
    """Get filled circle of hexes."""
    radius_km = nm_to_km(radius_nm)
    center_hex = h3.latlng_to_cell(lat, lon, res)
    edge_len_km = h3.average_hexagon_edge_length(res)
    k_est = int(radius_km / edge_len_km * 1.5) + 2
    candidates = h3.grid_disk(center_hex, k_est)
    
    selected = set()
    for h in candidates:
        h_lat, h_lon = h3.cell_to_latlng(h)
        dist_km = h3.great_circle_distance((lat, lon), (h_lat, h_lon), unit='km')
        if dist_km <= radius_km:
            selected.add(h)
    return selected

def get_hexes_in_ring(lat, lon, radius_nm, width_pct, res=H3_RES):
    """Get annulus (ring) of hexes."""
    center_km = nm_to_km(radius_nm)
    width_km = center_km * width_pct
    inner_km = center_km - (width_km / 2)
    outer_km = center_km + (width_km / 2)
    
    center_hex = h3.latlng_to_cell(lat, lon, res)
    edge_len_km = h3.average_hexagon_edge_length(res)
    k_max = int(outer_km / edge_len_km * 1.5) + 2
    
    candidates = h3.grid_disk(center_hex, k_max)
    
    selected = set()
    for h in candidates:
        h_lat, h_lon = h3.cell_to_latlng(h)
        dist_km = h3.great_circle_distance((lat, lon), (h_lat, h_lon), unit='km')
        if inner_km <= dist_km <= outer_km:
            selected.add(h)
    return selected

def load_ships(filepath):
    """Load ship tracks {day: [(lat, lon)...]}"""
    points_by_day = {1: [], 2: [], 3: [], 4: []}
    with open(filepath, 'r') as f:
        reader = csv.DictReader(f)
        rows = list(reader)
        if not rows: return points_by_day
        
        max_step = max(int(r['Step_Index']) for r in rows)
        if max_step == 0: max_step = 1
        ticks_per_day = max(1, int(max_step / 4))
        
        for r in rows:
            step = int(r['Step_Index'])
            
            # Optimization: Sample only every 30 minutes (assuming 1 min steps)
            # This reduces point count by 30x, speeding up Red Threat Union significantly.
            # 20nm range at 20kts is covered in 1 hour. 30 min is fine.
            if step % 30 != 0:
                continue
                
            lat = float(r['Latitude'])
            lon = float(r['Longitude'])
            
            day = (step // ticks_per_day) + 1
            if day <= 4:
                points_by_day[day].append((lat, lon))
    return points_by_day

def load_escorts_k(filepath, k):
    """Load centroids for a SPECIFIC K {day: [[lat, lon]...]}"""
    try:
        with open(filepath, 'r') as f:
            data = json.load(f)
    except FileNotFoundError:
        return {}
        
    escorts_by_day = {1: [], 2: [], 3: [], 4: []}
    for d_str, k_data in data.items():
        day = int(d_str)
        if day > 4: continue
        # Look for specific K key
        k_str = str(k)
        if k_str in k_data:
             escorts_by_day[day] = k_data[k_str]
        else:
            # Fallback? If K not found, maybe max K? No, require exact.
            pass
    return escorts_by_day

def calculate_hex_area(res):
    return h3.average_hexagon_area(res) 

def calculate_blue_search_area_theoretical(num_groups):
    """Theoretical Area for N groups"""
    # DDG Area (Hull + CZ)
    area_ddg_hull = pi * (RADIUS_DDG_HULL_NM ** 2)
    r_cz = RADIUS_DDG_CZ_NM
    w_cz = r_cz * DDG_CZ_ANNULUS_PCT
    area_ddg_cz = pi * ((r_cz + w_cz/2)**2 - (r_cz - w_cz/2)**2)
    
    # Helo
    area_helo = pi * (RADIUS_HELO_DIP_NM ** 2)
    
    # SSN
    area_ssn = pi * (RADIUS_SSN_ASW_NM ** 2)
    
    # P-8
    area_p8 = AREA_P8_NM2
    
    # Per Group
    group_area = (GROUP_DDGS * (area_ddg_hull + area_ddg_cz)) + \
                 (GROUP_DDGS * GROUP_HELOS_PER_DDG * area_helo) + \
                 (GROUP_SSNS * area_ssn) + \
                 (GROUP_P8 * area_p8)
                 
    return num_groups * group_area

# --- Swept Area Constants ---
SPEED_KTS = 15.0
HOURS_PER_DAY = 24.0
# Sweep Width = 2 * Radius? 
# Use Active Sonar Radius (4nm) for sweep? 
# User said "DDG Active sonar radius = 8000 yds" (4nm).
# Sweep Width = 8nm?
SWEEP_WIDTH_NM = 2 * (8000 * YARDS_TO_NM) # ~7.9 nm

def calculate_swept_area_theoretical(num_groups):
    """
    Calculate Non-Overlapping Swept Area for N groups.
    Based on 15kts speed for 24h.
    """
    # 1. DDGs (Sweep)
    # Area = Speed * Time * Width * Count
    # Width = 2 * Radius? 
    # Let's assume standard rectangular sweep.
    ddg_daily_sweep = SPEED_KTS * HOURS_PER_DAY * SWEEP_WIDTH_NM
    total_ddg_sweep = GROUP_DDGS * ddg_daily_sweep
    
    # 2. SSNs (Sweep)
    ssn_daily_sweep = SPEED_KTS * HOURS_PER_DAY * SWEEP_WIDTH_NM
    total_ssn_sweep = GROUP_SSNS * ssn_daily_sweep
    
    # 3. Helos (Dips)
    # "radius 8 times" -> 8 * Area of Dip
    area_one_dip = pi * (RADIUS_HELO_DIP_NM ** 2)
    helo_daily_area = 8 * area_one_dip
    total_helo_area = (GROUP_DDGS * GROUP_HELOS_PER_DDG) * helo_daily_area
    
    # 4. P-8 (Flat)
    p8_daily_area = AREA_P8_NM2
    total_p8_area = GROUP_P8 * p8_daily_area
    
    group_area = total_ddg_sweep + total_ssn_sweep + total_helo_area + total_p8_area
    return num_groups * group_area

def run_group_analysis(scn_name, paths, num_groups):
    print(f"Analyzing {scn_name} with {num_groups} Groups (K={num_groups})...")
    ships_by_day = load_ships(paths['ships_csv'])
    escorts_by_day = load_escorts_k(paths['escorts_json'], num_groups)
    
    daily_stats = []
    
    for day in range(1, 5):
        ships = ships_by_day.get(day, [])
        centroids = escorts_by_day.get(day, [])
        
        if not ships: continue
        
        # 1. Red Threat Area
        red_hexes = set()
        for s_lat, s_lon in ships:
            red_hexes.update(get_hexes_in_buffer(s_lat, s_lon, RED_THREAT_RANGE_NM, H3_RES))
            
        # 2. Blue Search Area (Spatial Snapshot)
        blue_hexes = set()
        for c_lat, c_lon in centroids:
            # Place Assets relative to Centroid (Snapshot positions)
            d1_lat, d1_lon = c_lat + 0.05, c_lon
            blue_hexes.update(get_hexes_in_buffer(d1_lat, d1_lon, RADIUS_DDG_HULL_NM, H3_RES))
            blue_hexes.update(get_hexes_in_ring(d1_lat, d1_lon, RADIUS_DDG_CZ_NM, DDG_CZ_ANNULUS_PCT, H3_RES))
            blue_hexes.update(get_hexes_in_buffer(d1_lat + 0.05, d1_lon, RADIUS_HELO_DIP_NM, H3_RES))
            
            d2_lat, d2_lon = c_lat - 0.05, c_lon
            blue_hexes.update(get_hexes_in_buffer(d2_lat, d2_lon, RADIUS_DDG_HULL_NM, H3_RES))
            blue_hexes.update(get_hexes_in_ring(d2_lat, d2_lon, RADIUS_DDG_CZ_NM, DDG_CZ_ANNULUS_PCT, H3_RES))
            blue_hexes.update(get_hexes_in_buffer(d2_lat - 0.05, d2_lon, RADIUS_HELO_DIP_NM, H3_RES))
            
            blue_hexes.update(get_hexes_in_buffer(c_lat, c_lon + 0.05, RADIUS_SSN_ASW_NM, H3_RES))
            blue_hexes.update(get_hexes_in_buffer(c_lat, c_lon - 0.05, RADIUS_SSN_ASW_NM, H3_RES))
            blue_hexes.update(get_hexes_in_buffer(c_lat, c_lon, RADIUS_P8_NM, H3_RES))

        # 3. Stats
        covered_threat_hexes = red_hexes.intersection(blue_hexes)
        hiding_hexes = red_hexes - blue_hexes
        
        hex_area_nm2 = calculate_hex_area(H3_RES) / 3.4299
        area_red_threat = len(red_hexes) * hex_area_nm2
        area_blue_search = len(blue_hexes) * hex_area_nm2
        area_hiding = len(hiding_hexes) * hex_area_nm2
        
        pd_spatial = len(covered_threat_hexes) / len(red_hexes) if len(red_hexes) > 0 else 0
        
        # Theoretical Snapshot Area
        theo_blue_area = calculate_blue_search_area_theoretical(num_groups)
        
        # Swept Area (Dynamic)
        swept_area = calculate_swept_area_theoretical(num_groups)
        pd_swept = swept_area / area_red_threat if area_red_threat > 0 else 0
        if pd_swept > 1.0: pd_swept = 1.0

        daily_stats.append({
            "Day": day,
            "Groups": num_groups,
            "Red_Threat_Area_NM2": area_red_threat,
            "Blue_Search_Area_NM2": area_blue_search,
            "Blue_Search_Area_Theoretical_NM2": theo_blue_area,
            "Swept_Area_NM2": swept_area,
            "Hiding_Area_NM2": area_hiding,
            "Pd_Spatial": pd_spatial,
            "Pd_Swept": pd_swept
        })
        
        if day == 1:
            plot_map(day, scn_name, num_groups, ships, ships_by_day, centroids, red_hexes, blue_hexes)

    return daily_stats

def plot_map(day, scn_name, num_groups, ships, all_ships_by_day, centroids, red_hexes, blue_hexes):
    fig = plt.figure(figsize=(10, 10))
    ax = fig.add_subplot(1, 1, 1, projection=ccrs.PlateCarree())
    ax.add_feature(cfeature.LAND)
    ax.add_feature(cfeature.OCEAN)
    ax.coastlines()
    
    # Plot Full Routes (Background)
    all_lats = []
    all_lons = []
    for d, pts in all_ships_by_day.items():
        if not pts: continue
        lats, lons = zip(*pts)
        all_lats.extend(lats)
        all_lons.extend(lons)
        
    if all_lats:
        ax.scatter(all_lons, all_lats, c='gray', s=1, alpha=0.05, label='Full Routes', transform=ccrs.PlateCarree())
    
    if red_hexes:
        r_lats, r_lons = zip(*[h3.cell_to_latlng(h) for h in red_hexes])
        ax.scatter(r_lons, r_lats, c='red', s=1, alpha=0.1, label='Red Threat', transform=ccrs.PlateCarree())
        
    if blue_hexes:
        b_lats, b_lons = zip(*[h3.cell_to_latlng(h) for h in blue_hexes])
        ax.scatter(b_lons, b_lats, c='blue', s=1, alpha=0.1, label='Blue Search', transform=ccrs.PlateCarree())
        
    if ships:
        s_lats, s_lons = zip(*ships)
        ax.scatter(s_lons, s_lats, c='black', marker='.', s=10, label='Current Pos', transform=ccrs.PlateCarree())
        
    if centroids:
        c_lats, c_lons = zip(*centroids)
        ax.scatter(c_lons, c_lats, c='cyan', marker='x', s=50, label='Group Center', transform=ccrs.PlateCarree())
        
    ax.set_title(f"{scn_name} - {num_groups} Groups - Day {day}")
    # ax.legend() # Legend might be too crowded or block view
    
    if all_lats:
        ax.set_extent([min(all_lons)-2, max(all_lons)+2, min(all_lats)-2, max(all_lats)+2])
        
    os.makedirs(f"{OUTPUT_DIR}/{scn_name}", exist_ok=True)
    plt.savefig(f"{OUTPUT_DIR}/{scn_name}/Day_{day}_G{num_groups}_ASW_Map.png", dpi=150)
    plt.close()

def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    all_stats = {}
    
    for scn, cfgs in DATASETS.items():
        all_stats[scn] = {}
        for ng in cfgs['group_counts']:
            stats = run_group_analysis(scn, cfgs, ng)
            all_stats[scn][f"{ng}_Groups"] = stats
        
    with open(f"{OUTPUT_DIR}/asw_group_summary.json", 'w') as f:
        json.dump(all_stats, f, indent=4)
        
    print("ASW Group Analysis Complete.")

if __name__ == "__main__":
    main()
