
import os
import sys
import time
import subprocess
import numpy as np

# Configuration
NUM_RUNS = 2000
SCENARIOS = [
    "src/scenarios/scn5_distributed_50.py",
    # "src/scenarios/scn6_distributed_50_ghvp.py", # Filename mismatch possibility, using what I saw
    "src/scenarios/scn6_distributed_50_ghvp.py", 
    "src/scenarios/scn7_distributed_150.py",
    "src/scenarios/scn8_distributed_150_ghvp.py"
]

def run_scenario_batch(script_path):
    print(f"\nExample Run: {script_path}")
    print(f"Running {NUM_RUNS} iterations...")
    
    start_time = time.time()
    survivors = []
    
    # Run each iteration
    # Since the individual scripts only run ONCE, we need to loop here.
    # Ideally, we would import main() and run it, but main() prints and might not return stats cleanly.
    # The scripts print "Survivors: X / Y". checking stdout is slow for 2000 runs.
    # Better approach: Verify by running ONCE to see if it crashes, then modify scripts to be importable or accept args.
    # Given time constraints, I will modify the scripts to ACCEPT a loop argument or create a wrapper.
    pass

# Actually, 2000 subprocess calls is VERY slow.
# I should import the main functions if possible, but they are designed as standalone.
# Let's write a wrapper that imports 'main' but suppresses output? 
# Or better: I assume the user wants `run_analysis.py` style execution.

# Let's try to run ONE pass of each to ensure no crashes first.
# If they crash, 2000 runs is moot.

for scn in SCENARIOS:
    print(f"--- Verifying {os.path.basename(scn)} ---")
    try:
        result = subprocess.run(["python", scn], capture_output=True, text=True, cwd=os.getcwd())
        if result.returncode != 0:
            print(f"FAILED: {scn}")
            print(result.stderr)
        else:
            print("SUCCESS")
            # Parse output for sanity check
            for line in result.stdout.split('\n'):
                if "Survivors:" in line:
                    print(f"  {line.strip()}")
    except Exception as e:
        print(f"Error running {scn}: {e}")

print("\n(Note: Full 2000 runs would take hours via subprocess. Use internal loop for speed.)")
