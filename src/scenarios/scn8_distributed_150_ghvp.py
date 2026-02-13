
import random
import sys
import os
import math
from collections import defaultdict

# Add the 'src' directory to the python path
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from fleets import Fleet, Ship
from engagement_engine import EngagementEngine
from simulation_logger import SimulationLogger
from generate_threats import (
    generate_attack_dev, RedSubmarine, process_submarine_activities,
    missile_probs, bomber_probs, submarine_probs, check_attack
)

# Add lookup paths
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'ASW defense analysis')))
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'Air defense analysis')))

try:
    from logistics_detection_lookup import get_detection_chance
    from air_defense_lookup import get_air_defense_rate
except ImportError as e:
    print(f"Warning: Could not import lookup modules: {e}")
    def get_detection_chance(*args): return 0.0
    def get_air_defense_rate(*args): return 1.0


def run_simulation():
    SCN_NAME = "SCN8_Distributed_150_GHVP"
    logger = SimulationLogger(SCN_NAME)
    logger.start_new_run("Config_Distributed_150_GHVP")
    
    from ground_truth import InterceptCalculator
    from spatial_formation import apply_daily_positions, perform_kmeans_clustering
    calc = InterceptCalculator()
    
    # Coverage Checker: NATIVE SPATIAL MODE
    engine = EngagementEngine(calc, logger, coverage_checker=None)

    print(f"--- Starting {SCN_NAME} ---")
    
    # 1. Fleet Setup
    fleet = Fleet("TF_150_Dist_GHVP")
    # 6 DDGs (Advanced for GHVP SCN8)
    for i in range(6): fleet.add_ship(Ship(f"DDG_{i+1}", "DDG_Advanced"))
    # 150 Transports (Small)
    for i in range(150): fleet.add_ship(Ship(f"T_{i+1}", "Transport_Small")) # 10k tons
    
    # 2. Red Force
    red_subs = [RedSubmarine(f"Sub_{i}") for i in range(5)]
    
    SIM_DURATION = 4
    
    for day in range(1, SIM_DURATION + 1):
        # context['day'] = day  <-- Removed
        print(f"\n--- Day {day} ---")
        
        # --- SPATIAL UPDATE ---
        # 1. Place Transports (from 150_ship_routes.csv)
        apply_daily_positions(fleet, day, 150)
        # 2. Place DDGs (K-Means, K=6)
        perform_kmeans_clustering(fleet, 6)
        
        # ASW Attrition
        asw_chance = get_detection_chance("150_Ships", day)
        for sub in list(red_subs):
            if random.random() < asw_chance:
                if random.random() < 0.3:
                    print(f"  Result: Red Sub {sub.name} SUNK by ASW Patrol")
                    logger.log_engagement(day, "Status", "Submarine_Attrition", "ASW_Patrol", sub.name, "SUNK")
                    red_subs.remove(sub)

        # Attacks
        alive_ships = fleet.get_alive_ships()
        random.shuffle(alive_ships)
        modifier = 15.0 # 1/15th rate
        
        # Missiles/Bombers
        # Missiles/Bombers
        # Missiles/Bombers
        for ship in alive_ships:
            # Use Standard Generator with Modifier
            # generate_attack_dev returns [num_waves, [wave1_payload, wave2_payload]]
            attack_data = generate_attack_dev(day, modifier=modifier)
            num_waves = attack_data[0]
            waves = attack_data[1]
            
            if num_waves > 0:
                print(f"  Attack: {num_waves} Wave(s) on {ship.name}")
                
                # Check what type of attack for logging
                for wave_payload in waves:
                    # Determine type for log based on content
                    atk_type = "Missile_Distributed"
                    if "KH-47M2" in wave_payload: atk_type = "Bomber_Distributed"
                    if "DF-26" in wave_payload and "KH-47M2" in wave_payload: atk_type = "Coordinated_Distributed"
                    
                    logger.log_attack(day, atk_type)
                    engine.resolve_salvo(fleet, [1, [wave_payload]], day, forced_target=ship)
                
        # Subs
        for sub in red_subs:
            random.shuffle(alive_ships)
            for ship in alive_ships:
                if check_attack(submarine_probs, day, modifier):
                     payload = None
                     if sub.ammo_torpedo >= 2:
                         sub.ammo_torpedo -= 2
                         payload = ["Identify_Transport", ["YU-4", "YU-4"]]
                     elif sub.ammo_missile >= 2:
                         sub.ammo_missile -= 2
                         payload = ["Identify_Transport", ["YJ-82", "YJ-82"]]
                     
                     if payload:
                         print(f"  Attack: Sub {sub.name} vs {ship.name}")
                         engine.resolve_salvo(fleet, [1, [payload]], day, forced_target=ship)
                         break

    print("\n=== RESULTS ===")
    survivors = len(fleet.get_alive_ships())
    tonnage = fleet.get_total_tonnage_delivered()
    print(f"Survivors: {survivors} / {len(fleet.ships)}")
    print(f"Tonnage: {tonnage}")
    return survivors, tonnage

def main():
    run_simulation()

if __name__ == "__main__":
    main()
