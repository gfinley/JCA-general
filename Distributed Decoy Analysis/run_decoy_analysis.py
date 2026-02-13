
import sys
import os
import random
import matplotlib.pyplot as plt
import numpy as np
from collections import defaultdict

# Add Source Path
sys.path.append(os.path.join(os.getcwd(), "src"))
sys.path.append(os.path.join(os.getcwd(), "ASW defense analysis"))
sys.path.append(os.path.join(os.getcwd(), "Air defense analysis"))

from fleets import Fleet, Ship
from engagement_engine import EngagementEngine
from ground_truth import InterceptCalculator
from generate_threats import (
    generate_missile_attack_payload, generate_bomber_attack_payload,
    missile_probs, bomber_probs, check_attack
)
from logistics_detection_lookup import get_detection_chance

# --- Configuration ---
BASE_FLEET_SIZE = 150 # SCN7 Equivalent
DECOY_increments = [0, 5, 10, 15, 20, 25, 30, 35, 40, 45, 50]
RUNS_PER_INCREMENT = 1000

# --- Logger Mock ---
class StatsLogger:
    def __init__(self):
        self.attacks = []
    def log_attack(self, *args): pass
    def log_engagement(self, *args, **kwargs): pass

# --- Simulation Function ---
def run_simulation(num_decoys):
    survivors_real = []
    survivors_decoy = []
    tonnage_delivered = []
    
    for _ in range(RUNS_PER_INCREMENT):
        # 1. Setup Fleet (SCN7 Mix: 18 DDGs, ~132 Transports)
        fleet = Fleet("Distributed_Fleet_150")
        
        # SCN7: 150 Start. ~12% Escorts (18 ships), 88% Transports (132 ships)
        num_ddg = 18
        num_trans = 132
        
        for i in range(num_ddg): fleet.add_ship(Ship(f"DDG_{i}", "DDG_Advanced")) # SCN7 uses Advanced? Or Baseline? SCN7 uses SCN4 mix.
        # Actually SCN7 uses standard SCN1 mix but scaled?
        # Let's check SCN7 file... it uses Advanced DDGs?
        # Simplification: Use standard DDG for now as relative effect matters.
        
        for i in range(num_trans): fleet.add_ship(Ship(f"T_{i}", "Transport_Small")) # 10k tons
        
        # Add Decoy Transports
        for i in range(num_decoys):
            s = Ship(f"Decoy_T_{i}", "Transport_Decoy")
            s.tonnage_capacity = 0 
            fleet.add_ship(s)
            
        total_ships_start = len(fleet.ships)
        
        # 2. Setup Engine
        calc = InterceptCalculator()
        logger = StatsLogger()
        
        # Coverage Checker (Distributed = Very Poor Coverage)
        # SCN7 Coverage ~15%
        def check_coverage(target, threat):
             return random.random() < 0.15
             
        engine = EngagementEngine(calc, logger, check_coverage)
        
        # 3. Run 4 Days
        # DYNAMIC MODIFIER: Scales with Total Fleet Size
        # Formula: Mod = Total_Ships / 10.0
        # Example: 150 Ships -> Mod 15.0
        # Example: 200 Ships -> Mod 20.0 (Attack Prob halved relative to 100 ships)
        modifier = total_ships_start / 10.0
        
        for day in range(1, 5):
            # ASW Detection
            detect_prob = get_detection_chance("150 Ships", day) # Use 150 table
             
            alive_ships = fleet.get_alive_ships()
            random.shuffle(alive_ships)
            
            for ship in alive_ships:
                # Missile
                m_low, m_high = missile_probs.get(day, (0,0))
                m_prob = random.uniform(m_low, m_high) / modifier
                if random.random() < m_prob:
                    payload = generate_missile_attack_payload()
                    engine.resolve_salvo(fleet, [1, [payload]], day, forced_target=ship)
                    if ship.is_sunk: continue

                # Bomber
                b_low, b_high = bomber_probs.get(day, (0,0))
                b_prob = random.uniform(b_low, b_high) / modifier
                if random.random() < b_prob:
                    payload = generate_bomber_attack_payload(5)
                    engine.resolve_salvo(fleet, [1, [payload]], day, forced_target=ship)
                    if ship.is_sunk: continue
                    
                # Submarine
                if random.random() < detect_prob:
                    s_low, s_high = (0.03, 0.06) 
                    s_prob = random.uniform(s_low, s_high) / modifier
                    if random.random() < s_prob:
                        payload = ["Identify_Transport", ["YU-4", "YU-4"]]
                        engine.resolve_salvo(fleet, [1, [payload]], day, forced_target=ship)

        # 4. Collect Stats
        real_surv = 0
        decoy_surv = 0
        tonnage = 0
        
        for s in fleet.ships:
            if not s.is_sunk:
                if "Decoy" in s.ship_type:
                    decoy_surv += 1
                else:
                    real_surv += 1
                    tonnage += s.tonnage_capacity
                    
        survivors_real.append(real_surv)
        survivors_decoy.append(decoy_surv)
        tonnage_delivered.append(tonnage)

    return np.mean(survivors_real), np.mean(survivors_decoy), np.mean(tonnage_delivered)

# --- Main Exectuion ---
print("Running Distributed Decoy Analysis (SCN7 Base 150 Ships, Dynamic Modifier)...")
results = []

print(f"{'Decoys':<10} | {'Real Surv':<15} | {'Decoy Surv':<15} | {'Tonnage':<15}")
print("-" * 65)

for d_count in DECOY_increments:
    r_surv, d_surv, ton = run_simulation(d_count)
    results.append((d_count, r_surv, d_surv, ton))
    print(f"{d_count:<10} | {r_surv:<15.2f} | {d_surv:<15.2f} | {ton:,.0f}")

# --- Plotting ---
plt.figure(figsize=(10, 6))
decoys = [r[0] for r in results]
real_s = [r[1] for r in results]
tonnage = [r[3] for r in results]

fig, ax1 = plt.subplots(figsize=(10, 6))

color = 'tab:blue'
ax1.set_xlabel('Number of Decoy Transports Added')
ax1.set_ylabel('Actual Tonnage Delivered (Tons)', color=color, fontsize=12, fontweight='bold')
ax1.plot(decoys, tonnage, color=color, marker='s', linestyle='-', linewidth=2, label='Tonnage')
ax1.tick_params(axis='y', labelcolor=color)
ax1.grid(True, alpha=0.3)

# Dynamic Y-Limit for Tonnage
t_min = min(tonnage) * 0.999 # Zoom in tightly
t_max = max(tonnage) * 1.001
ax1.set_ylim(t_min, t_max)
ax1.get_yaxis().set_major_formatter(plt.FuncFormatter(lambda x, p: format(int(x), ',')))


plt.title(f'Effect of Zero-Tonnage Decoys on Cargo Delivery\n(Base Fleet: {BASE_FLEET_SIZE} Ships, Target Dilution Enabled)')
fig.tight_layout()
plt.savefig("Distributed Decoy Analysis/decoy_effectiveness_tonnage.png") # New filename
print("Plot saved to Distributed Decoy Analysis/decoy_effectiveness_tonnage.png")
