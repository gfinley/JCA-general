
import random
import sys
import os
import math

# Add the 'src' directory to the python path
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from fleets import Fleet, Ship
from engagement_engine import EngagementEngine
from simulation_logger import SimulationLogger
from analyst import calculate_intercept_stats, plot_red_weapon_effectiveness

try:
    from generate_threats import generate_attack_dev, process_submarine_activities, RedSubmarine 
except ImportError:
    def generate_attack_dev(day): return [0, []]
    def process_submarine_activities(subs, day): return []
    class RedSubmarine:
        def __init__(self, uid): self.uid=uid

# Configure Simulation
NUM_FLEETS = 10
# SCN1: Baseline (Standard Ships, No Decoy, No GHVP)
# Fleet Composition: 1 DDG, 2 LCS, 4 Transports, 0 Decoy
SIM_DURATION = 4 # Days

def main():
    logger = SimulationLogger("SCN1_Baseline")
    logger.start_new_run("Config_Baseline")
    
    from engagement_engine import EngagementEngine
    from ground_truth import InterceptCalculator
    calc = InterceptCalculator()
    engine = EngagementEngine(calc, logger)


    print(f"--- Starting Scenario 1: Baseline (RunID: {logger.run_id}) ---")
    print("Composition: Standard Ships, No Decoy, No GHVP")

    # Create Fleets
    fleets = []
    for i in range(NUM_FLEETS):
        fleet = Fleet(f"TF_{i+1}")
        
        # SCN1 Composition: 
        # 2x DDG (Standard)
        # 1x LCS (Standard)
        # 5x Transport (30k tons)
        
        # DDG
        fleet.add_ship(Ship(f"DDG_{i+1}_1", "DDG"))
        fleet.add_ship(Ship(f"DDG_{i+1}_2", "DDG"))
        
        # LCS
        fleet.add_ship(Ship(f"LCS_{i+1}_1", "LCS"))
        
        # Transport
        for t in range(5):
            fleet.add_ship(Ship(f"T_{i+1}_{t+1}", "Transport_Large")) # Using Large ensures 30k
            
        fleets.append(fleet)

    print(f"Simulating {NUM_FLEETS} Fleets over {SIM_DURATION} Days...")
    
    red_subs = [RedSubmarine(i) for i in range(5)] # Initialize subs
    print(f"Red Force: {len(red_subs)} Submarines Active (Targeting Transports)")

    # Simulation Loop
    for day in range(1, SIM_DURATION + 1):
        print(f"\n--- Day {day} ---")
        
        global_threats = generate_attack_dev(day)
        print(f"Global Threat (Applied to 10% of fleets): {global_threats}")
        
        sub_attacks = process_submarine_activities(red_subs, day)
        
        fleets_under_sub_attack = {} 
        for payload in sub_attacks:
            target_fleet_idx = random.randint(0, NUM_FLEETS - 1)
            if target_fleet_idx not in fleets_under_sub_attack:
                fleets_under_sub_attack[target_fleet_idx] = []
            fleets_under_sub_attack[target_fleet_idx].append(payload)
            
        for i, fleet in enumerate(fleets):
            if random.random() < 0.10: 
                 engine.resolve_salvo(fleet, global_threats, day)
            
            if i in fleets_under_sub_attack:
                for payload in fleets_under_sub_attack[i]:
                    pack = [1, [payload]]
                    engine.resolve_salvo(fleet, pack, day)

    print("\n=== CAMPAIGN RESULTS ===")
    total_tonnage = 0
    total_ships = 0
    survivors = 0
    
    for fleet in fleets:
        delivered = fleet.get_total_tonnage_delivered()
        total_tonnage += delivered
        
        alive = len(fleet.get_alive_ships())
        total = len(fleet.ships)
        total_ships += total
        survivors += alive
        
        status = "INTACT" if alive == total else f"DAMAGED ({total-alive} lost)"
        if alive == 0: status = "ANNIHILATED"
        
        print(f"  {fleet.name}: {status} | Tonnage: {delivered}")

    max_tonnage = NUM_FLEETS * 4 * 30000 
    print("-" * 40)
    print(f"Total Ships: {survivors}/{total_ships}")
    print(f"Total Tonnage Delivered: {total_tonnage} / {max_tonnage}")

    logger.save_run(fleets[0], SIM_DURATION)
    events = logger.get_log()
    calculate_intercept_stats(events)
    plot_red_weapon_effectiveness(events, logger.get_output_dir()) 

if __name__ == "__main__":
    main()
