import json
import matplotlib.pyplot as plt
import numpy as np
import os

def load_data(obs_path, exp_path):
    with open(obs_path, 'r') as f: obs = json.load(f)
    with open(exp_path, 'r') as f: exp = json.load(f)
    return obs, exp

def plot_comparison(obs, exp, output_dir):
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)

    scenarios = list(obs.keys())
    threat_types = ["Missile", "Bomber", "Submarine"]
    days = ["1", "2", "3", "4"]
    
    for scn in scenarios:
        fig, axes = plt.subplots(3, 4, figsize=(20, 12))
        fig.suptitle(f"Attack Distribution Comparison: {scn}", fontsize=16)
        
        for i, t_type in enumerate(threat_types):
            for j, day in enumerate(days):
                ax = axes[i, j]
                
                # Get Data
                try:
                    obs_data = obs[scn][day][t_type] 
                    exp_obj = exp[scn][day][t_type]
                except KeyError:
                    ax.text(0.5, 0.5, "No Data", ha='center')
                    continue
                
                # Extract Exp Data
                exp_dist = exp_obj.get("dist", {})
                exp_n = exp_obj.get("n", "?")
                exp_p = exp_obj.get("p", "?")
                
                # Categories
                categories = ["0", "1", "2", "3+"]
                
                # Helper
                def get_val(d, k):
                    val = d.get(str(k))
                    if val is not None: return val
                    return 0.0

                # Observed Vals
                obs_vals = [get_val(obs_data, k) for k in categories]
                
                # Expected Vals
                exp_vals = [get_val(exp_dist, k) for k in categories if k != "3+"]
                exp_vals.append(exp_dist.get("3+", 0.0))
                
                x = np.arange(len(categories))
                width = 0.35
                
                # Plot Observed (Bars)
                ax.bar(x - width/2, obs_vals, width, label='Observed', color='skyblue', alpha=0.7)
                
                # Plot Expected (Red Line)
                if isinstance(exp_p, (float, int)):
                    lbl_exp = f"Expected (n={exp_n}, p={exp_p:.4f})"
                else:
                    lbl_exp = f"Expected (n={exp_n})"
                    
                ax.plot(x, exp_vals, label=lbl_exp, color='red', marker='o', linewidth=2, linestyle='--')
                
                # Formatting
                ax.set_xticks(x)
                ax.set_xticklabels(categories)
                ax.set_ylim(0, 1.0)
                
                if i == 0: ax.set_title(f"Day {day}")
                if j == 0: ax.set_ylabel(f"{t_type}\nProbability")
                
                # Legend in each plot
                ax.legend(fontsize=8, loc='upper right')
                
        plt.tight_layout(rect=[0, 0.03, 1, 0.95])
        out_path = os.path.join(output_dir, f"binomial_check_{scn}.png")
        plt.savefig(out_path)
        plt.close()
        print(f"Generated {out_path}")

def main():
    obs_file = "Binomial Attack Analysis/observed_distributions.json"
    exp_file = "Binomial Attack Analysis/expected_distributions.json"
    output_dir = "Binomial Attack Analysis/plots"
    
    obs, exp = load_data(obs_file, exp_file)
    plot_comparison(obs, exp, output_dir)

if __name__ == "__main__":
    main()
