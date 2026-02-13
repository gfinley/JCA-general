
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker

# Data from Simulation Output (K=1 to 20, 1000 Runs)
# K     | Survivors       | Tonnage         | ASCM Loss/Day   | ASBM Loss/Day   
data = [
    (1, 116.38, 1156100, 3.50, 4.01),
    (2, 117.54, 1159940, 3.48, 4.02),
    (3, 118.15, 1158220, 3.59, 3.99),
    (4, 119.69, 1165330, 3.60, 3.86),
    (5, 121.32, 1174000, 3.58, 3.69),
    (6, 122.81, 1180660, 3.56, 3.60),
    (7, 124.14, 1186340, 3.55, 3.51),
    (8, 126.00, 1196160, 3.50, 3.34),
    (9, 127.84, 1205960, 3.42, 3.19),
    (10, 129.19, 1209580, 3.42, 3.09),
    (11, 130.84, 1218380, 3.31, 3.04),
    (12, 132.99, 1230980, 3.24, 2.83),
    (13, 134.63, 1237870, 3.14, 2.77),
    (14, 136.40, 1246420, 3.06, 2.65),
    (15, 138.21, 1255100, 2.98, 2.49),
    (16, 140.41, 1267660, 2.90, 2.31),
    (17, 141.89, 1272980, 2.81, 2.25),
    (18, 143.79, 1282330, 2.66, 2.18),
    (19, 145.80, 1292140, 2.57, 2.00),
    (20, 147.59, 1301340, 2.50, 1.89)
]

ks = [d[0] for d in data]
survs = [d[1] for d in data]
# Tonnage isn't plotted in the snippet, but let's extract it if needed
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
# Set limits to maximize visibility
ax2.set_ylim(110, 155)

plt.title('Effect of Fleet Clustering (K) on Defense\n(150 Ships | CSV Tracks | 1000 Runs | K=1-20 High Fidelity)')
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
