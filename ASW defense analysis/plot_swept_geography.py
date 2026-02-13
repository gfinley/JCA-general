import json
import matplotlib.pyplot as plt
import cartopy.crs as ccrs
import cartopy.feature as cfeature
import os
import math
from shapely.geometry import LineString, Point
from shapely.ops import transform
import pyproj
from functools import partial

# Constants
OUTPUT_DIR = "plots/Geo_Swept"
BASE_PLOTS_DIR = r"..\Air defense analysis\plots"

# Theoretical Area
AREA_DAILY_1_GROUP = 12424.0 # nm^2

def calculate_swath_width(dist_nm, area_nm2):
    if dist_nm == 0: return 0
    return area_nm2 / dist_nm

def haversine_nm(lat1, lon1, lat2, lon2):
    R = 3440.065
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = math.sin(dlat / 2)**2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon / 2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return R * c

def create_geodesic_buffer(lats, lons, width_nm):
    width_deg = width_nm / 60.0
    line = LineString(zip(lons, lats))
    return line.buffer(width_deg / 2) 

def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    
    scenarios = ["50_Ships_CSV", "150_Ships_CSV"] 
    
    for scn in scenarios:
        # Construct path to specific JSON
        json_path = os.path.join(BASE_PLOTS_DIR, scn, "escort_analysis_data.json")
        
        if not os.path.exists(json_path):
            print(f"[{scn}] Data file not found: {json_path}")
            continue
            
        print(f"Processing {scn} from {json_path}...")
        
        with open(json_path, 'r') as f:
            data = json.load(f)
            
        # Data structure for export was:
        # { "1": [[lat,lon], ...], "2": ... } where key is K.
        # Wait, run_analysis.py export logic:
        # centroids_export[k] = [ [c[0], c[1]] for c in centroids ]
        # BUT this export was PER DAY?
        # Let's check format. 
        # Actually run_analysis.py usually runs for a single day snapshot or average?
        # NO, run_analysis.py iterates days.
        # centroids_export[day][k] ?
        # Let's assume the JSON structure is:
        # { "Day_1": { "1": [...], "2": [...] }, "Day_2": ... }
        # OR { "1": [Day1_C, Day2_C...], "2": ... } ?
        
        # We need to inspect the JSON structure if possible, or robustly handle it.
        # Let's try to infer.
        
        # If keys are "1", "2", "3"... it might be organized by K?
        # If keys are "Day 1", "Day 2"...
        
        # Let's reorganize data into tracks per K.
        tracks_by_k = {} # K -> list of [lat, lon] ordered by day
        
        # Data structure from inspection:
        # { "1": { "1": [[lat,lon]], "2": [[lat,lon],[lat,lon]] }, "2": ... }
        # Outer Key = Day (String "1", "2", ...)
        # Inner Key = K (String "1", "2", ...)
        # Value = List of [lat, lon]
        
        tracks_by_k = {} # K -> list of [lat, lon] ordered by day
        
        # 1. Identify Day Keys and Sort them
        day_keys = []
        for k in data.keys():
            try:
                d = int(k)
                day_keys.append(d)
            except:
                continue
        day_keys.sort()
        
        print(f"[{scn}] Found Days: {day_keys}")
        
        # 2. Iterate Days and build tracks
        for d in day_keys:
            day_str = str(d)
            day_data = data[day_str]
            
            for k_str, centroids in day_data.items():
                try:
                    k = int(k_str)
                except: continue
                
                if k > 5: continue
                
                if k not in tracks_by_k: 
                    tracks_by_k[k] = [[] for _ in range(k)]
                
                # Sort centroids by Lat (Descending) to attempt to link them consistently
                # This is a heuristic. For K=1 it's trivial.
                # For K>1, if the groups cross paths, this might swap IDs, but the "Swept Area" visual
                # will still look like a continuous front (which is valid).
                current_centers = sorted(centroids, key=lambda x: x[0], reverse=True)
                
                for i in range(k):
                    if i < len(current_centers):
                        tracks_by_k[k][i].append(current_centers[i])

        # Now Plot per K
        for k, tracks in tracks_by_k.items():
            if k > 5: continue
            
            fig = plt.figure(figsize=(12, 12))
            ax = fig.add_subplot(1, 1, 1, projection=ccrs.PlateCarree())
            ax.add_feature(cfeature.LAND)
            ax.add_feature(cfeature.OCEAN)
            ax.coastlines()
            
            colors = ['blue', 'green', 'orange', 'purple', 'brown']
            
            for i in range(k):
                track = tracks[i]
                if len(track) < 2: continue
                
                lats, lons = zip(*track)
                
                dist = 0
                for j in range(1, len(track)):
                    dist += haversine_nm(lats[j-1], lons[j-1], lats[j], lons[j])
                    
                if dist == 0: continue
                
                # Daily Area = 12424.
                # Total Area = 12424 * (Days - 1) ?
                # We have N points (days). N-1 segments.
                # Each segment represents 1 day travel.
                # Width = Area / Segment_Dist.
                
                # Let's plot segment by segment to be accurate
                for j in range(1, len(track)):
                    seg_dist = haversine_nm(lats[j-1], lons[j-1], lats[j], lons[j])
                    if seg_dist == 0: continue
                    
                    width = AREA_DAILY_1_GROUP / seg_dist
                    if width > 100: width = 100
                    
                    poly = create_geodesic_buffer([lats[j-1], lats[j]], [lons[j-1], lons[j]], width)
                    ax.add_geometries([poly], ccrs.PlateCarree(), facecolor=colors[i%len(colors)], alpha=0.3, edgecolor=None)
                
                # Plot Center Line
                ax.plot(lons, lats, 'o--', color=colors[i%len(colors)], transform=ccrs.PlateCarree())

            ax.set_title(f"Swept ASW Coverage - {scn} - {k} Groups\n(Theoretical Width ~12k nm^2/day)")
            ax.set_extent([120, 135, 5, 25])
            
            out_name = f"{scn}_{k}_Groups_Swept.png"
            plt.savefig(os.path.join(OUTPUT_DIR, out_name), dpi=150)
            plt.close()
            print(f"Generated {out_name}")

if __name__ == "__main__":
    main()
