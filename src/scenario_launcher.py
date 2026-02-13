import sys
import os
import random

# Adds the parent directory to the path so we can import src
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.fleets import Fleet, Ship
from src.generate_threats import generate_attack_dev
from src.engagement_engine import EngagementEngine
from src.simulation_logger import SimulationLogger
from src.ground_truth import InterceptCalculator

class SimpleMissile: # Assuming generate_threats returns strings, we might not need this anymore if we just use dicts
    pass 

class ScenarioLauncher:
    def __init__(self):
        self.fleet = Fleet("SNC_Task_Force")
        
        # Initialize Services
        self.logger = SimulationLogger()
        self.run_id = self.logger.start_new_run("Scenario_A_Convoy")
        self.calc = InterceptCalculator()
        
        self.engine = EngagementEngine(self.calc, self.logger)
        
        self.build_scenario_fleet()

    def build_scenario_fleet(self):
        print("Building Fleet: 2 DDG, 1 LCS, 5 Transports...")
        # 1. 2 Destroyers
        self.fleet.add_ship(Ship("DDG_1", "DDG", x=0, y=10))
        self.fleet.add_ship(Ship("DDG_2", "DDG", x=0, y=-10))
        
        # 2. 1 LCS
        self.fleet.add_ship(Ship("LCS_1", "LCS", x=5, y=0))
        
        # 3. 5 Transports
        # Formation: Line astern protected in center
        for i in range(1, 6):
            self.fleet.add_ship(Ship(f"Supply_{i}", "Transport", x=-10 + (i*5), y=0))

    def run_simulation(self):
        print(f"Starting 4-Day Campaign (RunID: {self.run_id})...")
        
        for day in range(1, 5):
            print(f"\n=== DAY {day} ===")
            
            # Generate Daily Threats
            # Returns: [num_attacks, [list_of_payloads]]
            result = generate_attack_dev(day)
            num_attacks = result[0]
            
            if num_attacks == 0:
                print("  No threats detected.")
                continue
                
            payloads = result[1]
            print(f"  Incoming Attacks: {num_attacks}")
            
            # The engine expects a list of threats.
            # generate_attack_dev returns list of lists of strings (waves).
            # We should pass this structure to engine.resolve_salvo?
            # resolve_salvo handles [num, [payloads]] format now? 
            # My updated EngagementEngine handles [num, [payloads]] format internally.
            
            self.engine.resolve_salvo(self.fleet, result, day)
                
            # Print Engine Logs
            daily_events = [e for e in self.logger.get_log() if e['day'] == day]
            if daily_events:
                print(f"  Combat Log ({len(daily_events)} events):")
                for entry in daily_events:
                    print(f"    {entry['outcome']}: {entry['defender']} vs {entry['threat']} ({entry['weapon']})")
            else:
                print("  No effective engagements.")

            # Status Check
            survivors = len(self.fleet.get_alive_ships())
            print(f"  Fleet Status: {survivors}/8 Ships Active")
            
        self.logger.save_run(self.fleet, 4)

            
class SimpleMissile:
    def __init__(self, threat_type, target_id, x, y):
        self.id = f"{threat_type}_{random.randint(1000,9999)}"
        self.threat_type = threat_type
        self.target_id = target_id
        self.x = x
        self.y = y
        self.is_intercepted = False
        self.source_x = x # For spatial engine compat
        self.source_y = y

import random

if __name__ == "__main__":
    launcher = ScenarioLauncher()
    launcher.run_simulation()
