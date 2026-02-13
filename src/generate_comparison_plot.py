
import os
import sys
import matplotlib.pyplot as plt
import numpy as np
import csv

# Add src path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from src.compare_scenarios import plot_comparison_chart, get_scn_labels

def parse_run_summary(filepath):
    """Parses legacy run_summary.txt for Survivors and Tonnage."""
    stats = {}
    if not os.path.exists(filepath):
        print(f"Warning: {filepath} not found.")
        return 0, 0
        
    with open(filepath, 'r') as f:
        for line in f:
            if "Average Survivors:" in line:
                stats['survivors'] = float(line.split(":")[1].strip())
            if "Average Tonnage:" in line:
                # Remove commas "1,000,000"
                stats['tonnage'] = float(line.split(":")[1].strip().replace(",", ""))
    
    return stats.get('survivors', 0), stats.get('tonnage', 0)

def main():
    print("Regenerating comparison_summary.png...")
    
    results = {}
    
    # 1. Load Legacy SCN1-4 and Mods
    legacy_scens = ["SCN1", "SCN1_mod", "SCN2", "SCN2_mod", "SCN3", "SCN3_mod", "SCN4", "SCN4_mod"]
    base_dir = "sim_outputs"
    
    for scn in legacy_scens:
        summary_path = os.path.join(base_dir, scn, "run_summary.txt")
        surv, ton = parse_run_summary(summary_path)
        print(f"Loaded {scn}: Surv={surv:.1f}, Ton={ton:,.0f}")
        
        results[scn] = {
            "survivors": surv,
            "tonnage": ton,
            "tonnage_std": 0 # Legacy summary didn't have std dev easily accessible without re-parsing raw logs
        }
        
    # 2. Load NEW SCN5-8 from CSV
    csv_path = "fast_batch_results.csv"
    if os.path.exists(csv_path):
        with open(csv_path, 'r') as f:
            reader = csv.DictReader(f)
            for row in reader:
                scn = row['Scenario']
                surv = float(row['Mean_Survivors'])
                ton = float(row['Mean_Tonnage'])
                std = float(row['StdDev_Tonnage'])
                
                print(f"Loaded {scn} (New): Surv={surv:.1f}, Ton={ton:,.0f}")
                
                results[scn] = {
                    "survivors": surv,
                    "tonnage": ton,
                    "tonnage_std": std
                }
    else:
        print("Error: fast_batch_results.csv not found!")
        return

    # 3. Plot
    # We need to ensure 'results' matches the structure expected by plot_comparison_chart
    # plot_comparison_chart expects: results[scn]["survivors"], ["tonnage"], ["tonnage_std"]
    
    # Check if we have all 8
    scens = sorted(list(results.keys()))
    print(f"Plotting for: {scens}")
    
    plot_comparison_chart(results)
    print("Saved comparison_summary.png")

if __name__ == "__main__":
    main()
