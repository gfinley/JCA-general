
import sys
import os
import random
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
from logistics_detection_lookup import get_detection_chance # ASW
from air_defense_lookup import get_air_defense_rate # Air Defense

# --- Configuration ---
K_VALUES = list(range(1, 21)) # 1 to 20
RUNS_PER_K = 200
SCN_TYPE = "150_Ships"

# --- Logger Mock ---
class StatsLogger:
    def __init__(self): pass
    def log_attack(self, *args): pass
    def log_engagement(self, *args, **kwargs): pass

# --- Custom Engine for K-Analysis ---
class MultiShooterEngine(EngagementEngine):
    def __init__(self, calc, logger, coverage_checker, k_factor, num_ddgs):
        super().__init__(calc, logger, coverage_checker)
        self.k_factor = k_factor
        self.num_ddgs = num_ddgs

    def get_eligible_shooters(self, fleet, layer_name, target_ship, max_range, threat_type="ASCM"):
        shooters = []
        if layer_name == "Layer4_Point":
            return [target_ship]
        
        # Check Coverage
        if self.coverage_checker:
             if target_ship.name not in self.salvo_coverage_cache:
                 self.salvo_coverage_cache[target_ship.name] = self.coverage_checker(target_ship, threat_type)
             
             if not self.salvo_coverage_cache[target_ship.name]:
                 return [] # Not Covered

        # If Covered, determine HOW MANY shooters are available based on K
        # Heuristic: DDGs are distributed among K clusters.
        # Defenders per Cluster = Total DDGs / K
        avg_shooters = max(1, int(self.num_ddgs / self.k_factor))
        
        # Get all real candidates (alive ships with ammo)
        candidates = []
        for ship in fleet.get_alive_ships():
            layer_weapons = ship.weapons.get(layer_name, {})
            has_ammo = any(count > 0 for count in layer_weapons.values())
            if has_ammo:
                candidates.append(ship)
        
        if not candidates:
            return []
            
        # Select 'avg_shooters' random candidates to simulate local cluster strength.
        # This overrides the default "limit to 1" behavior.
        count = min(len(candidates), avg_shooters)
        return random.sample(candidates, count)

