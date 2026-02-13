import numpy as np
from scipy.stats import binom
import json

def get_expected_distributions():
    """
    Calculates expected binomial PMFs for each scenario.
    Returns: dict {SCN: {Day: {Type: {0: p, 1: p, 2: p, 3+: p}}}}
    """
    
    # 1. Base Probabilities (Mean of Low/High)
    missile_base = {
        1: (0.04+0.06)/2, 2: (0.02+0.03)/2, 3: (0.03+0.05)/2, 4: (0.05+0.07)/2
    } # 0.05, 0.025, 0.04, 0.06
    
    bomber_base = {
        1: (0.02+0.03)/2, 2: (0.02+0.03)/2, 3: (0.03+0.05)/2, 4: (0.07)/2 
        # Day 4: 0.06-0.08 -> 0.07
    }
    
    sub_base = {
        1: (0.03+0.06)/2, 2: (0.02+0.04)/2, 3: (0.02+0.04)/2, 4: (0.07)/2
    } # 0.045, 0.03, 0.03, 0.07

    # 2. Define N and P logic per Scenario Group
    
    # helper for binom
    def calc_binom_struct(n, p):
        # Calculate P(X=0), P(X=1), P(X=2)
        p0 = binom.pmf(0, n, p)
        p1 = binom.pmf(1, n, p)
        p2 = binom.pmf(2, n, p)
        p3plus = 1.0 - (p0 + p1 + p2)
        dist = {0: p0, 1: p1, 2: p2, "3+": p3plus}
        return {"dist": dist, "n": n, "p": p}

    results = {}
    
    # --- SCN1 - SCN4 (Convoy Mode) ---
    convoy_scens = {
        "SCN1": {"N_surf": 8, "N_sub": 5}, 
        "SCN1_mod": {"N_surf": 8, "N_sub": 5},
        "SCN2": {"N_surf": 9, "N_sub": 5}, 
        "SCN2_mod": {"N_surf": 9, "N_sub": 5},
        "SCN3": {"N_surf": 8, "N_sub": 5},
        "SCN3_mod": {"N_surf": 8, "N_sub": 5},
        "SCN4": {"N_surf": 9, "N_sub": 5}, 
        "SCN4_mod": {"N_surf": 9, "N_sub": 5},
    }
    
    for scn, params in convoy_scens.items():
        results[scn] = {}
        n_surf = params["N_surf"]
        n_sub = params["N_sub"]
        
        for day in range(1, 5):
            results[scn][day] = {}
            
            # [USER REQUEST] SCN1 and SCN3: Use Coupled Logic
            if scn in ["SCN1", "SCN3", "SCN1_mod", "SCN3_mod"]:
                p_m_raw = missile_base[day]
                p_b_raw = bomber_base[day]
                p_trigger = p_m_raw + p_b_raw - (p_m_raw * p_b_raw)
                
                results[scn][day]["Missile"] = calc_binom_struct(n_surf, p_trigger)
                results[scn][day]["Bomber"] = calc_binom_struct(n_surf, p_trigger)
            else:
                results[scn][day]["Missile"] = calc_binom_struct(n_surf, missile_base[day])
                results[scn][day]["Bomber"] = calc_binom_struct(n_surf, bomber_base[day])
            
            results[scn][day]["Submarine"] = calc_binom_struct(n_sub, sub_base[day])

    # --- SCN5 - SCN6 (Distributed 50) ---
    dist_50_scens = ["SCN5", "SCN6"]
    n_surf_50 = 56
    mod_50 = 5.0
    n_sub_dist = 5
    
    for scn in dist_50_scens:
        results[scn] = {}
        for day in range(1, 5):
            results[scn][day] = {}
            
            p_m_raw = missile_base[day] / mod_50
            p_b_raw = bomber_base[day] / mod_50
            p_trigger = p_m_raw + p_b_raw - (p_m_raw * p_b_raw)
            
            results[scn][day]["Missile"] = calc_binom_struct(n_surf_50, p_trigger)
            results[scn][day]["Bomber"] = calc_binom_struct(n_surf_50, p_trigger)
            
            # [UPDATED] Submarine: Per-Ship Roll with ASW Suppression (0.08)
            # N = Number of Ships
            # P = (Base / Modifier) * (1 - Suppression)
            p_sub_raw = sub_base[day] / mod_50
            p_sub_net = p_sub_raw * (1.0 - 0.08)
            
            results[scn][day]["Submarine"] = calc_binom_struct(n_surf_50, p_sub_net)
            
    # --- SCN7 - SCN8 (Distributed 150) ---
    dist_150_scens = ["SCN7", "SCN8"]
    n_surf_150 = 156
    mod_150 = 15.0
    
    for scn in dist_150_scens:
        results[scn] = {}
        for day in range(1, 5):
            results[scn][day] = {}
            
            p_m_raw = missile_base[day] / mod_150
            p_b_raw = bomber_base[day] / mod_150
            p_trigger = p_m_raw + p_b_raw - (p_m_raw * p_b_raw)
            
            results[scn][day]["Missile"] = calc_binom_struct(n_surf_150, p_trigger)
            results[scn][day]["Bomber"] = calc_binom_struct(n_surf_150, p_trigger)
            
            # [UPDATED] Submarine: Per-Ship Roll with ASW Suppression (0.08)
            p_sub_raw = sub_base[day] / mod_150
            p_sub_net = p_sub_raw * (1.0 - 0.08)
            
            results[scn][day]["Submarine"] = calc_binom_struct(n_surf_150, p_sub_net)
    


    return results

def main():
    expected = get_expected_distributions()
    output_file = "Binomial Attack Analysis/expected_distributions.json"
    
    # Convert numpy types to float for JSON serialization
    # Recursive helper
    def clean(obj):
        if isinstance(obj, dict): return {k: clean(v) for k, v in obj.items()}
        if isinstance(obj, np.float64): return float(obj)
        return obj
        
    expected = clean(expected)

    with open(output_file, "w") as f:
        json.dump(expected, f, indent=4)
        
    print(f"Saved expected data to {output_file}")

if __name__ == "__main__":
    main()
