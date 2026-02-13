
import sys
import os
import time
from collections import defaultdict
import random

# Add src to path
sys.path.append(os.path.join(os.getcwd(), 'src'))

from compare_scenarios import run_single_simulation, StatsCollectionLogger, get_scn_labels
from fleets import Ship, Fleet
from engagement_engine import EngagementEngine

def debug_compare(runs=5):
    print(f"Running Debug Comparison (Runs={runs})...")
    
    scenarios = ["SCN1", "SCN1_mod"]
    results = {}
    
    for scn in scenarios:
        print(f"\nEvaluating {scn}...")
        stats_logger = StatsCollectionLogger(scn)
        
        batch_surv = []
        batch_ammo = defaultdict(int)
        batch_launches = defaultdict(int)
        
        unique_ships_encountered = set()
        
        for i in range(runs):
            # r[0]=surv, r[1]=ton, r[2]=decoy, r[3]=ooa, r[4]=logger, r[5]=ammo_detailed, r[6]=transports
            res = run_single_simulation(scn, i, stats_logger)
            
            # Sum survivors
            batch_surv.append(res[6]) # Transports
            
            # Sum Ammo (Blue)
            # res[5] is detailed: ship -> weapon -> count
            for ship_name, wpns in res[5].items():
                unique_ships_encountered.add(ship_name)
                for w, c in wpns.items():
                    batch_ammo[w] += c
            
            # Sum Launches (Red) - Actually accumulated in stats_logger
            # stats_logger.launches is TOTAL over all runs.
        
        # Calculate Averages (Unscaled)
        avg_surv = sum(batch_surv) / runs
        avg_ammo = {k: v/runs for k, v in batch_ammo.items()}
        avg_launches = {k: v/runs for k, v in stats_logger.launches.items()}
        
        results[scn] = {
            "survivors": avg_surv,
            "blue_ammo": avg_ammo,
            "red_launches": avg_launches,
            "unique_ships": len(unique_ships_encountered)
        }
    
    # Print Comparison
    print("\n\n=== DEBUG COMPARISON ===")
    
    # 1. Scaling Check
    s1 = results["SCN1"]
    s1m = results["SCN1_mod"]
    
    print(f"Metric | SCN1 (10 Fleets) | SCN1_mod (1 Fleet) | Ratio (S1/S1m)")
    print("-" * 60)
    
    # Survivors
    print(f"Transports Surv | {s1['survivors']:.2f} | {s1m['survivors']:.2f} | {s1['survivors']/(s1m['survivors'] if s1m['survivors']>0 else 1):.2f}")
    
    # Red Launches (Total)
    print(f"--- Red Launches (Avg per Run) ---")
    keys = set(list(s1['red_launches'].keys()) + list(s1m['red_launches'].keys()))
    for k in sorted(keys):
        v1 = s1['red_launches'].get(k, 0)
        v2 = s1m['red_launches'].get(k, 0)
        ratio = v1/v2 if v2 > 0 else 0
        print(f"{k:<20} | {v1:<10.1f} | {v2:<10.1f} | {ratio:.2f}")

    # Blue Ammo (Total)
    print(f"--- Blue Ammo (Avg per Run) ---")
    keys = set(list(s1['blue_ammo'].keys()) + list(s1m['blue_ammo'].keys()))
    for k in sorted(keys):
        v1 = s1['blue_ammo'].get(k, 0)
        v2 = s1m['blue_ammo'].get(k, 0)
        ratio = v1/v2 if v2 > 0 else 0
        print(f"{k:<20} | {v1:<10.1f} | {v2:<10.1f} | {ratio:.2f}")
        
    print("-" * 60)
    print(f"Unique Ships SCN1 (Across {runs} runs with overlapping names): {s1['unique_ships']}")
    # Note: Across runs, names repeat (DDG_1_1 in run 0 and run 1).
    # But detailed_ammo structure is per-run inside run_single_simulation, so no collision there.
    # But unique_ships set ignores runs.
    # SCN1 should have 20 unique names. SCN1_mod should have 2.

if __name__ == "__main__":
    debug_compare()
