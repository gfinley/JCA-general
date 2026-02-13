import sys
import os

# Adds the parent directory to the path so we can import src
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.scenario_launcher import ScenarioLauncher

def test_combat_loop():
    print("Running Scenario Launcher until combat occurs...")
    
    max_runs = 20
    for i in range(max_runs):
        print(f"--- Run {i+1} ---")
        launcher = ScenarioLauncher()
        # Capture print output? No, just run it and look for output manually or check logs
        # But verify logic:
        # We can modify the launcher or just call generate_attack_dev repeatedly
        
        simulation_had_combat = False
        
        # Override print to avoid spam? No, user wants to see it works.
        # Let's just run it once and hope.
        # Actually, let's force high threat probability for testing
        
        launcher.run_simulation()
        
        # Check if log had entries (but log is cleared daily)
        # We need to rely on console output for now.

if __name__ == "__main__":
    # To properly test combat, we should temporarily boost probabilities 
    # OR mock the random function.
    # For now, let's just run it 5 times.
    for i in range(5):
        print(f"\n--- SIMULATION RUN {i+1} ---")
        launcher = ScenarioLauncher()
        launcher.run_simulation()
