
import sys
import os
import random
import math
import matplotlib.pyplot as plt
import numpy as np

# Add Source Paths
sys.path.append(os.path.join(os.getcwd(), "src"))
sys.path.append(os.path.join(os.getcwd(), "ASW defense analysis"))
sys.path.append(os.path.join(os.getcwd(), "Air defense analysis"))

from fleets import Fleet, Ship
from engagement_engine import EngagementEngine
from ground_truth import InterceptCalculator
from generate_threats import (
    generate_missile_attack_payload, generate_bomber_attack_payload,
    missile_probs, bomber_probs
)
from logistics_detection_lookup import get_detection_chance 

# --- Configuration ---
K_VALUES = list(range(1, 21)) 
RUNS_PER_K = 1000 
THEATER_SIZE = 1000 # nm
SCN_TYPE = "150_Ships"

# --- Helper: Simple K-Means ---
def assign_ddg_positions(fleet, k, num_ddgs):
    # Extract Transport Locations
    transports = [(s.x, s.y) for s in fleet.ships if "Transport" in s.ship_type]
    if not transports: return
    
    # Initialize Centroids (Random Transports)
    centroids = random.sample(transports, min(k, len(transports)))
    
    # Run K-Means (5 iterations is enough for rough convergence)
    for _ in range(5):
        clusters = [[] for _ in range(k)]
        for tx, ty in transports:
            # Find nearest
            dists = [(math.hypot(tx-cx, ty-cy), i) for i, (cx, cy) in enumerate(centroids)]
            nearest_idx = min(dists, key=lambda x: x[0])[1]
            clusters[nearest_idx].append((tx, ty))
        
        # Recompute Centroids
        new_centroids = []
        for i in range(k):
            if clusters[i]:
                avg_x = sum(p[0] for p in clusters[i]) / len(clusters[i])
                avg_y = sum(p[1] for p in clusters[i]) / len(clusters[i])
                new_centroids.append((avg_x, avg_y))
            else:
                # Re-init empty cluster
                new_centroids.append(random.choice(transports))
        centroids = new_centroids
        
    # Assign DDGs to Centroids
    ddgs = [s for s in fleet.ships if "DDG" in s.ship_type]
    
    # Round Robin assignment to clusters
    for i, ddg in enumerate(ddgs):
        cluster_idx = i % k
        cx, cy = centroids[cluster_idx]
        ddg.x = cx
        ddg.y = cy

# --- Logger Mock with Tracking ---
class StatsLogger:
    def __init__(self): 
        self.kills = {"ASCM": 0, "ASBM": 0, "Sub": 0}
        
    def log_attack(self, *args): pass
    
    def log_engagement(self, day, layer, threat_type, source, weapon, result, details=""):
        # Check for Kill Event
        if result == "HIT_SHIP" and "Target Sunk: True" in str(details):
            if "DF-21" in threat_type or "DF-26" in threat_type or "ASBM" in threat_type:
                self.kills["ASBM"] += 1
            elif "YU-4" in threat_type or "Torpedo" in threat_type:
                 self.kills["Sub"] += 1
            else:
                self.kills["ASCM"] += 1

# --- Data Loading & Helpers ---
TRACKS_CACHE = None

def latlon_to_nm(lat, lon, ref_lat=13.5, ref_lon=144.0):
    """Converts Lat/Lon to X/Y (NM) relative to reference (Guam)."""
    # 1 deg Lat = 60 nm
    y_nm = (lat - ref_lat) * 60.0
    # 1 deg Lon = 60 * cos(avg_lat) nm
    avg_lat_rad = math.radians(ref_lat)
    x_nm = (lon - ref_lon) * 60.0 * math.cos(avg_lat_rad)
    return x_nm, y_nm

