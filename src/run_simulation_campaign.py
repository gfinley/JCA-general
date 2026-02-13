
import os
import subprocess
import time

SCENARIOS = [
    "src/scenarios/scn1_baseline.py",
    "src/scenarios/scn2_decoy.py",
    "src/scenarios/scn3_ghvp.py",
    "src/scenarios/scn4_combined.py"
]

def run_campaign():
    print("=== STARTING SIMULATION CAMPAIGN ===")
    start_time = time.time()
    
    for script in SCENARIOS:
        print(f"\n>>> Running {script}...")
        try:
            # Use same python interpreter
            result = subprocess.run(["python", script], check=True, text=True, capture_output=True)
            print(f"SUCCESS: {script}")
            print("-" * 40)
            # Print last 20 lines of output for summary
            lines = result.stdout.split('\n')
            print("\n".join(lines[-20:]))
            print("-" * 40)
            
            # Save full log if needed, or rely on script's logs
            # The script saves to sim_outputs automatically.
            
        except subprocess.CalledProcessError as e:
            print(f"FAILURE: {script} exited with code {e.returncode}")
            print("Output:")
            print(e.stdout)
            print("Error:")
            print(e.stderr)
        except Exception as e:
             print(f"ERROR: Could not run {script}: {e}")

    total_time = time.time() - start_time
    print(f"\n=== CAMPAIGN COMPLETED in {total_time:.2f} seconds ===")

if __name__ == "__main__":
    # Ensure CWD is project root
    # If run from src/, move up?
    # Assuming run from project root: python src/run_simulation_campaign.py
    run_campaign()
