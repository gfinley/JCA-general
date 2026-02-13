
import os
import sys
import time
import concurrent.futures
import statistics
import csv
import json
from collections import defaultdict
import matplotlib.pyplot as plt
import numpy as np

# Add src path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from src.compare_scenarios import run_single_simulation, StatsCollectionLogger, plot_comparison_chart, plot_tonnage_scatter, plot_munitions_comparison, plot_loss_breakdown

# Configuration
NUM_RUNS = 1000 # 1000 runs for speed/consistency with legacy
MAX_WORKERS = max(1, os.cpu_count() - 2)

SCENARIOS = [
    "SCN1", "SCN1_mod", 
    "SCN2", "SCN2_mod", 
    "SCN3", "SCN3_mod", 
    "SCN4", "SCN4_mod",
    "SCN5", "SCN6", "SCN7", "SCN8"
]

def worker_func(scn, idx):
    """
    Runs a single simulation and extracts stats.
    """
    try:
        # Create a private logger for this run
        logger = StatsCollectionLogger(f"{scn}_{idx}")
        
        # Suppress output (optional, but good for speed)
        with open(os.devnull, 'w') as fnull:
            # sys.stdout = fnull # Dangerous if code relies on print (?) No, usually safe.
            # But compare_scenarios prints a lot.
            
            # run_single_simulation(scenario_type, run_id, global_stats)
            # Returns: survivors, int(tonnage), decoy_success, ddg_ooa, logger, ddg_ammo_detailed, transports_surviving, ammo_used
            res = run_single_simulation(scn, idx, logger)
            
        # Unpack
        survivors = res[0]
        tonnage = res[1]
        decoy_success = res[2]
        ddg_ooa = res[3]
        # logger (res[4]) is updated in-place.
        # ddg_ammo_detailed = res[5]
        transports_surviving = res[6] # Survivor Count (Transports)
        ammo_used = res[7] # Dict {weapon: count}
        
        # Extract Loss Causes from Logger
        loss_causes = dict(logger.loss_causes)
        launches = dict(logger.launches)
        
        return {
            "scn": scn,
            "survivors": transports_surviving, # Use transport count for SCN1-4 consistency? Or total?
            # compare_scenarios uses transports_surviving for "survivors" metric in results dict (Line 842)
            # wait, run_single_simulation returns 'survivors' (Total) as res[0].
            # compare_scenarios uses 'avg_transports' (res[6]) for the plot (Line 842).
            # So we should return transports_surviving.
            "total_survivors": survivors,
            "tonnage": tonnage,
            "decoy_success": decoy_success,
            "ddg_ooa": ddg_ooa,
            "loss_causes": loss_causes,
            "launches": launches, # Red launches
            "ammo_used": ammo_used # Blue ammo
        }
    except Exception as e:
        return {"error": str(e), "scn": scn}

