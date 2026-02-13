import sys
import os
import random

# Adds the parent directory to the path so we can import src
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.fleets import Fleet, Ship
from src.fleets import Fleet, Ship
from src.generate_threats import generate_attack_dev, RedSubmarine, process_submarine_activities
from src.engagement_engine import EngagementEngine
from src.simulation_logger import SimulationLogger
from src.ground_truth import InterceptCalculator
from src.analyst import calculate_intercept_stats

def main():
    # 1. Setup Simulation Environment
    logger = SimulationLogger("SCN1_Distributed")
    run_id = logger.start_new_run("Batch_Run")
    calc = InterceptCalculator()
    engine = EngagementEngine(calc, logger)
    
    print(f"--- Starting Scenario 1: Distributed logistics (RunID: {run_id}) ---")
    print("Simulating 10 Fleets over 4 Days...")
    print("Red Force: 5 Submarines Active (Targeting Transports)")

    # 1b. Instantiate Red Submarines (Wolfpack)
    red_subs = [RedSubmarine(f"RedSub_{i}") for i in range(1, 6)] # 5 Subs

    # 2. Instantiate 10 Fleets
    # "Far away from each other" -> We can just simulate them as separate objects 
    # and they won't interact because EngagementEngine takes a specific fleet argument.
    fleets = []
    for i in range(1, 11):
        f = Fleet(f"TF_{i}")
        # We place them at dummy coordinates, but since we resolve engagements PER FLEET,
        # they are effectively infinitely far apart (isolated).
        
        # Fleet Composition (per 8-ship convoy)
        # 1 DDG (Standard)
        # 1 DDG_Advanced (GHVP)
        # 2 LCS (Point Defense + GHVP)
        # 1 Decoy Ship
        # 3 Transports
        
        f.add_ship(Ship(f"DDG_{i}_1", "DDG"))
        f.add_ship(Ship(f"DDG_Adv_{i}_1", "DDG_Advanced"))
        f.add_ship(Ship(f"LCS_{i}_A", "LCS"))
        f.add_ship(Ship(f"LCS_{i}_B", "LCS"))
        f.add_ship(Ship(f"Decoy_{i}_1", "Decoy_Ship"))
        
        f.add_ship(Ship(f"Supply_{i}_A", "Transport_Large"))
        f.add_ship(Ship(f"Supply_{i}_B", "Transport_Small"))
        f.add_ship(Ship(f"Supply_{i}_C", "Transport_Large"))
            
        fleets.append(f)

    # 3. Campaign Loop
    total_tons_start = sum(f.get_total_tonnage_delivered() for f in fleets)
    
    # [VERIFICATION] List of threats per day for summary
    
    for day in range(1, 4 + 1):
        print(f"\n--- Day {day} ---")
        
        # Threat Generation (Global)
        global_threats = generate_attack_dev(day)
        
        # [VERIFICATION] Inject Massive YJ-82 Salvo on Day 2 to force GHVP
        # (Disabled for production)
        # if day == 2:
        #    ...

        print(f"Global Threat (Applied to 10% of fleets): {global_threats}")
        
        # 3b. Submarine Activity (Global Pool)
        # Subs roll to attack. If they attack, they return a payload.
        sub_attacks = process_submarine_activities(red_subs, day)
        # Returns list of payloads: [ ["Identify_Transport", ["Torpedo", ...]], ... ]
        
        # Distribute Sub Attacks to random fleets
        fleets_under_sub_attack = {} # fleet_index -> list of payloads
        for payload in sub_attacks:
            target_fleet_idx = random.randint(0, 9)
            if target_fleet_idx not in fleets_under_sub_attack:
                fleets_under_sub_attack[target_fleet_idx] = []
            fleets_under_sub_attack[target_fleet_idx].append(payload)
            
        # 3c. Fleet Daily Cycle
        for i, fleet in enumerate(fleets):
            
            # 1. Air/Missile Attacks (Distributed 10% Chance)
            if random.random() < 0.10: 
                 engine.resolve_salvo(fleet, global_threats, day)
            
            # 2. Submarine Attacks (Specific Targets)
            if i in fleets_under_sub_attack:
                for payload in fleets_under_sub_attack[i]:
                    pack = [1, [payload]]
                    print(f"  [!] SUBMARINE CONTACT on {fleet.name}!")
                    engine.resolve_salvo(fleet, pack, day)
            # else:
            #    print(f"  {fleet.name} safe.")

    # 4. Final Results
    print("\n=== CAMPAIGN RESULTS ===")
    
    total_surviving_ships = 0
    total_ships_start = 10 * 8 # 80 ships
    total_tons_delivered = 0
    
    fleets_survived = 0
    
    for f in fleets:
        survivors = f.get_alive_ships()
        count = len(survivors)
        total_surviving_ships += count
        
        tons = f.get_total_tonnage_delivered()
        total_tons_delivered += tons
        
        status = "INTACT" if count == 8 else f"DAMAGED ({8-count} lost)"
        print(f"  {f.name}: {status} | Tonnage: {tons}")
        
    print("-" * 40)
    print(f"Total Ships: {total_surviving_ships}/{total_ships_start}")
    print(f"Total Tonnage Delivered: {total_tons_delivered} / {total_tons_start}")
    
    # Save Logs (Using new folder structure)
    # Just save the first fleet's run data as a sample, or maybe we should have one logger per fleet?
    # The current architecture uses ONE logger for the whole "Run".
    # So `engine.resolve_salvo` logs events to `logger`.
    # `logger.save_run` finalizes it.
    # We should pass a "Consolidated Fleet Stats" object or just one representative fleet?
    # For distributed sim, let's just save the logs once.
    # But `save_run` takes `fleet_object` to calculate stats.
    # Let's just pass `fleets[0]` for metadata structure but we might miss total stats in JSON.
    # TODO: Refactor logger to handle multi-fleet stats. For now, we rely on the CSV Summary which is per-run.
    
    logger.save_run(fleets[0], 4) 
    
    # Show Stats & Generate Plots
    events = logger.get_log()
    calculate_intercept_stats(events)
    
    # Generate Red Weapon Effectiveness Plot
    from src.analyst import plot_red_weapon_effectiveness
    output_dir = logger.get_output_dir()
    plot_red_weapon_effectiveness(events, output_dir)

if __name__ == "__main__":
    main()
