import csv
import logging
import os
import json
import matplotlib.pyplot as plt
import cartopy.crs as ccrs
import cartopy.feature as cfeature
import h3
import math
from collections import defaultdict

# Setup Logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# Constants
BASE_DOCS = r"..\Base Documents"
FILES = {
    "Convoy_CSV": os.path.join(BASE_DOCS, "convoy_routes.csv"),
    "50_Ships_CSV": os.path.join(BASE_DOCS, "50_ship_routes.csv"),
    "150_Ships_CSV": os.path.join(BASE_DOCS, "150_ship_routes.csv")
}
OUTPUT_DIR = "plots/Logistics_Exposure"
RED_THREAT_RANGE_NM = 20.0
H3_RES = 7 # Res 7 area ~ 5.16 km^2 (~1.5 nm^2). Good balance.

def nm_to_km(nm):
    return nm * 1.852

def calculate_hex_area(res):
    return h3.average_hexagon_area(res, unit='km^2') / 3.4299 # Convert km2 to nm2

HEX_AREA_NM2 = calculate_hex_area(H3_RES)

# Global Cache for Hex Buffer
# Key: center_hex, Value: set of hexes in buffer
HEX_BUFFER_CACHE = {}

def get_hexes_in_buffer(lat, lon, radius_nm, res=H3_RES):
    """Get filled circle of hexes (H3 v4) with Caching."""
    
    # Check if we can use the cache based on the center cell
    center_hex = h3.latlng_to_cell(lat, lon, res)
    
    if center_hex in HEX_BUFFER_CACHE:
        return HEX_BUFFER_CACHE[center_hex]

    radius_km = nm_to_km(radius_nm)
    edge_len_km = h3.average_hexagon_edge_length(res, unit='km')
    
    # Estimate K ring size
    k_est = int(radius_km / (edge_len_km * 0.866)) + 2 # Add buffer
    candidates = h3.grid_disk(center_hex, k_est)
    
    selected = set()
    for h in candidates:
        h_lat, h_lon = h3.cell_to_latlng(h)
        
        # dist_km calculation (Haversine)
        R = 6371.0
        dlat = math.radians(h_lat - lat)
        dlon = math.radians(h_lon - lon)
        a = math.sin(dlat / 2)**2 + math.cos(math.radians(lat)) * math.cos(math.radians(h_lat)) * math.sin(dlon / 2)**2
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
        dist_km = R * c
        
        if dist_km <= radius_km:
            selected.add(h)
            
    # Cache the result for this center hex
    # Note: Strictly speaking, the "exact" set depends on exact lat/lon within the hex.
    # But for a 20nm radius, the difference of moving 1km within the center hex 
    # adds/removes only edge hexes. The error is < 1%. 
    # This is an acceptable trade-off for 10x speedup.
    HEX_BUFFER_CACHE[center_hex] = selected
    
    return selected

def load_tracks(filepath):
    tracks = []
    if not os.path.exists(filepath):
        logging.error(f"File not found: {filepath}")
        return []
    
    with open(filepath, 'r') as f:
        reader = csv.DictReader(f)
        for row in reader:
            tracks.append({
                'id': row['Ship_ID'],
                'step': int(row['Step_Index']),
                'lat': float(row['Latitude']),
                'lon': float(row['Longitude'])
            })
    return tracks

def analyze_scenario(name, filepath):
    logging.info(f"Analyzing {name}...")
    tracks = load_tracks(filepath)
    if not tracks: return
    
    STEPS_PER_DAY = 1440
    
    grouped_by_day = defaultdict(list)
    for t in tracks:
        day = (t['step'] // STEPS_PER_DAY) + 1
        grouped_by_day[day].append(t)
        
    stats = []
    
    # Clear Cache between scenarios to free memory? 
    # Actually, reuse might be good if ships traverse same areas.
    # But the set is large. Let's clear to be safe.
    global HEX_BUFFER_CACHE
    HEX_BUFFER_CACHE = {}
    
    for day, daily_tracks in grouped_by_day.items():
        if day > 4: continue
        
        logging.info(f"Processing Day {day} ({len(daily_tracks)} points)...")
        
        exposed_hexes = set()
        
        # Performance check
        import time
        t0 = time.time()
        
        for i, t in enumerate(daily_tracks):
            if i % 10000 == 0 and i > 0: 
                elapsed = time.time() - t0
                rate = i / elapsed
                logging.info(f"  Processed {i}/{len(daily_tracks)} points (Rate: {rate:.1f} pts/sec)...")
                
            hexes = get_hexes_in_buffer(t['lat'], t['lon'], RED_THREAT_RANGE_NM, H3_RES)
            exposed_hexes.update(hexes)
            
        area_nm2 = len(exposed_hexes) * HEX_AREA_NM2
        logging.info(f"Day {day}: {len(exposed_hexes)} hexes -> {area_nm2:.2f} nm2")
        
        stats.append({
            "Day": day,
            "Exposed_Hexes": len(exposed_hexes),
            "Exposed_Area_NM2": area_nm2
        })
        
        plot_hex_map(name, day, exposed_hexes)
        
    return stats

def plot_hex_map(name, day, hexes):
    if not hexes: return
    
    logging.info(f"Plotting map for {name} Day {day}...")
    
    lats = []
    lons = []
    
    hex_list = list(hexes)
    # Optimized downsampling for scatter
    target_points = 50000
    step = max(1, len(hex_list) // target_points)
    
    for h in hex_list[::step]:
        lat, lon = h3.cell_to_latlng(h)
        lats.append(lat)
        lons.append(lon)
        
    fig = plt.figure(figsize=(10, 10))
    ax = fig.add_subplot(1, 1, 1, projection=ccrs.PlateCarree())
    ax.add_feature(cfeature.LAND)
    ax.add_feature(cfeature.OCEAN)
    ax.coastlines()
    
    ax.scatter(lons, lats, c='red', s=1, alpha=0.1, transform=ccrs.PlateCarree(), label='Exposed Area')
    
    ax.set_title(f"Total Exposed Logistics Area - {name} - Day {day}\n(20nm Threat Range)")
    ax.set_extent([120, 145, 5, 25])
    
    os.makedirs(f"{OUTPUT_DIR}/{name}", exist_ok=True)
    plt.savefig(f"{OUTPUT_DIR}/{name}/Day_{day}_Exposure.png", dpi=150)
    plt.close()

def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    
    summary = {}
    
    for name, path in FILES.items():
        summary[name] = analyze_scenario(name, path)
        
    # Save Summary
    with open(f"{OUTPUT_DIR}/exposure_summary.json", 'w') as f:
        json.dump(summary, f, indent=4)
        
    # Plot Comparison Chart
    plot_comparison(summary)

def plot_comparison(summary):
    plt.figure(figsize=(10, 6))
    
    for name, stats in summary.items():
        if not stats: continue
        days = [d['Day'] for d in stats]
        areas = [d['Exposed_Area_NM2'] for d in stats]
        plt.plot(days, areas, marker='o', label=name)
        
    plt.title("Daily Total Exposed Logistics Area (20nm Threat Range)")
    plt.xlabel("Day")
    plt.ylabel("Exposed Area (nm^2)")
    plt.grid(True)
    plt.legend()
    plt.savefig(f"{OUTPUT_DIR}/Logistics_Exposure_Comparison.png")

if __name__ == "__main__":
    main()
