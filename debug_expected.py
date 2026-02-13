
import sys
import os
sys.path.append(os.getcwd())
try:
    from Binomial_Attack_Analysis.calculate_expected import get_expected_distributions
except ImportError:
    # Try local import if running from root
    sys.path.append("Binomial Attack Analysis")
    from calculate_expected import get_expected_distributions

results = get_expected_distributions()

print("--- SCN5 (50 Ships) Day 1 Submarine ---")
dist = results["SCN5"][1]["Submarine"]["dist"]
print(f"P(0): {dist[0]:.4f}")
print(f"P(1): {dist[1]:.4f}")
print(f"P(2): {dist[2]:.4f}")

print("\n--- SCN7 (150 Ships) Day 1 Submarine ---")
dist = results["SCN7"][1]["Submarine"]["dist"]
print(f"P(0): {dist[0]:.4f}")
print(f"P(1): {dist[1]:.4f}")
print(f"P(2): {dist[2]:.4f}")