def load_ship_routes(csv_path):
    """Parses CSV into {step_index: [(x, y), ...]}"""
    global TRACKS_CACHE
    if TRACKS_CACHE is not None: return TRACKS_CACHE
    
    print(f"Loading ship tracks from {csv_path}...")
    tracks = {}
    
    try:
        with open(csv_path, 'r') as f:
            header = f.readline() # Skip header
            for line in f:
                parts = line.strip().split(',')
                if len(parts) < 4: continue
                
                # Format: Ship_ID, Lat, Lon, Step_Index
                # ship_id = parts[0]
                try:
                    lat = float(parts[1])
                    lon = float(parts[2])
                    step = int(parts[3])
                    
                    x, y = latlon_to_nm(lat, lon)
                    
                    if step not in tracks: tracks[step] = []
                    tracks[step].append((x, y))
                except ValueError: continue
                
        print(f"Loaded {len(tracks)} time steps.")
        TRACKS_CACHE = tracks
        return tracks
    except FileNotFoundError:
        print(f"ERROR: Could not find {csv_path}")
        return {}

# --- Simulation Function ---
def run_simulation(k_val, tracks_data):
    survivors = []
    tonnage = []
    losses_ascm = []
    losses_asbm = []
    
    # Get valid steps
    valid_steps = list(tracks_data.keys())
    if not valid_steps: return 0, 0, 0, 0
    
    for _ in range(RUNS_PER_K):
        # 1. Setup Fleet (150 Transports + K DDGs)
        fleet = Fleet(f"Fleet_K{k_val}")
        num_ddgs = k_val
        
        # Add Ships (Positions set daily)
        for i in range(num_ddgs): fleet.add_ship(Ship(f"DDG_{i}", "DDG_Advanced"))
        for i in range(150): fleet.add_ship(Ship(f"T_{i}", "Transport_Small"))

        # 2. Setup Engine
        calc = InterceptCalculator()
        logger = StatsLogger()
        engine = EngagementEngine(calc, logger, coverage_checker=None) # Native Mode
        
        modifier = 1.5
        
        for day in range(1, 5):
            # --- DAILY POSITIONING FROM CSV ---
            # Pick a random snapshot from the tracks
            random_step = random.choice(valid_steps)
            positions = tracks_data[random_step]
            
            # Apply positions to Transports
            transports = [s for s in fleet.ships if "Transport" in s.ship_type]
            
            # Note: CSV might have more or fewer ships than 150 if data is partial
            # We map available positions to available transports
            for i, t_ship in enumerate(transports):
                if i < len(positions):
                    t_ship.x = positions[i][0]
                    t_ship.y = positions[i][1]
                else:
                    # Fallback if CSV has fewer points: Random near center
                    t_ship.x = random.uniform(-50, 50)
                    t_ship.y = random.uniform(-50, 50)

            # Re-Cluster DDGs (K-Means) to new positions
            assign_ddg_positions(fleet, k_val, num_ddgs)

            # ASW Detection
            detect_prob = get_detection_chance("150 Ships", day) 
             
            alive_ships = fleet.get_alive_ships()
            random.shuffle(alive_ships)
            
            for ship in alive_ships:
                # Missile Attack (ASCM/ASBM)
                m_low, m_high = missile_probs.get(day, (0,0))
                m_prob = random.uniform(m_low, m_high) / modifier
                if random.random() < m_prob:
                    payload = generate_missile_attack_payload() 
                    engine.resolve_salvo(fleet, [1, [payload]], day, forced_target=ship)
                    if ship.is_sunk: continue

                # Bomber Attack
                b_low, b_high = bomber_probs.get(day, (0,0))
                b_prob = random.uniform(b_low, b_high) / modifier
                if random.random() < b_prob:
                    payload = generate_bomber_attack_payload(5) 
                    engine.resolve_salvo(fleet, [1, [payload]], day, forced_target=ship)
                    if ship.is_sunk: continue
                    
                # Submarine Attack
                if random.random() < detect_prob:
                    s_low, s_high = (0.03, 0.06) 
                    s_prob = random.uniform(s_low, s_high) / modifier
                    if random.random() < s_prob:
                        payload = ["Identify_Transport", ["YU-4", "YU-4"]]
                        engine.resolve_salvo(fleet, [1, [payload]], day, forced_target=ship)

        # Collect Stats
        surv_count = len([s for s in fleet.ships if not s.is_sunk])
        surv_ton = sum([s.tonnage_capacity for s in fleet.ships if not s.is_sunk])
        survivors.append(surv_count)
        tonnage.append(surv_ton)
        
        losses_ascm.append(logger.kills["ASCM"] / 4.0)
        losses_asbm.append(logger.kills["ASBM"] / 4.0)

    return np.mean(survivors), np.mean(tonnage), np.mean(losses_ascm), np.mean(losses_asbm)

