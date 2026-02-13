import sys
import os
import random
import numpy as np
import matplotlib.pyplot as plt
from scipy.stats import binom
from collections import defaultdict

# Add src to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.fleets import Fleet, Ship
from src.engagement_engine import EngagementEngine
from src.ground_truth import InterceptCalculator
from src.simulation_logger import SimulationLogger
from src.generate_threats import generate_attack_dev, RedSubmarine, process_submarine_activities

def run_simulation(run_id, data_collector, lock):
    # Each thread needs its own logger instance
    # But since we are running parallel, file I/O might be tricky if they all try to write to ONE CSV.
    # SimulationLogger is designed for single-process writing.
    # For Audit, we might just want to collect stats in memory and write at end?
    # OR, we give each thread a logger but disable CSV writing?
    # The prompt asked for specific graph outputs from the audit...
    # Let's use a unique name per thread to allow parallel writes? No, too many files.
    # We'll just instantiate a dummy logger for the engine to use, but collecting data via `data_collector`.
    
    logger = SimulationLogger("Audit_Run") 
    logger.start_new_run(f"Audit_{run_id}")
    calc = InterceptCalculator()
    engine = EngagementEngine(calc, logger)

    # Monkey Patch for Stats Gathering
    original_intercept = calc.is_intercept_successful
    def tracking_intercept(weapon, threat):
        # Call original
        success = original_intercept(weapon, threat)
        
        # Track
        weapon_stats[(weapon, threat)]['attempts'] += 1
        if success:
            weapon_stats[(weapon, threat)]['kills'] += 1
        return success
        
    calc.is_intercept_successful = tracking_intercept
    
    # --- SIMULATION LOOP ---
    for i in range(num_sims):
        if i % 100 == 0: print(f"Simulating run {i}/{num_sims}...")
        
        # 1. Instantiate ONE Fleet
        f = Fleet(f"Audit_Fleet_{i}")
        f.add_ship(Ship("DDG_1", "DDG"))
        f.add_ship(Ship("DDG_2", "DDG"))
        f.add_ship(Ship("LCS_1", "LCS"))
        for j in range(1, 6):
            f.add_ship(Ship(f"Supply_{j}", "Transport_Large"))
            
        initial_tonnage = f.get_total_tonnage_delivered() 
        attacks_this_run = 0
        
        # Instantiate 5 Red Subs for this run
        red_subs = [RedSubmarine(f"Audit_Sub_{k}") for k in range(5)]
        
        # Run for 4 Days
        for day in range(1, n_days + 1):
             # 1. Submarine Phase
             sub_payloads = process_submarine_activities(red_subs, day)
             
             # 2. Air Phase
             result = generate_attack_dev(day)
             num_waves = result[0]
             
             # 3. Combine
             if sub_payloads:
                 if num_waves == 0:
                     num_waves = len(sub_payloads)
                     result = [num_waves, sub_payloads]
                 else:
                     num_waves += len(sub_payloads)
                     result[0] = num_waves
                     result[1].extend(sub_payloads)

             if num_waves > 0:
                 attacks_this_run += 1
                 engine.resolve_salvo(f, result, day)
                 
        # End of Run
        total_attacks_per_run.append(attacks_this_run)
        tonnage_delivered_per_run.append(f.get_total_tonnage_delivered())

    # --- ANALYSIS ---
    print("\nGenerating Graphs...")
    
    # 1. Total Attacks
    generate_total_attacks_graph(n_days, total_attacks_per_run)
    
    # 2. Tonnage Delivered
    generate_tonnage_graph(tonnage_delivered_per_run, 150000) 
    
    # 3. Weapon Stats
    verify_weapon_performance(weapon_stats, calc)

def generate_total_attacks_graph(n, data):
    fig, ax = plt.subplots(figsize=(10, 6))
    max_val = np.max(data)
    bins = np.arange(0, max_val + 2) - 0.5
    ax.hist(data, bins=bins, color='skyblue', edgecolor='black', alpha=0.7, density=True)
    
    mean_val = np.mean(data)
    std_val = np.std(data)
    
    ax.set_title(f'Audit: Total Attacks Distribution (n={n})\nMean: {mean_val:.2f} | Std Dev: {std_val:.2f}')
    ax.set_xlabel('Total Attacks per Run')
    ax.set_ylabel('Frequency')
    ax.axvline(mean_val, color='red', linestyle='--', label=f'Mean: {mean_val:.2f}')
    ax.legend()
    plt.savefig("audit_total_attacks.png")
    print("Saved audit_total_attacks.png")

def generate_tonnage_graph(data, max_tonnage):
    fig, ax = plt.subplots(figsize=(10, 6))
    
    # Histogram
    ax.hist(data, bins=20, color='gold', edgecolor='black', alpha=0.7)
    
    median_val = np.median(data)
    mean_val = np.mean(data)
    
    ax.set_title(f'Audit: Tonnage Delivered (Max: {max_tonnage:,})\nMedian: {median_val:,.0f} | Mean: {mean_val:,.0f}')
    ax.set_xlabel('Tonnage Delivered')
    ax.set_ylabel('Frequency')
    
    ax.axvline(median_val, color='blue', linestyle='-', linewidth=2, label=f'Median: {median_val:,.0f}')
    ax.axvline(mean_val, color='red', linestyle='--', linewidth=2, label=f'Mean: {mean_val:,.0f}')
    
    ax.legend()
    plt.savefig("audit_tonnage.png")
    print("Saved audit_tonnage.png")

def verify_weapon_performance(stats, calc):
    print(f"\n{'PAIR':<20} | {'ATTEMPTS':<10} | {'OBSERVED':<10} | {'EXPECTED':<10} | {'STATUS'}")
    print("-" * 70)
    
    labels = []
    observed = []
    expected = []

    for (weapon, threat), data in sorted(stats.items()):
        attempts = data['attempts']
        if attempts < 50: continue 
        
        kills = data['kills']
        obs_pk = kills / attempts
        
        # Get Expected
        if weapon in calc.intercept_rates and threat in calc.intercept_rates[weapon]:
            low, high = calc.intercept_rates[weapon][threat]
            exp_pk = ((low + high) / 2) * 0.8
        else:
            exp_pk = 0.0 # Unknown or 0.0
            
        labels.append(f"{weapon}-{threat}")
        observed.append(obs_pk)
        expected.append(exp_pk)
        
        delta = abs(obs_pk - exp_pk)
        status = "PASS" if delta < 0.05 else "FAIL"
        
        print(f"{weapon}-{threat:<14} | {attempts:<10} | {obs_pk:.3f}      | {exp_pk:.3f}      | {status}")

    # Plot Pk
    fig, ax = plt.subplots(figsize=(12, 6))
    x = np.arange(len(labels))
    width = 0.35
    ax.bar(x - width/2, expected, width, label='Expected', color='green', alpha=0.6)
    ax.bar(x + width/2, observed, width, label='Observed', color='purple', alpha=0.6)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, rotation=45, ha='right')
    ax.set_title('Audit: Weapon Performance (Full Sim)')
    ax.legend()
    plt.tight_layout()
    plt.savefig("audit_weapon_pk.png")
    print("Saved audit_weapon_pk.png")

if __name__ == "__main__":
    main()