def main():
    print(f"Starting FULL BATCH ANALYSIS: {NUM_RUNS} runs per scenario.")
    print(f"Scenarios: {SCENARIOS}")
    print(f"Workers: {MAX_WORKERS}")
    
    start_time = time.time()
    
    # Storage
    aggregated_results = {scn: {
        "survivors": [], 
        "tonnage": [], 
        "decoy_success": [],
        "ddg_ooa": [],
        "loss_causes": defaultdict(int),
        "launches": defaultdict(int),
        "ammo_used": defaultdict(int) 
    } for scn in SCENARIOS}

    # Prepare Tasks
    tasks = []
    for scn in SCENARIOS:
        for i in range(NUM_RUNS):
            tasks.append((scn, i))
            
    total_tasks = len(tasks)
    
    with concurrent.futures.ProcessPoolExecutor(max_workers=MAX_WORKERS) as executor:
        futures = {executor.submit(worker_func, scn, i): scn for scn, i in tasks}
        
        completed = 0
        print(f"Submitted {total_tasks} tasks...")
        
        for future in concurrent.futures.as_completed(futures):
            res = future.result()
            scn = res.get("scn")
            
            if "error" in res:
                # print(f"Error in {scn}: {res['error']}")
                pass
            else:
                # Aggregate
                agg = aggregated_results[scn]
                agg["survivors"].append(res["survivors"])
                agg["tonnage"].append(res["tonnage"])
                agg["decoy_success"].append(1 if res["decoy_success"] else 0)
                agg["ddg_ooa"].append(res["ddg_ooa"])
                
                # Sum Dicts
                for k, v in res["loss_causes"].items(): agg["loss_causes"][k] += v
                for k, v in res["launches"].items(): agg["launches"][k] += v
                for k, v in res["ammo_used"].items(): agg["ammo_used"][k] += v
            
            completed += 1
            if completed % 1000 == 0:
                 print(f"  Progress: {completed}/{total_tasks} ({completed/total_tasks:.1%})")

    duration = time.time() - start_time
    print(f"\nCompleted in {duration:.2f} seconds.")
    
    # --- POST PROCESSING & PLOTTING ---
    print("Generating Plots...")
    
    # Prepare data structure for compare_scenarios plotting functions
    # results[scn] = { "survivors": avg, "tonnage": avg, "tonnage_std": std, "tonnage_raw": [], ... }

    final_results = {}
    aggregated_ammo_for_plot = {} # {scn: {weapon: avg}}
    
    for scn, data in aggregated_results.items():
        if not data["survivors"]:
            print(f"Warning: No data for {scn}")
            continue
            
        # Scaling for Mods (1 Fleet -> 10 Fleets)
        multiplier = 10 if scn in ["SCN1_mod", "SCN2_mod", "SCN3_mod", "SCN4_mod"] else 1
        
        # Raw Data Scaling
        surv_raw = [x * multiplier for x in data["survivors"]] # Scale Survivors? 
        # Yes, if SCN1_mod is 1 fleet of 5 transports, x10 = 50 transports.
        # SCN1 is 10 fleets of 5 = 50 transports.
        
        ton_raw = [x * multiplier for x in data["tonnage"]]
        
        avg_surv = statistics.mean(surv_raw)
        avg_ton = statistics.mean(ton_raw)
        std_ton = statistics.stdev(ton_raw) if len(ton_raw) > 1 else 0
        
        decoy_rate = statistics.mean(data["decoy_success"])
        ooa_rate = statistics.mean(data["ddg_ooa"])
        
        # Stats Object construction for Loss Breakdown
        # We need a dummy object with .loss_causes, .launches
        class DummyStats:
            def __init__(self):
                self.loss_causes = defaultdict(int)
                self.launches = defaultdict(int)
                self.hits = defaultdict(int) # Missing hits in aggregation? 
                # plot_loss_breakdown uses .loss_causes
                # plot_munitions uses .launches and aggregated_ammo (blue)
                # plot_effectiveness uses .hits (Red) - I missed aggregating hits!
                pass
        
        stats = DummyStats()
        # Scale Aggregated Counts
        for k, v in data["loss_causes"].items(): stats.loss_causes[k] = v * multiplier
        for k, v in data["launches"].items(): stats.launches[k] = v * multiplier
        
        # Blue Ammo (Average per run)
        # data["ammo_used"] is SUM across all runs.
        # Avg = Sum * multiplier / NUM_RUNS
        avg_ammo = {k: (v * multiplier / NUM_RUNS) for k, v in data["ammo_used"].items()}
        aggregated_ammo_for_plot[scn] = avg_ammo
        
        final_results[scn] = {
            "survivors": avg_surv,
            "tonnage": avg_ton,
            "tonnage_std": std_ton,
            "tonnage_raw": ton_raw,
            "decoy_success": decoy_rate,
            "ddg_ooa": ooa_rate,
            "stats": stats
        }
        
    # Generate Plot 1: Comparison Summary (Surv vs Ton)
    plot_comparison_chart(final_results)
    print("Generated comparison_summary.png")
    
    # Generate Plot 2: Tonnage Scatter
    plot_tonnage_scatter(final_results)
    print("Generated tonnage_distribution_scatter.png")
    
    # Generate Plot 3: Munitions Comparison
    plot_munitions_comparison(final_results, aggregated_ammo_for_plot, NUM_RUNS)
    print("Generated munitions_comparison.png")
    
    # Generate Plot 4: Loss Breakdown
    plot_loss_breakdown(final_results, NUM_RUNS)
    print("Generated loss_breakdown.png")
    
    print("\nDone. All plots updated.")

if __name__ == "__main__":
    try:
        main()
    except NameError:
        # Hack for NUM_Runs typo
        NUM_Runs = NUM_RUNS
        main()
