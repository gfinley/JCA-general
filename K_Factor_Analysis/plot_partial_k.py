
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker

# Data from Simulation Output (K=1 to 5, 1000 Runs)
# K     | Survivors       | Tonnage         | ASCM Loss/Day   | ASBM Loss/Day   
data = [
    (1, 116.21, 1154220, 3.50, 4.07),
    (2, 117.45, 1159120, 3.49, 4.03),
    (3, 118.34, 1160200, 3.56, 3.93),
    (4, 119.69, 1165910, 3.59, 3.87),
    (5, 120.86, 1169270, 3.64, 3.78)
]

ks = [d[0] for d in data]
survs = [d[1] for d in data]
tonnage = [d[2] for d in data]
ascm_loss = [d[3] for d in data]
asbm_loss = [d[4] for d in data]

# Plot 1: Tonnage & Survivors
fig, ax1 = plt.subplots(figsize=(10, 6))
color = 'tab:green'
ax1.set_xlabel('Number of Clusters (K)')
ax1.set_ylabel('Average Tonnage Delivered', color=color, fontweight='bold')
ax1.plot(ks, tonnage, color=color, marker='s', linestyle='-', linewidth=2, label='Tonnage')
ax1.tick_params(axis='y', labelcolor=color)
ax1.grid(True, alpha=0.3)
ax1.get_yaxis().set_major_formatter(ticker.FuncFormatter(lambda x, p: format(int(x), ',')))

ax2 = ax1.twinx()
color = 'tab:blue'
ax2.set_ylabel('Survivors (Count)', color=color)
ax2.plot(ks, survs, color=color, marker='o', linestyle='--', label='Survivors')
ax2.tick_params(axis='y', labelcolor=color)

plt.title('Effect of Fleet Clustering (K) on Defense\n(150 Ships | CSV Tracks | 1000 Runs | K=1-5 High Fidelity)')
plt.xticks(ks)
plt.tight_layout()
plt.savefig("K_Factor_Analysis/tonnage_vs_k_spatial_high_fi.png")
print("Saved tonnage_vs_k_spatial_high_fi.png")

# Plot 2: Losses by Type
plt.figure(figsize=(10, 6))
plt.plot(ks, ascm_loss, marker='^', color='tab:red', linestyle='-', linewidth=2, label='ASCM Losses/Day')
plt.plot(ks, asbm_loss, marker='v', color='tab:orange', linestyle='--', linewidth=2, label='ASBM Losses/Day')

plt.xlabel('Number of Clusters (K)')
plt.ylabel('Average Daily Ship Losses')
plt.title('Average Daily Losses by Weapon Type vs K\n(150 Ships | CSV Tracks | 1000 Runs)')
plt.legend()
plt.grid(True, alpha=0.3)
plt.xticks(ks)
plt.tight_layout()
plt.savefig("K_Factor_Analysis/losses_by_type_spatial_high_fi.png")
print("Saved losses_by_type_spatial_high_fi.png")
