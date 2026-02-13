import sys
import os
import random
import numpy as np
import matplotlib.pyplot as plt
from collections import defaultdict
import copy

# Add src to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.fleets import Fleet, Ship
from src.engagement_engine import EngagementEngine
from src.ground_truth import InterceptCalculator
from src.simulation_logger import SimulationLogger
from src.generate_threats import generate_attack_dev, RedSubmarine, process_submarine_activities, missile_probs, bomber_probs, submarine_probs

def main():
    print("--- Starting Extreme Case Analysis (1000 Runs) ---")
    
    # Configuration
    n_days = 4
    num_sims = 1000
    
    # Store runs grouped by outcome
    # Key: "0_survivors", "all_survivors", "partial"
    # Value: List of Run Data Dicts
    results = defaultdict(list)
    
    logger = SimulationLogger("Extreme_Analysis") 
    logger.start_new_run("EXTREME_ANALYSIS_DUMMY") 
    calc = InterceptCalculator()
    engine = EngagementEngine(calc, logger)
    
    # Track Attack Rates
    stats = {
        "missile_days": [0]*n_days,
        "bomber_days": [0]*n_days,
        "sub_days": [0]*n_days,
        "total_days": 0
    }
    
    # Simulation Loop
    for i in range(num_sims):
        if i % 100 == 0: print(f"Simulating run {i}/{num_sims}...")
        
        # Setup Fleet
        f = Fleet(f"Extreme_Fleet_{i}")
        f.add_ship(Ship("DDG_1", "DDG"))
        f.add_ship(Ship("DDG_2", "DDG"))
        f.add_ship(Ship("LCS_1", "LCS"))
        for j in range(1, 6):
            f.add_ship(Ship(f"Supply_{j}", "Transport_Large"))
            
        initial_count = len(f.ships)
        red_subs = [RedSubmarine(f"Extreme_Sub_{k}") for k in range(5)]
        
        # Track Run Details
        run_log = {
            "id": i,
            "attacks_by_day": defaultdict(list), # Day -> [Types]
            "survivors": 0,
            "initial": initial_count
        }

        # Daily Loop
        for day in range(1, n_days + 1):
             stats["total_days"] += 1
             
             # 1. Submarine (Simulate 10 Fleet distribution)
             # Each sub engages. But we only care if it hits *this* fleet.
             # Probability of hitting *this* fleet = 1/10 per sub attack.
             
             global_sub_payloads = process_submarine_activities(red_subs, day)
             local_sub_payloads = []
             
             if global_sub_payloads:
                 for payload in global_sub_payloads:
                     # 10% chance to target this specific fleet
                     if random.random() < 0.1: 
                         local_sub_payloads.append(payload)
             
             if local_sub_payloads:
                 stats["sub_days"][day-1] += 1
                 run_log["attacks_by_day"][day].append(f"Sub({len(local_sub_payloads)})")
             
             # 2. Air/Missile (Check raw triggers to count 'attempts' correctly for stats)
             # generate_attack_dev internals are hidden, so we check result
             # But to compare with 'Expected', we want detection events.
             # Actually, let's just count *manifested* attacks from result.
             
             result = generate_attack_dev(day)
             air_waves = result[0]
             air_payloads = result[1]
             
             if air_waves > 0:
                 # Check what kind of air attack it is
                 has_missile = False
                 has_bomber = False
                 
                 # Basic heuristic: Check payload strings
                 # Bomber = [YJ-12], Missile = [DF-26, DF-21, etc]
                 all_threats = []
                 if isinstance(air_payloads, list):
                      for wave in air_payloads:
                          if isinstance(wave, list): all_threats.extend(wave)
                          
                 for t in all_threats:
                     if "YJ-12" in t or "KH-47M2" in t: has_bomber = True
                     if "DF-" in t or "ASCM" in t: has_missile = True
                     
                 if has_missile:
                     stats["missile_days"][day-1] += 1
                     run_log["attacks_by_day"][day].append(f"Missile")
                     
                 if has_bomber:
                     stats["bomber_days"][day-1] += 1
                     run_log["attacks_by_day"][day].append(f"Bomber")
                     
             # Combine and Execute
             final_result = result
             if local_sub_payloads:
                 if final_result[0] == 0:
                     final_result = [len(local_sub_payloads), local_sub_payloads]
                 else:
                     final_result[0] += len(local_sub_payloads)
                     final_result[1].extend(local_sub_payloads)
             
             if final_result[0] > 0:
                 engine.resolve_salvo(f, final_result, day)
                 
        # End Run
        survivors = len(f.get_alive_ships())
        run_log["survivors"] = survivors
        
        # Detailed Status Dump
        status_lines = []
        for s in f.ships:
             status_lines.append(f"{s.name}: {'SUNK' if s.is_sunk else 'OK'}")
        run_log["final_status"] = "\n  ".join(status_lines)
        
        if survivors == 0:
            results["0_survivors"].append(run_log)
        elif survivors == initial_count:
            results["all_survivors"].append(run_log)
        else:
            results["partial"].append(run_log)

    # --- REPORTING ---
    print(f"\nAnalysis Complete ({num_sims} runs)")
    print(f"Outcome: 0 Survivors: {len(results['0_survivors'])} | All Survivors: {len(results['all_survivors'])}")
    
    # 1. Compare Instances
    compare_extremes(results)
    
    # 2. Generate Plot (Expected vs Observed)
    generate_rate_plot(results, num_sims, n_days, stats)
    
    # 3. Red Weapon Effectiveness
    events = logger.get_log()
    from src.analyst import plot_red_weapon_effectiveness
    output_dir = logger.get_output_dir()
    plot_red_weapon_effectiveness(events, output_dir)

