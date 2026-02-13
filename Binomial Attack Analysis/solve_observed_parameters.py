import json
import numpy as np
import os

def load_data(obs_path):
    with open(obs_path, 'r') as f: return json.load(f)

def solve_parameters(obs_data):
    """
    Calculates Observed Mean and implied P for each scenario/day/type.
    """
    # Define N for each scenario (Matched with calculate_expected.py)
    scenarios_n = {
        "SCN1": {"Missile": 80, "Bomber": 80, "Submarine": 5},
        "SCN1_mod": {"Missile": 8, "Bomber": 8, "Submarine": 5},
        "SCN2": {"Missile": 90, "Bomber": 90, "Submarine": 5},
        "SCN3": {"Missile": 80, "Bomber": 80, "Submarine": 5},
        "SCN4": {"Missile": 90, "Bomber": 90, "Submarine": 5},
        "SCN5": {"Missile": 56, "Bomber": 56, "Submarine": 5},
        "SCN6": {"Missile": 56, "Bomber": 56, "Submarine": 5},
        "SCN7": {"Missile": 156, "Bomber": 156, "Submarine": 5},
        "SCN8": {"Missile": 156, "Bomber": 156, "Submarine": 5},
    }
    
    # Base Probabilities (for comparison)
    # Mean of Low/High
    base_probs = {
        "Missile": {1: 0.05, 2: 0.025, 3: 0.04, 4: 0.06},
        "Bomber": {1: 0.025, 2: 0.025, 3: 0.04, 4: 0.07},
        "Submarine": {1: 0.045, 2: 0.03, 3: 0.03, 4: 0.07}
    }

    report_lines = []
    report_lines.append("OBSERVED PARAMETER ANALYSIS")
    report_lines.append("===========================")
    
    for scn, days_data in obs_data.items():
        if scn not in scenarios_n: continue
        report_lines.append(f"\n--- {scn} ---")
        
        n_dict = scenarios_n[scn]
        
        for day_str, types_data in days_data.items():
            day = int(day_str)
            
            for t_type, dist in types_data.items(): # dist: {"0": 0.5, "1": 0.2...}
                # Calculate Observed Mean
                # Mean = Sum(k * P(k))
                # Note: "3+" is an issue. If "3+" has significant weight, estimating mean is hard.
                # But typically 3+ is rare. Let's assume 3+ means exactly 3 for lower bound, or 4?
                # Let's use 3.5 as an estimate for "3+".
                
                p0 = dist.get("0", 0.0)
                p1 = dist.get("1", 0.0)
                p2 = dist.get("2", 0.0)
                p3plus = dist.get("3+", 0.0)
                
                # Check sum
                total_p = p0 + p1 + p2 + p3plus
                if abs(total_p - 1.0) > 0.05:
                    # report_lines.append(f"  [WARNING] Prob Sum {total_p:.2f} != 1.0")
                    pass

                mean_obs = (0 * p0) + (1 * p1) + (2 * p2) + (3.5 * p3plus)
                
                # Calculate Implied P
                # Mean = n * p  =>  p = Mean / n
                n = n_dict.get(t_type, 1)
                p_implied = mean_obs / n
                
                # Get Expected P
                p_base = base_probs.get(t_type, {}).get(day, 0.0)
                
                # Apply Constraints/Modifiers to Expected P
                p_expected = p_base
                # Apply Constraints/Modifiers to Expected P
                p_expected = p_base
                
                # [FIX] Coupled Probability for Distributed Scenarios
                if scn in ["SCN5", "SCN6", "SCN7", "SCN8"]:
                     # Calculate Raw Probabilities
                     mod = 5.0 if scn in ["SCN5", "SCN6"] else 15.0
                     
                     if t_type == "Submarine":
                        p_raw = p_base / mod
                        p_expected = 1 - (1 - p_raw)**n_dict[t_type]
                     else:
                        # Coupled Logic: P(Trigger) = P(M) + P(B) - P(M)P(B)
                        # We need base probs for BOTH Missile and Bomber for this day
                        p_m_base = base_probs["Missile"][day]
                        p_b_base = base_probs["Bomber"][day]
                        
                        p_m_raw = p_m_base / mod
                        p_b_raw = p_b_base / mod
                        
                        p_expected = p_m_raw + p_b_raw - (p_m_raw * p_b_raw)
                        
                else:
                     # SCN 1-4 (Standard)
                     pass # p_expected = p_base (already set)
                
                # Ratio
                ratio = p_implied / p_expected if p_expected > 0 else 0
                
                # Report significant deviations
                # Or just report everything table style
                if day == 1: # Header for type
                     pass
                
                report_lines.append(f"  Day {day} {t_type:<10} | N={n:<3} | Mean_Obs={mean_obs:.3f} | P_Imp={p_implied:.5f} | P_Exp={p_expected:.5f} | Ratio={ratio:.2f}")

    return "\n".join(report_lines)

def main():
    obs_file = "Binomial Attack Analysis/observed_distributions.json"
    obs_data = load_data(obs_file)
    
    report = solve_parameters(obs_data)
    
    print(report)
    
    with open("Binomial Attack Analysis/parameter_report.txt", "w") as f:
        f.write(report)

if __name__ == "__main__":
    main()