# --- Simulation Function ---
def run_simulation(k_val):
    survivors = []
    tonnage = []
    
    # Pre-fetch rates for efficiency? No, dynamic lookups are fine.
    
    for _ in range(RUNS_PER_K):
        # 1. Setup Fleet (SCN7 Mix: 18 DDGs, 132 Transports)
        fleet = Fleet(f"Fleet_K{k_val}")
        num_ddg = 18
        num_trans = 132
        
        # SCN7 uses "Standard" DDGs in analysis or Advanced?
        # SCN7 file uses Advanced. I'll use Advanced to mimic SCN7.
        # But 'check_coverage' handles the probability. 
        # The ship object just provides the hard kill capability if covered.
        for i in range(num_ddg): fleet.add_ship(Ship(f"DDG_{i}", "DDG_Advanced"))
        for i in range(num_trans): fleet.add_ship(Ship(f"T_{i}", "Transport_Small")) # 10k tons
        
        total_ships_start = len(fleet.ships)
        
        # 2. Setup Engine
        calc = InterceptCalculator()
        logger = StatsLogger()
        
        # DYNAMIC COVERAGE based on K
        def check_coverage(target, threat):
            # Map threat string to Type
            t_type = "ASCM"
            if "DF-26" in str(threat): t_type = "ASBM"
            elif "ASBM" in str(threat): t_type = "ASBM"
            
            # Lookup Probability
            # Day is passed in resolve_salvo? No, check_coverage signature is (target, threat_obj).
            # We need 'day' context.
            # Hack: engine.day or pass it?
            # EngagementEngine doesn't store day.
            # But we can assume 'day' from the outer loop if we update a global or closure.
            return random.random() < current_day_coverage[t_type] 

        # We need a closure wrapper for day-specific rates
        current_day_coverage = {"ASCM": 0.0, "ASBM": 0.0}
        
        # USE CUSTOM ENGINE
        engine = MultiShooterEngine(calc, logger, check_coverage, k_factor=k_val, num_ddgs=num_ddg)
        
        # Modifier
        # Standard SCN7 = 15.0.
        # But our simplified script lacks the full volume of Main Sim (which kills 40+ ships).
        # We boost intensity by 10x (Mod=1.5) to sensitize the analysis to Defense Coverage.
        modifier = 1.5
        
        for day in range(1, 5):
            # Update Coverage Rates for this Day/K
            # Note: get_air_defense_rate returns 0.0-1.0
            ascm_rate = get_air_defense_rate(SCN_TYPE, day, k_val, "ASCM")
            asbm_rate = get_air_defense_rate(SCN_TYPE, day, k_val, "ASBM")
            current_day_coverage["ASCM"] = ascm_rate
            current_day_coverage["ASBM"] = asbm_rate
            
            # ASW Detection (SCN7 logic)
            # Does K affect ASW?
            # Previous analysis "ASW_Group_Summary" showed ASW coverage drops with dispersion?
            # But 'get_detection_chance' uses "150 Ships" lookup.
            # That lookup assumes "Distributed".
            # If K=1, it is "Convoy".
            # If K=20, it is "Distributed".
            # Should I vary ASW detection too?
            # User asked "for increasing K values". Implies the *Clustering* impact.
            # Air Defense Clustering was the main K-factor analysis.
            # I will stick to Air Defense variation to isolate variables.
            detect_prob = get_detection_chance("150 Ships", day) 
             
            alive_ships = fleet.get_alive_ships()
            random.shuffle(alive_ships)
            
            for ship in alive_ships:
                # Missile (ASBM/ASCM)
                # SCN7 uses only Standard Missiles? Or ASBMs too?
                # generate_threats produces both.
                m_low, m_high = missile_probs.get(day, (0,0))
                m_prob = random.uniform(m_low, m_high) / modifier
                if random.random() < m_prob:
                    payload = generate_missile_attack_payload() # Mix of DF-26/YJ-12
                    engine.resolve_salvo(fleet, [1, [payload]], day, forced_target=ship)
                    if ship.is_sunk: continue

                # Bomber
                b_low, b_high = bomber_probs.get(day, (0,0))
                b_prob = random.uniform(b_low, b_high) / modifier
                if random.random() < b_prob:
                    payload = generate_bomber_attack_payload(5) # ASCM
                    engine.resolve_salvo(fleet, [1, [payload]], day, forced_target=ship)
                    if ship.is_sunk: continue
                    
                # Submarine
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

    return np.mean(survivors), np.mean(tonnage)

# --- Main Execution ---
print(f"Running K-Factor Analysis (SCN={SCN_TYPE}, Runs={RUNS_PER_K})...")
print(f"{'K':<5} | {'Survivors':<15} | {'Tonnage':<15} | {'ASCM Cov (D1)':<15}")
print("-" * 60)

results_k = []
results_surv = []
results_ton = []

for k in K_VALUES:
    # Check rate for logging
    sample_rate = get_air_defense_rate(SCN_TYPE, 1, k, "ASCM")
    
    s_avg, t_avg = run_simulation(k)
    results_k.append(k)
    results_surv.append(s_avg)
    results_ton.append(t_avg)
    
    print(f"{k:<5} | {s_avg:<15.2f} | {t_avg:,.0f}       | {sample_rate:.1%}")

# --- Plotting ---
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

plt.title(f'Effect of Fleet Clustering (K) on Tonnage Delivered\n(150 Ships | Dynamic Air Defense Coverage)')
plt.xticks(K_VALUES) # Show all K ticks
fig.tight_layout()
plt.savefig("K_Factor_Analysis/tonnage_vs_k.png")
print("Plot saved to K_Factor_Analysis/tonnage_vs_k.png")
