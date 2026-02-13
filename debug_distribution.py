
import sys
import os
sys.path.append(os.getcwd())
from src.fleets import Fleet, Ship
import random

# Mock SCN1_mod behavior
# 1 Fleet, 5 Transports, 30k tons each
# Run 100 times
unique_tonnages = set()
scaled_tonnages = set()

print("Simulating SCN1_mod Logic (1 Fleet x 10 Scale)...")
for i in range(100):
    alive = random.randint(0, 5) # Random outcome
    tonnage = alive * 30000
    scaled = tonnage * 10
    unique_tonnages.add(tonnage)
    scaled_tonnages.add(scaled)

print(f"Unique Base Values: {sorted(list(unique_tonnages))}")
print(f"Unique Scaled Values (Plot Y-Axis): {sorted(list(scaled_tonnages))}")
