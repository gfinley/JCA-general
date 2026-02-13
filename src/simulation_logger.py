import json
import csv
import os
import datetime
import uuid

class SimulationLogger:
    def __init__(self, scenario_name="General"):
        """
        Initializes the logging system.
        Creates a dedicated folder for the scenario:
          sim_outputs/<ScenarioName>/
             detailed_runs/ (JSON files)
             campaign_summary.csv (Aggregated Stats)
        """
        # Base directory for all simulation outputs
        base_output_dir = "sim_outputs"
        
        # Scenario-specific directory
        self.scenario_dir = os.path.join(base_output_dir, scenario_name)
        
        # Subdirectories
        self.json_dir = os.path.join(self.scenario_dir, "detailed_runs")
        self.csv_file = os.path.join(self.scenario_dir, "campaign_summary.csv")
        
        # 1. Ensure directories exist
        os.makedirs(self.json_dir, exist_ok=True)
        
        # 2. Initialize CSV with headers if it doesn't exist
        if not os.path.exists(self.csv_file):
            with open(self.csv_file, "w", newline="") as f:
                writer = csv.writer(f)
                writer.writerow([
                    "RunID", 
                    "Scenario", 
                    "Timestamp", 
                    "Days_Survived", 
                    "Ships_Started",
                    "Ships_Survived", 
                    "Tonnage_Delivered", 
                    "Total_Threats_Engaged",
                    "SM6_Expended"
                ])

        # Internal state for the current active run
        self.current_run_data = {}
        self.scenario_name = scenario_name

    def start_new_run(self, run_tag=""):
        """
        Resets the logger for a new simulation iteration.
        """
        self.run_id = str(uuid.uuid4())[:8]
        if run_tag:
             # e.g., "Run_a1b2_Distributed"
             full_name = f"{run_tag}"
        else:
             full_name = self.scenario_name

        self.current_run_data = {
            "run_id": self.run_id,
            "scenario": full_name,
            "timestamp": datetime.datetime.now().isoformat(),
            "events": [], # The Audit Trail
            "metadata": {}
        }
        return self.run_id

    def log_engagement(self, day, layer, threat_type, defender_name, weapon_used, outcome, details=""):
        """
        Records a single interaction.
        """
        # (Same as before)
        event = {
            "day": day,
            "layer": layer,
            "threat": str(threat_type),
            "defender": defender_name,
            "weapon": weapon_used,
            "outcome": outcome,
            "details": details
        }
        self.current_run_data["events"].append(event)

    def log_attack(self, day, attack_type):
        """
        Records the start of an attack wave.
        """
        event = {
            "day": day,
            "layer": "Scenario_Event",
            "threat": str(attack_type),
            "defender": "N/A",
            "weapon": "N/A",
            "outcome": "ATTACK_START",
            "details": f"Attack of type {attack_type} initiated"
        }
        self.current_run_data["events"].append(event)

    def save_run(self, fleet_object, current_day):
        """
        Finalizes the run. 
        """
        
        # --- A. Calculate Stats ---
        survivors = fleet_object.get_alive_ships()
        tonnage = fleet_object.get_total_tonnage_delivered()
        ships_started = len(fleet_object.ships)
        ships_survived = len(survivors)
        
        sm6_shots = len([e for e in self.current_run_data["events"] if e['weapon'] == "SM-6"])
        total_threats = len([e for e in self.current_run_data["events"] if e['outcome'] in ["INTERCEPT", "MISS", "HIT_SHIP"]])

        # --- B. Write JSON (The "Glass Box" Audit) ---
        json_filename = os.path.join(self.json_dir, f"Run_{self.run_id}.json")
        
        # Add stats to the JSON structure
        self.current_run_data["stats"] = {
            "days_survived": current_day,
            "ships_survived": ships_survived,
            "tonnage_delivered": tonnage
        }

        with open(json_filename, "w") as f:
            json.dump(self.current_run_data, f, indent=2)

        # --- C. Append CSV (The Statistical Appendix) ---
        with open(self.csv_file, "a", newline="") as f:
            writer = csv.writer(f)
            writer.writerow([
                self.run_id,
                self.current_run_data["scenario"],
                self.current_run_data["timestamp"],
                current_day,
                ships_started,
                ships_survived,
                tonnage,
                total_threats,
                sm6_shots
            ])
            
        print(f"Run {self.run_id} Complete. Logs saved to {self.scenario_dir}")

    def get_log(self):
        """Returns the current list of events."""
        return self.current_run_data.get("events", [])
    
    def get_output_dir(self):
        return self.scenario_dir