def compare_extremes(results):
    print("\n--- Extreme Case Comparison ---")
    
    # Pick one example from each
    bad_run = results["0_survivors"][0] if results["0_survivors"] else None
    good_run = results["all_survivors"][0] if results["all_survivors"] else None
    
    if not bad_run or not good_run:
        print("Insufficient data for comparison (Ensure spread of outcomes).")
        return

    print(f"\n[Run #{bad_run['id']}]: 0 SURVIVORS (Total Annihilation)")
    print_run_details(bad_run)
    
    print(f"\n[Run #{good_run['id']}]: ALL SURVIVORS (Perfect Defense)")
    print_run_details(good_run)
    
    print("\n[DIFFERENTIATOR]")
    # Calculated metrics
    bad_attacks = sum(len(v) for v in bad_run["attacks_by_day"].values())
    good_attacks = sum(len(v) for v in good_run["attacks_by_day"].values())
    print(f"Total Attack Days: Bad={len(bad_run['attacks_by_day'])} vs Good={len(good_run['attacks_by_day'])}")
    print(f"Total Waves: Bad={bad_attacks} vs Good={good_attacks}")

def print_run_details(run):
    for day in range(1, 5):
        attacks = run["attacks_by_day"].get(day, [])
        attack_str = ", ".join(attacks) if attacks else "Peaceful"
        print(f"  Day {day}: {attack_str}")
        
    print("  [Ship Status]")
    # We didn't store ship status in the run_log, only the final count.
    # We need to capture the final state of the fleet object?
    # Or just print it here if we had it.
    # But run_log was just a dict.
    # I need to modify the main loop to store the fleet status string or object snapshot.
    if "final_status" in run:
        print(run["final_status"])

def generate_rate_plot(results, num_sims, n_days, stats):
    days = np.arange(1, n_days + 1)
    
    # Theoretical Curves
    # Updated to match src/generate_threats.py probabilities
    # Missile: Mean of (0.04, 0.06) -> 0.05, etc.
    # Day 1: M(0.05), B(0.025), S(0.045)
    # Day 2: M(0.025), B(0.025), S(0.03)
    # Day 3: M(0.04), B(0.04), S(0.03)
    # Day 4: M(0.06), B(0.07), S(0.07)
    
    m_mean = [0.05, 0.025, 0.04, 0.06]
    b_mean = [0.025, 0.025, 0.04, 0.07]
    
    # Submarine Expected (Single Fleet Perspective)
    # Global P(Sub Active) for ONE sub:
    s_single_active = [0.045, 0.03, 0.03, 0.07]
    # P(One Sub Attacks THIS fleet) = P_active * 0.1
    # P(At least one of 5 subs attacks THIS fleet) = 1 - (1 - P_target_me)^5
    s_mean = []
    for p in s_single_active:
        p_target_me = p * 0.1
        p_at_least_one = 1 - (1 - p_target_me)**5
        s_mean.append(p_at_least_one)

    # Calculate Observed Probabilities
    m_obs = [x / num_sims for x in stats["missile_days"]]
    b_obs = [x / num_sims for x in stats["bomber_days"]]
    s_obs = [x / num_sims for x in stats["sub_days"]]
    
    fig, ax = plt.subplots(figsize=(10, 6))
    
    # Expected Curves
    ax.plot(days, m_mean, marker='o', linestyle='--', label='Exp. Missile', color='salmon', alpha=0.7)
    ax.plot(days, b_mean, marker='s', linestyle='--', label='Exp. Bomber', color='orange', alpha=0.7)
    ax.plot(days, s_mean, marker='^', linestyle='--', label='Exp. Sub', color='skyblue', alpha=0.7)
    
    # Observed Curves (Solid)
    ax.plot(days, m_obs, marker='o', linestyle='-', label='Obs. Missile', color='red', linewidth=2)
    ax.plot(days, b_obs, marker='s', linestyle='-', label='Obs. Bomber', color='darkorange', linewidth=2)
    ax.plot(days, s_obs, marker='^', linestyle='-', label='Obs. Sub', color='blue', linewidth=2)
    
    ax.set_title('Attack Rates: Expected vs Observed')
    ax.set_xlabel('Day')
    ax.set_ylabel('Probability of Attack')
    ax.set_ylim(0, 0.4)
    ax.legend(bbox_to_anchor=(1.05, 1), loc='upper left')
    ax.grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.savefig("analysis_attack_rates.png")
    print("Saved analysis_attack_rates.png")

if __name__ == "__main__":
    main()