# --- Main Execution ---
print(f"Running SPATIAL K-Factor Analysis (SCN={SCN_TYPE}, Runs={RUNS_PER_K})...")
print(f"Config: 150 Transports (CSV Tracks) + K DDGs (K=1..20) | Daily Random Step + K-Means")

# Load Tracks Once
csv_file = os.path.join(os.getcwd(), "Base Documents", "150_ship_routes.csv")
tracks_data = load_ship_routes(csv_file)

if not tracks_data:
    print("CRITICAL ERROR: No ship tracks loaded. Exiting.")
    sys.exit(1)

print(f"{'K':<5} | {'Survivors':<15} | {'Tonnage':<15} | {'ASCM Loss/Day':<15} | {'ASBM Loss/Day':<15}")
print("-" * 75)

results_k = []
results_surv = []
results_ton = []
results_loss_ascm = []
results_loss_asbm = []

for k in K_VALUES:
    s_avg, t_avg, l_ascm, l_asbm = run_simulation(k, tracks_data)
    results_k.append(k)
    results_surv.append(s_avg)
    results_ton.append(t_avg)
    results_loss_ascm.append(l_ascm)
    results_loss_asbm.append(l_asbm)
    
    print(f"{k:<5} | {s_avg:<15.2f} | {t_avg:,.0f}       | {l_ascm:<15.2f} | {l_asbm:<15.2f}")

# --- Plotting 1: Tonnage/Survivors ---
fig, ax1 = plt.subplots(figsize=(10, 6))

color = 'tab:green'
ax1.set_xlabel('Number of Clusters (K)')
ax1.set_ylabel('Average Tonnage Delivered', color=color, fontweight='bold')
ax1.plot(results_k, results_ton, color=color, marker='s', linestyle='-', linewidth=2, label='Tonnage')
ax1.tick_params(axis='y', labelcolor=color)
ax1.grid(True, alpha=0.3)
ax1.get_yaxis().set_major_formatter(plt.FuncFormatter(lambda x, p: format(int(x), ',')))

ax2 = ax1.twinx()  
color = 'tab:blue'
ax2.set_ylabel('Survivors (Count)', color=color)  
ax2.plot(results_k, results_surv, color=color, marker='o', linestyle='--', label='Survivors')
ax2.tick_params(axis='y', labelcolor=color)

plt.title(f'Effect of Fleet Clustering (K) on Tonnage\n(150 Ships | Spatial Overlap)')
plt.xticks(K_VALUES)
fig.tight_layout()
plt.savefig("K_Factor_Analysis/tonnage_vs_k_spatial.png")
print("Plot saved to K_Factor_Analysis/tonnage_vs_k_spatial.png")

# --- Plotting 2: Daily Losses by Type ---
plt.figure(figsize=(10, 6))
plt.plot(results_k, results_loss_ascm, marker='^', color='tab:red', linestyle='-', linewidth=2, label='ASCM Losses/Day')
plt.plot(results_k, results_loss_asbm, marker='v', color='tab:orange', linestyle='--', linewidth=2, label='ASBM Losses/Day')

plt.xlabel('Number of Clusters (K)')
plt.ylabel('Average Daily Ship Losses')
plt.title(f'Average Daily Losses by Weapon Type vs K\n(150 Ships | Spatial Overlap)')
plt.legend()
plt.grid(True, alpha=0.3)
plt.xticks(K_VALUES)
plt.tight_layout()
plt.savefig("K_Factor_Analysis/losses_by_type_spatial.png")
print("Plot saved to K_Factor_Analysis/losses_by_type_spatial.png")
