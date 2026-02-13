
import sys
import os
import random
import time

# Add paths
sys.path.append("src")
sys.path.append("ASW defense analysis")
sys.path.append("Air defense analysis")

from src.fleets import Fleet, Ship
from src.engagement_engine import EngagementEngine
from src.ground_truth import InterceptCalculator
from src.generate_threats import (
    generate_missile_attack_payload, generate_bomber_attack_payload,
    check_ship_under_sub_attack, missile_probs, bomber_probs, RedSubmarine
)
from logistics_detection_lookup import get_detection_chance
from air_defense_lookup import get_air_defense_rate

# Dummy Logger
class DummyLogger:
    def __init__(self):
        self.daily_attacks = {} 
    def log_attack(self, *args): pass
    def log_engagement(self, *args, **kwargs): pass

# Simulation Logic
def run_scenario_analysis(scenario_type, num_runs=20):
    print(f"\nRunning {num_runs} simulations for {scenario_type}...")
    
    survivors_by_type = {
        "Transport_Large": 0,
        "DDG": 0,
        "LCS": 0,
        "Decoy_Ship": 0
    }
    
    # Track starting counts to calculate ratios
    starting_counts = {k: 0 for k in survivors_by_type}

    for run_id in range(num_runs):
        # 1. Setup Fleets
        fleets = []
        num_fleets = 10 # "mod" scenarios simulate 10 independent fleets
        
        for f_idx in range(num_fleets):
            f = Fleet(f"Convoy_{f_idx}")
            # Base composition
            f.add_ship(Ship(f"DDG_{f_idx}_1", "DDG"))
            f.add_ship(Ship(f"DDG_{f_idx}_2", "DDG"))
            f.add_ship(Ship(f"LCS_{f_idx}_1", "LCS"))
            for i in range(5): f.add_ship(Ship(f"T_{f_idx}_{i}", "Transport_Large"))
            
            if "SCN2" in scenario_type:
                 f.add_ship(Ship(f"Decoy_{f_idx}_1", "Decoy_Ship"))
                 
            fleets.append(f)
            
        # Record starting counts
        for f in fleets:
            for s in f.ships:
                if s.ship_type in starting_counts:
                    starting_counts[s.ship_type] += 1

        # 2. Setup Engine
        calc = InterceptCalculator()
        logger = DummyLogger()
        
        def check_coverage(target, threat):
            return True # Convoys check coverage is True
            
        engine = EngagementEngine(calc, logger, check_coverage)
        red_subs = [RedSubmarine(f"Sub_{i}") for i in range(5)]
        
        # 3. Time Loop
        for day in range(1, 5):
            # ASW Attrition (8% manual check as in compare_scenarios)
            asw_chance = 0.08
            for sub in list(red_subs):
                if random.random() < asw_chance:
                    red_subs.remove(sub)
                    
            # Attack Loop
            for fleet in fleets:
                alive_ships = fleet.get_alive_ships()
                random.shuffle(alive_ships)
                
                for ship in alive_ships:
                    # Missile
                    low, high = missile_probs.get(day, (0,0))
                    if random.random() < random.uniform(low, high):
                        payload = generate_missile_attack_payload()
                        outcome = engine.resolve_salvo(fleet, [1, [payload]], day, forced_target=ship)
                        if outcome is True: break # Immunity
                    
                    # Sub
                    if check_ship_under_sub_attack(day):
                        detection_prob = get_detection_chance("Convoy", day)
                        if detection_prob == 0.0: detection_prob = 0.08
                        
                        if random.random() >= detection_prob:
                            # Attack
                            payload = ["Identify_Transport", ["YU-4", "YU-4"]]
                            engine.resolve_salvo(fleet, [1, [payload]], day, forced_target=ship)
                            
                    # Bomber
                    low, high = bomber_probs.get(day, (0,0))
                    if random.random() < random.uniform(low, high):
                         payload = generate_bomber_attack_payload(5)
                         outcome = engine.resolve_salvo(fleet, [1, [payload]], day, forced_target=ship)
                         if outcome is True: break
                         
        # 4. Count Survivors
        for f in fleets:
            for s in f.ships:
                if not s.is_sunk and s.ship_type in survivors_by_type:
                    survivors_by_type[s.ship_type] += 1

    # Print Results
    print(f"--- Results for {scenario_type} ---")
    print(f"{'Type':<15} | {'Start':<10} | {'Survive(Avg)':<15} | {'Ratio':<10}")
    print("-" * 55)
    
    total_escort_start = 0
    total_escort_surv = 0
    
    for k in ["DDG", "LCS"]:
        start = starting_counts[k] / num_runs
        surv = survivors_by_type[k] / num_runs
        ratio = (surv / start * 100) if start > 0 else 0
        print(f"{k:<15} | {start:<10.1f} | {surv:<15.1f} | {ratio:<10.1f}%")
        
        total_escort_start += start
        total_escort_surv += surv
        
    # Transports
    start = starting_counts["Transport_Large"] / num_runs
    surv = survivors_by_type["Transport_Large"] / num_runs
    ratio = (surv / start * 100) if start > 0 else 0
    print(f"{'Transport':<15} | {start:<10.1f} | {surv:<15.1f} | {ratio:<10.1f}%")
    
    # Decoys
    if "SCN2" in scenario_type:
        start = starting_counts["Decoy_Ship"] / num_runs
        surv = survivors_by_type["Decoy_Ship"] / num_runs
        ratio = (surv / start * 100) if start > 0 else 0
        print(f"{'Decoy':<15} | {start:<10.1f} | {surv:<15.1f} | {ratio:<10.1f}%")

    # Aggregate Escort Ratio
    esc_ratio = (total_escort_surv / total_escort_start * 100) if total_escort_start > 0 else 0
    print("-" * 55)
    print(f"{'ALL ESCORTS':<15} | {total_escort_start:<10.1f} | {total_escort_surv:<15.1f} | {esc_ratio:<10.1f}%")
    
if __name__ == "__main__":
    run_scenario_analysis("SCN1_mod")
    run_scenario_analysis("SCN2_mod")
