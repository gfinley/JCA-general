import json
import matplotlib.pyplot as plt
import os
import numpy as np

OUTPUT_DIR = "plots"
JSON_PATH = os.path.join(OUTPUT_DIR, "asw_group_summary.json")

def main():
    if not os.path.exists(JSON_PATH):
        print(f"File not found: {JSON_PATH}")
        return

    with open(JSON_PATH, 'r') as f:
        data = json.load(f)

    # Scenarios to plot scaling for
    scenarios = ["50_Ships", "150_Ships"]
    
    # 1. Plot Area vs Groups
    plt.figure(figsize=(10, 6))
    
    for scn in scenarios:
        if scn not in data: continue
        
        group_counts = []
        avg_areas = []
        theo_areas = []
        
        # Extract data
        # Structure: "1_Groups": [Day1, Day2...]
        # We need to sort by group count
        groups_keys = sorted([k for k in data[scn].keys() if "_Groups" in k], key=lambda x: int(x.split('_')[0]))
        
        for k in groups_keys:
            count = int(k.split('_')[0])
            stats = data[scn][k]
            
            # Average over 4 days
            spatial_area = np.mean([d['Blue_Search_Area_NM2'] for d in stats])
            theo_area = np.mean([d['Blue_Search_Area_Theoretical_NM2'] for d in stats])
            
            group_counts.append(count)
            avg_areas.append(spatial_area)
            if len(theo_areas) < len(group_counts): # specific to group count
                 theo_areas.append(theo_area)
        
        plt.plot(group_counts, avg_areas, marker='o', label=f"{scn} (Spatial)")
        # Plot theoretical once (it's the same for both scenarios effectively, just scaled by groups)
        if scn == "50_Ships":
             plt.plot(group_counts, theo_areas, linestyle='--', color='gray', label="Theoretical (No Overlap)")

    plt.title("ASW Blue Search Area vs Number of Groups")
    plt.xlabel("Number of ASW Groups")
    plt.ylabel("Avg Blue Search Area (nm^2)")
    plt.grid(True)
    plt.legend()
    plt.savefig(os.path.join(OUTPUT_DIR, "ASW_Area_Scaling.png"))
    print("Generated ASW_Area_Scaling.png")
    
    # 2. Plot Pd vs Groups
    plt.figure(figsize=(10, 6))
    
    for scn in scenarios:
        if scn not in data: continue
        
        group_counts = []
        avg_pds = []
        avg_pds_swept = [] # Initialize here
        
        groups_keys = sorted([k for k in data[scn].keys() if "_Groups" in k], key=lambda x: int(x.split('_')[0]))
        
        for k in groups_keys:
            count = int(k.split('_')[0])
            stats = data[scn][k]
            pd_spatial = np.mean([d['Pd_Spatial'] for d in stats])
            pd_swept = np.mean([d.get('Pd_Swept', 0) for d in stats])
            
            group_counts.append(count)
            avg_pds.append(pd_spatial)
            avg_pds_swept.append(pd_swept)
            
        plt.plot(group_counts, avg_pds, marker='s', label=f"{scn} (Spatial Snapshot)")
        plt.plot(group_counts, avg_pds_swept, marker='^', linestyle='--', label=f"{scn} (Swept 24h)")

    plt.title("Probability of Detection vs Number of Groups")
    plt.xlabel("Number of ASW Groups")
    plt.ylabel("Avg Pd")
    plt.grid(True)
    plt.legend()
    plt.savefig(os.path.join(OUTPUT_DIR, "ASW_Pd_Scaling.png"))
    print("Generated ASW_Pd_Scaling.png")

    # 3. Plot Red Threat Area Exposure (Daily)
    plt.figure(figsize=(10, 6))
    
    # Compare Convoy, 50, 150 (Use 1 Group data as baseline for Threat Area - it shouldn't change with groups)
    scenarios_all = ["Convoy", "50_Ships", "150_Ships"]
    
    for scn in scenarios_all:
        if scn not in data: continue
        
        # Get "1_Groups" data for baseline threat
        if "1_Groups" not in data[scn]: continue
        stats = data[scn]["1_Groups"]
        
        days = [d['Day'] for d in stats]
        threat_areas = [d['Red_Threat_Area_NM2'] for d in stats]
        
        plt.plot(days, threat_areas, marker='o', label=scn)
        
    plt.title("Daily Total Exposed ASW Area (Red Threat)")
    plt.xlabel("Day")
    plt.ylabel("Red Threat Area (nm^2)")
    plt.xticks([1, 2, 3, 4])
    plt.grid(True)
    plt.legend()
    plt.savefig(os.path.join(OUTPUT_DIR, "ASW_Red_Threat_Exposure.png"))
    print("Generated ASW_Red_Threat_Exposure.png")

    # 4. Plot Daily Total ASW Area (Swept) vs Day
    # One line per Group Count (1-5)
    # We can pick one scenario (e.g. 150 Ships) as the swept area is theoretical/group based and roughly invariant of target
    target_scn = "150_Ships"
    if target_scn in data:
        plt.figure(figsize=(10, 6))
        
        groups_keys = sorted([k for k in data[target_scn].keys() if "_Groups" in k], key=lambda x: int(x.split('_')[0]))
        
        for k in groups_keys:
            count = int(k.split('_')[0])
            stats = data[target_scn][k]
            days = [d['Day'] for d in stats]
            swept_areas = [d.get('Swept_Area_NM2', 0) for d in stats]
            
            plt.plot(days, swept_areas, marker='o', label=f"{count} Groups")
            
        plt.title(f"Daily Total ASW Swept Area (Theoretical)")
        plt.xlabel("Day")
        plt.ylabel("Swept Area (nm^2)")
        plt.xticks([1, 2, 3, 4])
        plt.grid(True)
        plt.legend()
        plt.savefig(os.path.join(OUTPUT_DIR, "ASW_Daily_Swept_Area.png"))
        print("Generated ASW_Daily_Swept_Area.png")

if __name__ == "__main__":
    main()
