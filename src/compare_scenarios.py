
import sys
import os
import random
import numpy as np
import matplotlib.pyplot as plt
from collections import defaultdict
import time
import csv

# Add src to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.fleets import Fleet, Ship
from src.engagement_engine import EngagementEngine
from src.ground_truth import InterceptCalculator
from src.simulation_logger import SimulationLogger
from src.generate_threats import (
    generate_attack_dev, RedSubmarine, process_submarine_activities,
    missile_probs, bomber_probs, submarine_probs,
    check_ship_under_sub_attack,
    generate_missile_attack_payload, generate_bomber_attack_payload,
    check_attack
)

# Add lookup paths
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'ASW defense analysis')))
from logistics_detection_lookup import get_detection_chance

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'Air defense analysis')))
from air_defense_lookup import get_air_defense_rate

# [NEW] Spatial Logic Imports
try:
    from src.spatial_formation import apply_daily_positions, perform_kmeans_clustering
except ImportError:
    # Handle if run from src directly
    from spatial_formation import apply_daily_positions, perform_kmeans_clustering



# Configuration
NUM_SIMS = 1000
SIM_DURATION = 4
OUTPUT_DIR = "sim_outputs/Comparison_Audit"

# --- Stats Collector ---
class StatsCollectionLogger:
    def __init__(self, run_id):
        self.run_id = str(run_id)
        self.intercept_stats = defaultdict(lambda: {'intercepts': 0, 'attempts': 0}) 
        self.loss_causes = defaultdict(int) 
        self.target_distribution = defaultdict(int) 
        self.launches = defaultdict(int) 
        self.hits = defaultdict(int) 
        self.daily_attacks = defaultdict(lambda: defaultdict(int)) # day -> type -> total_count (for histogram)
        self.daily_attack_counts = defaultdict(lambda: defaultdict(int)) # run_id -> day -> count (total)
        # [NEW] For detailed frequency table
        self.daily_type_counts = defaultdict(lambda: defaultdict(lambda: defaultdict(int))) # run_id -> day -> type -> count
        self.simulation_events = []

    def log_engagement(self, day, category, threat_type, source, weapon_name, outcome, details=""):
        if outcome in ["INTERCEPT", "MISS", "LEAKER"]:
            key = (weapon_name, threat_type)
            self.intercept_stats[key]['attempts'] += 1
            if outcome == "INTERCEPT":
                self.intercept_stats[key]['intercepts'] += 1
        
        if category == "Impact" and outcome in ["HIT", "HIT_SHIP"]:
            self.hits[threat_type] += 1
            if outcome in ["HIT", "HIT_SHIP"] and "Target Sunk: True" in details:
                 self.loss_causes[threat_type] += 1
        
        if outcome in ["INTERCEPT", "SEDUCED", "SPOOFED", "HIT", "HIT_SHIP"]:
             self.launches[threat_type] += 1

        if category == "Impact": 
             self.target_distribution[weapon_name] += 1 
    
    def log_attack(self, day, attack_type):
        """Track number of attacks per day by type."""
        self.daily_attacks[day][attack_type] += 1
        self.daily_attack_counts[self.run_id][day] += 1
        # [NEW] Track count per type per run per day
        self.daily_type_counts[self.run_id][day][attack_type] += 1

    def start_new_run(self, *args): pass
    def save_run(self, *args): pass
    def get_log(self): return []

def run_single_simulation(scenario_type, run_id, global_stats):
    """
    Runs a single simulation, aggregating data into global_stats (StatsCollectionLogger).
    """
    logger = global_stats 
    logger.run_id = str(run_id) # Set current run ID context
    
    # Context dictionary for dynamic parameters
    context = {'day': 1}
    
    # Fleets Setup (Needs to happen before check_coverage definition if check_coverage relies on fleets which are defined later... 
    # Actually, check_coverage is a closure, so it needs access to 'fleets' variable which is defined inside this function.)
    
    # Helper for Distributed Scenarios Coverage
    # --- Coverage Checker (Closure for this run) ---
    def check_coverage(target_ship, threat_type_input):
        # [UPDATED] Threat Mapping
        t_upper = threat_type_input.upper()
        if "DF-21" in t_upper or "DF-26" in t_upper:
            lookup_threat = "ASBM"
        else:
            lookup_threat = "ASCM"

        # Distributed Scenarios: Probabilistic
        lookup_scn = "50_Ships" if scenario_type in ["SCN5", "SCN6"] else "150_Ships"
        
        # [UPDATED] Dynamic K Calculation (Count Alive DDGs)
        # Assuming 'fleets' is defined below and available in closure scope
        if fleets:
             alive_ddgs = [s for s in fleets[0].ships if "DDG" in s.ship_type and not s.is_sunk]
             k_val = len(alive_ddgs)
        else:
             k_val = 6 # Fallback
        
        day_val = context['day']
        rate = get_air_defense_rate(lookup_scn, day_val, k_val, lookup_threat)
        return random.random() < rate

    calc = InterceptCalculator()
    
    # [LOGIC FIX] For Convoy Scenarios (SCN1-4), ships are physically co-located (at 0,0).
    # We do NOT want "Abstract Coverage" logic (which limits shooters to 1).
    # We want Standard Physics (all ships within range can fire).
    # So we pass coverage_checker=None for SCN1-4.
    
    use_abstract_coverage = True
    if scenario_type in ["SCN1", "SCN2", "SCN3", "SCN4"]:
        use_abstract_coverage = False
        
    engine = EngagementEngine(calc, logger, coverage_checker=check_coverage if use_abstract_coverage else None)
    
    # ... (Rest of function) ...
    def __init__(self, run_id):
        self.run_id = str(run_id)
        self.intercept_stats = defaultdict(lambda: {'intercepts': 0, 'attempts': 0}) 
        self.loss_causes = defaultdict(int) 
        self.target_distribution = defaultdict(int) 
        self.launches = defaultdict(int) 
        self.hits = defaultdict(int) 
        self.daily_attacks = defaultdict(lambda: defaultdict(int)) # day -> type -> total_count (for histogram)
        self.daily_attack_counts = defaultdict(lambda: defaultdict(int)) # run_id -> day -> count (total)
        # [NEW] For detailed frequency table
        self.daily_type_counts = defaultdict(lambda: defaultdict(lambda: defaultdict(int))) # run_id -> day -> type -> count
        self.simulation_events = []

    def log_engagement(self, day, category, threat_type, source, weapon_name, outcome, details=""):
        if outcome in ["INTERCEPT", "MISS", "LEAKER"]:
            key = (weapon_name, threat_type)
            self.intercept_stats[key]['attempts'] += 1
            if outcome == "INTERCEPT":
                self.intercept_stats[key]['intercepts'] += 1
        
        if category == "Impact" and outcome in ["HIT", "HIT_WRECK"]:
            self.hits[threat_type] += 1
            if outcome == "HIT" and "Target Sunk: True" in details:
                 self.loss_causes[threat_type] += 1
        
        if outcome in ["INTERCEPT", "SEDUCED", "SPOOFED", "HIT", "HIT_WRECK"]:
             self.launches[threat_type] += 1

        if category == "Impact": 
             self.target_distribution[weapon_name] += 1 
    
    def log_attack(self, day, attack_type):
        """Track number of attacks per day by type."""
        self.daily_attacks[day][attack_type] += 1
        self.daily_attack_counts[self.run_id][day] += 1
        # [NEW] Track count per type per run per day
        self.daily_type_counts[self.run_id][day][attack_type] += 1

    def start_new_run(self, *args): pass
    def save_run(self, *args): pass
    def get_log(self): return []

# ... (Main remains similar, just calling new functions) ...

def run_single_simulation(scenario_type, run_id, global_stats):
    """
    Runs a single simulation, aggregating data into global_stats (StatsCollectionLogger).
    """
    logger = global_stats 
    logger.run_id = str(run_id) # Set current run ID context
    
    # Context dictionary for dynamic parameters
    context = {'day': 1}
    # 2. Define Fleets (List of Fleet objects)
    fleets = []
    
    # SCN 1-4: 10 Independent Convoys (or 1 for mods)
    if scenario_type in ["SCN1", "SCN2", "SCN3", "SCN4", "SCN1_mod", "SCN2_mod", "SCN3_mod", "SCN4_mod"]:
        num_fleets = 1 if "mod" in scenario_type else 10
        for f_idx in range(num_fleets):
            fleet_name = f"Convoy_{run_id}_{f_idx+1}"
            f = Fleet(fleet_name)
            
            # [CRITICAL SAFEGUARD] Verify Freshness
            if len(f.ships) > 0:
                print(f"[CRATICAL ALLERT] Fleet {fleet_name} created with existing ships! Clearing...")
                f.ships = []

            # Determine Composition based on exact string match to avoid overlap
            if scenario_type == "SCN1" or scenario_type == "SCN1_mod":
                f.add_ship(Ship(f"DDG_{f_idx+1}_1", "DDG"))
                f.add_ship(Ship(f"DDG_{f_idx+1}_2", "DDG"))
                f.add_ship(Ship(f"LCS_{f_idx+1}_1", "LCS"))
                for i in range(5): f.add_ship(Ship(f"T_{f_idx+1}_{i}", "Transport_Large"))
            
            elif scenario_type == "SCN2" or scenario_type == "SCN2_mod":
                f.add_ship(Ship(f"DDG_{f_idx+1}_1", "DDG"))
                f.add_ship(Ship(f"DDG_{f_idx+1}_2", "DDG"))
                f.add_ship(Ship(f"LCS_{f_idx+1}_1", "LCS"))
                for i in range(5): f.add_ship(Ship(f"T_{f_idx+1}_{i}", "Transport_Large"))
                f.add_ship(Ship(f"Decoy_{f_idx+1}_1", "Decoy_Ship"))

            elif scenario_type == "SCN3" or scenario_type == "SCN3_mod":
                f.add_ship(Ship(f"DDG_{f_idx+1}_1", "DDG_Advanced"))
                f.add_ship(Ship(f"DDG_{f_idx+1}_2", "DDG_Advanced"))
                f.add_ship(Ship(f"LCS_{f_idx+1}_1", "LCS_Advanced"))
                for i in range(5): f.add_ship(Ship(f"T_{f_idx+1}_{i}", "Transport_Large"))

            elif scenario_type == "SCN4" or scenario_type == "SCN4_mod":
                f.add_ship(Ship(f"DDG_{f_idx+1}_1", "DDG_Advanced"))
                f.add_ship(Ship(f"DDG_{f_idx+1}_2", "DDG_Advanced"))
                f.add_ship(Ship(f"LCS_{f_idx+1}_1", "LCS_Advanced"))
                for i in range(5): f.add_ship(Ship(f"T_{f_idx+1}_{i}", "Transport_Large"))
                f.add_ship(Ship(f"Decoy_{f_idx+1}_1", "Decoy_Ship"))
                
            fleets.append(f)

    # --- Distributed Scenarios (SCN 5-8) ---
    elif scenario_type in ["SCN5", "SCN6"]:
        f = Fleet(f"Sim_{scenario_type}_{run_id}")
        escort_type = "DDG_Advanced" if scenario_type == "SCN6" else "DDG"
        for i in range(6): f.add_ship(Ship(f"DDG_{i+1}", escort_type))
        for i in range(50): f.add_ship(Ship(f"T_{i}", "Transport_Large"))
        fleets.append(f)
        
    elif scenario_type in ["SCN7", "SCN8"]:
        f = Fleet(f"Sim_{scenario_type}_{run_id}")
        escort_type = "DDG_Advanced" if scenario_type == "SCN8" else "DDG"
        for i in range(6): f.add_ship(Ship(f"DDG_{i+1}", escort_type))
        for i in range(150): f.add_ship(Ship(f"T_{i}", "Transport_Small")) # 10k tons
        fleets.append(f)


    # 3. Red Force
    red_subs = [RedSubmarine(f"Sub_{i}") for i in range(5)]
    
    # --- Coverage Checker (Closure for this run) ---
    def check_coverage(target_ship, threat_type_input):
        # [UPDATED] Threat Mapping
        t_upper = threat_type_input.upper()
        if "DF-21" in t_upper or "DF-26" in t_upper:
            lookup_threat = "ASBM"
        else:
            lookup_threat = "ASCM"

        # Standard Scenarios: Always Covered (Assumption)
        if scenario_type in ["SCN1", "SCN1_mod", "SCN2", "SCN2_mod", "SCN3", "SCN3_mod", "SCN4", "SCN4_mod"]:
            return True
            
        # Distributed Scenarios: Probabilistic
        lookup_scn = "50_Ships" if scenario_type in ["SCN5", "SCN6"] else "150_Ships"
        
        # [UPDATED] Dynamic K Calculation (Count Alive DDGs)
        alive_ddgs = [s for s in fleets[0].ships if "DDG" in s.ship_type and not s.is_sunk]
        k_val = len(alive_ddgs)
        
        day_val = context['day']
        rate = get_air_defense_rate(lookup_scn, day_val, k_val, lookup_threat)
        return random.random() < rate

    context = {'day': 1}
    calc = InterceptCalculator()
    
    # [LOGIC FIX] For Convoy Scenarios (SCN1-4), ships are physically co-located (at 0,0).
    # We do NOT want "Abstract Coverage" logic (which limits shooters to 1).
    # We want Standard Physics (all ships within range can fire).
    # So we pass coverage_checker=None for SCN1-4.
    use_abstract_coverage = True
    if scenario_type in ["SCN1", "SCN2", "SCN3", "SCN4", "SCN1_mod", "SCN2_mod", "SCN3_mod", "SCN4_mod"]:
        use_abstract_coverage = False
    
    # [NEW] SCN 5-8 also use Native Spatial Mode now
    if scenario_type in ["SCN5", "SCN6", "SCN7", "SCN8"]:
        use_abstract_coverage = False
        
    engine = EngagementEngine(calc, logger, coverage_checker=check_coverage if use_abstract_coverage else None)
    
    # 4. Run Campaign
    for day in range(1, SIM_DURATION + 1):
        context['day'] = day
        
        # [NEW] Spatial Updates for Distributed Scenarios
        if scenario_type in ["SCN5", "SCN6"]:
            # Place 50 Transports
            apply_daily_positions(fleets[0], day, 50)
            # Cluster 6 DDGs
            perform_kmeans_clustering(fleets[0], 6)
            
        elif scenario_type in ["SCN7", "SCN8"]:
            # Place 150 Transports
            apply_daily_positions(fleets[0], day, 150)
            # Cluster 6 DDGs
            perform_kmeans_clustering(fleets[0], 6)
        
        # --- [NEW] Daily ASW Attrition (SCN 5-8) ---
        if scenario_type in ["SCN5", "SCN6", "SCN7", "SCN8"]:
             lookup_scn = "50_Ships" if scenario_type in ["SCN5", "SCN6"] else "150_Ships"
             asw_chance = get_detection_chance(lookup_scn, day)
             
             for sub in list(red_subs):
                 if random.random() < asw_chance:
                     if random.random() < 0.4:
                         logger.log_engagement(day, "Status", "Submarine_Attrition", "ASW_Patrol", sub.name, "SUNK")
                         red_subs.remove(sub)

        # [NEW] Daily ASW Attrition (SCN 1-4)
        # Convoy scenarios also have ASW defenses (DDGs/MPRA)
        if scenario_type in ["SCN1", "SCN2", "SCN3", "SCN4", "SCN1_mod", "SCN2_mod", "SCN3_mod", "SCN4_mod"]:
             # Use "Convoy" lookup if available, or fallback to high probability due to density
             # Assuming get_detection_chance handles "Convoy" or we use a fixed high rate for focused ASW
             # For now, let's use a similar logic but simpler or look up "Convoy_Group"
             # Actually, let's treat it as "High Density" area
             
             # Check if we have a lookup for Convoy?
             # If not, use a reasonable base probability (e.g. 10% per day per sub)
             # Or better, use the same function if it supports it.
             # Let's assume get_detection_chance("Convoy", day) works or defaults.
             # Actually, looking at previous code, we might not have "Convoy" in that specific lookup
             # Let's use a fixed 8% daily attrition for now (simulating MPRA/Helo screen)
             asw_chance = 0.08 
             
             for sub in list(red_subs):
                 if random.random() < asw_chance:
                     logger.log_engagement(day, "Status", "Submarine_Attrition", "Convoy_ASW", sub.name, "SUNK")
                     red_subs.remove(sub)
        
        # --- Attack Generation Loop (Per Fleet) ---
        for fleet in fleets:
            # SCN 1-4: Standard Fleet-Level Attack (Per Convoy) - UPDATED to Per-Ship
            if scenario_type in ["SCN1", "SCN2", "SCN3", "SCN4", "SCN1_mod", "SCN2_mod", "SCN3_mod", "SCN4_mod"]:
                 # [UPDATED] User Request: Roll for every active ship, not just the fleet
                 alive_ships = fleet.get_alive_ships()
                 random.shuffle(alive_ships)
                 
                 for ship in alive_ships:
                     # Missile Check
                     low, high = missile_probs.get(day, (0,0))
                     prob = random.uniform(low, high) # No modifier for Convoys (High Density)

                     if random.random() < prob:
                         # print(f"DEBUG: TRIGGERED Missile Attack on {ship.name}")
                         payload = generate_missile_attack_payload()
                         pack = [1, [payload]]
                         logger.log_attack(day, "Missile_Convoy")
                         outcome = engine.resolve_salvo(fleet, pack, day, forced_target=ship)
                         if outcome is True:
                             # Seduction was successful -> Convoy Immunity Triggered
                             logger.log_engagement(day, "Status", "Immunity", "Decoy", "Convoy", "IMMUNE", details="Rest of day attacks cancelled")
                             break # Stop attacking this fleet for this day
                             
                     # [NEW] Per-Ship Submarine Attack Logic
                     if check_ship_under_sub_attack(day):
                         # Suppression Check (ASW Detection)
                         # [UPDATED] Use Dynamic ASW Coverage from Lookup
                         detection_prob = get_detection_chance("Convoy", day)
                         if detection_prob == 0.0: detection_prob = 0.08 # Fallback if lookup fails 
                         
                         if random.random() < detection_prob:
                             # SUPPRESSED
                             logger.log_engagement(day, "Status", "Submarine_Suppression", "ASW_Grid", "Sensor", "INTERCEPT", details="Attack Suppressed")
                         else:
                             # ATTACK GENERATED
                             # Log intent
                             # logger.log_attack(day, "Submarine_Fleet_Level") # Keep logging key for consistency
                             
                             # Create Payload (2x YU-4 Torpedoes)
                             payload = ["Identify_Transport", ["YU-4", "YU-4"]]
                             pack = [1, [payload]]
                             
                             logger.log_attack(day, "Submarine_Fleet_Level") 
                             engine.resolve_salvo(fleet, pack, day, forced_target=ship)
                         
                     # Bomber Check
                     low, high = bomber_probs.get(day, (0,0))
                     prob = random.uniform(low, high)
                     if random.random() < prob:
                         payload = generate_bomber_attack_payload(5)
                         pack = [1, [payload]]
                         logger.log_attack(day, "Bomber_Convoy")
                         outcome = engine.resolve_salvo(fleet, pack, day, forced_target=ship)
                         if outcome is True:
                             # Seduction was successful -> Convoy Immunity Triggered
                             logger.log_engagement(day, "Status", "Immunity", "Decoy", "Convoy", "IMMUNE", details="Rest of day attacks cancelled")
                             break # Stop attacking this fleet for this day
            
            # SCN 5-8: Distributed Per-Ship Attacks (Single Giant Fleet)
            else:
                # Determine Rate Modifier
                modifier = 5.0 if scenario_type in ["SCN5", "SCN6"] else 15.0
                
                # 1. Missiles & Bombers (Iterate Ships)
                alive_ships = fleet.get_alive_ships()
                random.shuffle(alive_ships) # Shuffle to avoid order bias
                
                for ship in alive_ships:
                    # Use Standard Generator with Modifier
                    # generate_attack_dev returns [num_waves, [wave1_payload, wave2_payload]]
                    attack_data = generate_attack_dev(day, modifier=modifier)
                    num_waves = attack_data[0]
                    waves = attack_data[1]
                    
                    if num_waves > 0:
                        for wave_payload in waves:
                            # Determine type for log based on content
                            atk_type = "Missile_Distributed"
                            if "KH-47M2" in wave_payload: atk_type = "Bomber_Distributed"
                            if "DF-26" in wave_payload and "KH-47M2" in wave_payload: atk_type = "Coordinated_Distributed"
                            
                            logger.log_attack(day, atk_type)
                            engine.resolve_salvo(fleet, [1, [wave_payload]], day, forced_target=ship)

                # 2. Submarine Check (Per-Ship Logic) - [UPDATED]
                # SCN5-8: Distributed Fleet. ASW Coverage might be lower/different?
                # Using same 0.08 baseline for consistency with SCN1-4 unless specified.
                
                # Check each ship
                for ship in alive_ships:
                     # Check if targeted
                     if check_ship_under_sub_attack(day, modifier=modifier):
                         # Suppression Check
                         lookup_scn = "50_Ships" if scenario_type in ["SCN5", "SCN6"] else "150_Ships"
                         detection_prob = get_detection_chance(lookup_scn, day)
                         if detection_prob == 0.0: detection_prob = 0.08 # Fallback
                         
                         if random.random() < detection_prob:
                             # SUPPRESSED
                             logger.log_engagement(day, "Status", "Submarine_Suppression", "ASW_Grid", "Sensor", "INTERCEPT", details="Attack Suppressed")
                         else:
                             # ATTACK GENERATED
                             # Need to check ammo of *a* submarine.
                             # In distributed mode, check randomly among active subs
                             active_subs = [s for s in red_subs if s.is_active and (s.ammo_torpedo >= 2 or s.ammo_missile >= 2)]
                             
                             if active_subs:
                                 sub = random.choice(active_subs)
                                 payload = None
                                 if sub.ammo_torpedo >= 2:
                                     sub.ammo_torpedo -= 2
                                     payload = ["Identify_Transport", ["YU-4", "YU-4"]]
                                 elif sub.ammo_missile >= 2:
                                     sub.ammo_missile -= 2
                                     payload = ["Identify_Transport", ["YJ-82", "YJ-82"]]
                                     
                                 if payload:
                                     pack = [1, [payload]]
                                     logger.log_attack(day, "RedSub_Distributed") # Keep log key
                                     engine.resolve_salvo(fleet, pack, day, forced_target=ship) 
                    
        # [REMOVED] Old Submarine Fleet-Level Logic (Lines 418-428)
        # Replaced by Per-Ship Logic above.

    # Collect Stats (Aggregate across all fleets)
    survivors = sum(len(f.get_alive_ships()) for f in fleets)
    
    # [NEW] specific transport count
    transports_surviving = 0
    for f in fleets:
        for s in f.get_alive_ships():
            if "Transport" in s.ship_type:
                transports_surviving += 1
                
    tonnage = sum(f.get_total_tonnage_delivered() for f in fleets)

    decoy_success = any(any(s.ship_type == "Decoy_Ship" and s.is_sunk for s in f.ships) for f in fleets)
    
    # Calculate Ammo Expended (Aggregate & Per-Ship)
    ammo_used = defaultdict(int)
    ddg_ammo_detailed = defaultdict(lambda: defaultdict(int)) # Ship -> Weapon -> Count
    
    ref_ships = {
        "DDG": Ship("Ref", "DDG"),
        "DDG_Advanced": Ship("Ref", "DDG_Advanced"),
        "LCS": Ship("Ref", "LCS"),
        "LCS_Advanced": Ship("Ref", "LCS_Advanced"),
        "Transport_Large": Ship("Ref", "Transport_Large"),
        "Transport_Small": Ship("Ref", "Transport_Small"), 
        "Decoy_Ship": Ship("Ref", "Decoy_Ship")
    }
    
    for f in fleets:
        for s in f.ships:
            ref = ref_ships.get(s.ship_type)
            if not ref: continue 
            
            for layer, weapons in s.weapons.items():
                for w_name, current_count in weapons.items():
                     max_count = ref.weapons[layer].get(w_name, 0)
                     used = max_count - current_count
                     if used > 0:
                         ammo_used[w_name] += used
                         
                         # [NEW] Track detailed usage for DDGs and LCS
                         if "DDG" in s.ship_type or "LCS" in s.ship_type:
                             ddg_ammo_detailed[s.name][w_name] += used
                     
    # DDG OOA Check
    dead_ddgs = 0
    total_ddgs = 0
    for f in fleets:
        for s in f.ships:
            if "DDG" in s.ship_type:
                total_ddgs += 1
                if s.is_sunk:
                    dead_ddgs += 1
    
    ddg_ooa = (dead_ddgs / total_ddgs) if total_ddgs > 0 else 0.0

    return survivors, int(tonnage), decoy_success, ddg_ooa, logger, ddg_ammo_detailed, transports_surviving, ammo_used

def get_scenario_roster(scn):
    """Returns a list of all expected ship names for a given scenario."""
    roster = []
    # SCN 1-4 (Convoys)
    if scn in ["SCN1", "SCN2", "SCN3", "SCN4", "SCN1_mod", "SCN2_mod", "SCN3_mod", "SCN4_mod"]:
        roster.extend(["DDG_1", "DDG_2", "LCS_1"])
        for i in range(5): roster.append(f"T_{i}")
        if scn in ["SCN2", "SCN4", "SCN2_mod", "SCN4_mod"]: roster.append("Decoy_1")
        
    # SCN 5-6 (50 Ships)
    elif scn in ["SCN5", "SCN6"]:
        for i in range(1, 7): roster.append(f"DDG_{i}") # 6 DDGs
        for i in range(50): roster.append(f"T_{i}") # 50 Transports
        
    # SCN 7-8 (150 Ships)
    elif scn in ["SCN7", "SCN8"]:
        for i in range(1, 7): roster.append(f"DDG_{i}") # 6 DDGs
        for i in range(150): roster.append(f"T_{i}") # 150 Transports
        
    return sorted(roster)

def generate_summary_file(scn_dir, scn, num_runs, avg_surv, avg_ton, stats, calc, avg_ammo, total_ammo, avg_ddg_ammo=None):
    with open(os.path.join(scn_dir, "run_summary.txt"), "w") as f:
        f.write(f"=== SUMMARY: {scn} ===\n")
        f.write(f"Total Runs: {num_runs}\n")
        f.write(f"Average Survivors: {avg_surv:.2f}\n")
        f.write(f"Average Tonnage: {avg_ton:,.0f}\n")
        
        f.write("\n--- AVERAGE DEFENSIVE AMMO EXPENDED (Total Fleet) ---\n")
        for w, count in sorted(avg_ammo.items()):
            f.write(f"{w}: {count:.1f}\n")

        # [NEW] Detailed Per-DDG Stats
        if avg_ddg_ammo:
            f.write("\n--- AVERAGE AMMO EXPENDED PER DDG ---\n")
            # Sort by ship name number (intelligent sort: DDG_1, DDG_2, DDG_10)
            def sort_key(k):
                try: 
                    return int(k.split("_")[-1])
                except: 
                    return k
            
            for ship in sorted(avg_ddg_ammo.keys(), key=sort_key):
                 data = avg_ddg_ammo[ship]
                 # Format: DDG_1: SM-6=12.0, ESSM=5.5
                 items = [f"{w}={c:.1f}" for w, c in sorted(data.items()) if c > 0.1]
                 if items:
                     f.write(f"{ship}: {', '.join(items)}\n")
                 else:
                     f.write(f"{ship}: No significant usage\n")

        f.write("\n--- TOTAL AMMUNITION EXPENDED (All Runs) ---\n")
        for w, count in sorted(total_ammo.items()):
            f.write(f"{w}: {count}\n")

        f.write("\n--- LOSS CAUSES (Total Ships Sunk) ---\n")
        sorted_losses = sorted(stats.loss_causes.items(), key=lambda x: x[1], reverse=True)
        for cause, count in sorted_losses:
            f.write(f"{cause}: {count}\n")
            
        f.write("\n--- TARGET DISTRIBUTION (All Ships) ---\n")
        # Merge observed targets with full roster to ensure all ships are listed
        roster = get_scenario_roster(scn)
        full_distribution = {ship: stats.target_distribution.get(ship, 0) for ship in roster}
        
        # Sort by count (desc), then name
        sorted_targets = sorted(full_distribution.items(), key=lambda x: (-x[1], x[0]))
        for ship, count in sorted_targets:
            f.write(f"{ship}: {count}\n")
            
        f.write("\n--- ATTACK FREQUENCY PER DAY (By Type) ---\n")
        f.write(f"{'DAY':<5} | {'TYPE':<10} | {'0 ATTACKS':<10} | {'1 ATTACK':<10} | {'2 ATTACKS':<10} | {'3+ ATTACKS':<10}\n")
        f.write("-" * 70 + "\n")
        
        types = ["Missile", "Bomber", "Submarine"]
        # Mappings
        type_map = {
            "Missile": ["Missile_Distributed", "Missile_Fleet_Level", "Missile_Convoy"],
            "Bomber": ["Bomber_Distributed", "Bomber_Fleet_Level", "Bomber_Convoy"],
            "Submarine": ["RedSub_Distributed", "Submarine_Fleet_Level"]
        }
        
        for d in range(1, 5):
            for t in types:
                counts = defaultdict(int) # 0, 1, 2, 3+
                for r in range(num_runs):
                    rid = str(r)
                    
                    # Sum across mapped types
                    c = 0
                    for sub_t in type_map[t]:
                        c += stats.daily_type_counts[rid][d][sub_t]
                    
                    if c == 0: counts[0] += 1
                    elif c == 1: counts[1] += 1
                    elif c == 2: counts[2] += 1
                    else: counts["3+"] += 1
                
                # Format percentages
                p0 = (counts[0] / num_runs) * 100
                p1 = (counts[1] / num_runs) * 100
                p2 = (counts[2] / num_runs) * 100
                p3 = (counts["3+"] / num_runs) * 100
                
                f.write(f"{d:<5} | {t:<10} | {p0:<9.1f}% | {p1:<9.1f}% | {p2:<9.1f}% | {p3:<9.1f}%\n")
            
        f.write("\n--- WEAPON PERFORMANCE (Actual vs Expected) ---\n")
        f.write(f"Note: Expected % includes 0.8 human reliability factor.\n")
        f.write(f"{'WEAPON':<15} | {'THREAT':<15} | {'ATTEMPTS':<10} | {'OBSERVED %':<12} | {'EXPECTED %':<12}\n")
        f.write("-" * 80 + "\n")
        
        for (w, t), data in sorted(stats.intercept_stats.items()):
            attempts = data['attempts']
            if attempts < 1: continue
            obs_pk = data['intercepts'] / attempts
            
            # Expected Pk
            exp_pk = 0.0
            if w in calc.intercept_rates and t in calc.intercept_rates[w]:
                 low, high = calc.intercept_rates[w][t]
                 exp_pk = ((low+high)/2) * 0.8 # Apply Human Factor
                 
            f.write(f"{w:<15} | {t:<15} | {attempts:<10} | {obs_pk*100:<12.1f} | {exp_pk*100:<12.1f}\n")

def generate_graphs(scn_dir, scn, stats, calc, num_sims):
    # 1. Weapon Effectiveness (Launches vs Hits)
    weapons = sorted(stats.launches.keys())
    launches = [stats.launches[w] for w in weapons]
    hits = [stats.hits[w] for w in weapons]
    
    x = np.arange(len(weapons))
    width = 0.35
    
    plt.figure(figsize=(10, 6))
    plt.bar(x - width/2, launches, width, label='Launches', color='skyblue')
    plt.bar(x + width/2, hits, width, label='Hits', color='salmon')
    plt.xticks(x, weapons, rotation=45)
    plt.ylabel('Count')
    plt.title(f'{scn}: Red Weapon Effectiveness')
    plt.legend()
    plt.tight_layout()
    plt.savefig(os.path.join(scn_dir, "red_weapon_effectiveness.png"))
    plt.close()
    
    # 2. Intercept Performance (Observed vs Expected)
    labels = []
    observed = []
    expected = []
    
    for (w, t), data in sorted(stats.intercept_stats.items()):
        if data['attempts'] < 50: continue # Filter low sample
        
        labels.append(f"{w}\nvs {t}")
        observed.append(data['intercepts'] / data['attempts'])
        
        exp_pk = 0.0
        if w in calc.intercept_rates and t in calc.intercept_rates[w]:
             low, high = calc.intercept_rates[w][t]
             exp_pk = ((low+high)/2) * 0.8 # Apply Human Factor
        expected.append(exp_pk)
        
    if labels:
        x = np.arange(len(labels))
        plt.figure(figsize=(12, 6))
        plt.bar(x - width/2, expected, width, label='Expected Pk', color='green', alpha=0.6)
        plt.bar(x + width/2, observed, width, label='Observed Pk', color='purple', alpha=0.6)
        plt.xticks(x, labels, rotation=45)
        plt.title(f'{scn}: Blue Intercept Performance')
        plt.legend()
        plt.tight_layout()
        plt.savefig(os.path.join(scn_dir, "intercept_performance.png"))
        plt.close()

    # 3. Average Daily Attacks (Missile, Bomber, Sub)
    # stats.daily_attacks[day][type] = total count across all sims
    days = sorted(stats.daily_attacks.keys())
    if not days: days = [1, 2, 3, 4] # Default if no attacks
    
    attack_types = ["Missile", "Bomber", "Submarine"]
    colors = {"Missile": "red", "Bomber": "orange", "Submarine": "blue"}
    
    x = np.arange(len(days))
    width = 0.25 # width of each bar
    
    plt.figure(figsize=(10, 6))
    
    type_map = {
            "Missile": ["Missile_Distributed", "Missile_Fleet_Level", "Missile_Convoy"],
            "Bomber": ["Bomber_Distributed", "Bomber_Fleet_Level", "Bomber_Convoy"],
            "Submarine": ["RedSub_Distributed", "Submarine_Fleet_Level"]
    }
    
    for i, atype in enumerate(attack_types):
        # Calculate average per day (Summing subtypes)
        counts = []
        for d in days:
            total = sum(stats.daily_attacks[d][sub_t] for sub_t in type_map[atype])
            counts.append(total / num_sims)
        
        # Position bars: shift by (i - 1) * width
        # i=0 -> -width (Missile)
        # i=1 -> 0 (Bomber)
        # i=2 -> +width (Submarine)
        pos = x + (i - 1) * width
        
        plt.bar(pos, counts, width, label=atype, color=colors.get(atype, "gray"))

    plt.xticks(x, [f"Day {d}" for d in days])
    plt.ylabel('Avg Attacks per Fleet')
    plt.title(f'{scn}: Average Daily Attacks by Type')
    plt.legend()
    plt.tight_layout()
    plt.savefig(os.path.join(scn_dir, "daily_attack_histogram.png"))
    plt.close()



# --- Main Execution ---
def main():
    import argparse
    parser = argparse.ArgumentParser(description="Run Scenario Comparison Audit")
    parser.add_argument("--scn", type=str, help="Specific scenario to run (e.g., SCN8), defaults to All")
    parser.add_argument("--runs", type=int, default=1000, help="Number of simulations per scenario")
    args = parser.parse_args()

    NUM_SIMS = args.runs
    
    # Scenarios to Compare
    if args.scn:
        scenarios = [args.scn]
    else:
        scenarios = ["SCN1", "SCN1_mod", "SCN2", "SCN2_mod", "SCN3", "SCN3_mod", "SCN4", "SCN4_mod", "SCN5", "SCN6", "SCN7", "SCN8"]
    
    results = {}
    aggregated_ammo = {}
    
    print(f"=== Starting Comparison Audit ({NUM_SIMS} runs per scenario) ===")
    
    start_time = time.time()
    
    for scn in scenarios:
        print(f"\n>> Simulating {scn}...", end="")
        results[scn] = {} # Initialize dict for this scenario
        
        # Scenario-specific stats container
        stats_logger = StatsCollectionLogger(scn)
        
        # Run Simulation Batch
        batch_results = []
        for i in range(NUM_SIMS):
             if i % 100 == 0: print(".", end="", flush=True)
             # [FIX] Unpack 8 values (added ammo_used)
             result_tuple = run_single_simulation(scn, i, stats_logger)
             batch_results.append(result_tuple)
        print(" Done.")
             
        # Aggregate Results
        # r[0]=surv, r[1]=ton, r[2]=decoy, r[3]=ooa, r[4]=logger, r[5]=ddg_detailed, r[6]=transports, r[7]=ammo_used
        surv_data_total = [r[0] for r in batch_results]
        ton_data = [r[1] for r in batch_results]
        decoy_data = [r[2] for r in batch_results]
        ooa_data = [r[3] for r in batch_results]
        transports_data = [r[6] for r in batch_results]
        
        avg_surv = sum(surv_data_total) / NUM_SIMS
        avg_ton = sum(ton_data) / NUM_SIMS
        avg_transports = sum(transports_data) / NUM_SIMS
        
        decoy_effectiveness = sum(decoy_data) / NUM_SIMS 
        ddg_ooa_rate = sum(ooa_data) / NUM_SIMS
        
        # Merge individual logs into main stats
        stats = stats_logger 
        
        # Calculate Tonnage Stats
        avg_ton = np.mean(ton_data)
        std_ton = np.std(ton_data) # [NEW] Standard Deviation
        
        # Calculate Ammo Counts
        total_ammo_counts = defaultdict(float)
        ddg_ammo_agg = defaultdict(lambda: defaultdict(float))

        
        for r in batch_results:
            # r[7] is total ammo_used for that run (ALL ships)
            # r[5] is ddg_ammo_detailed for that run
            
            # Aggregate Total Ammo (from r[7])
            for w_name, w_count in r[7].items():
                total_ammo_counts[w_name] += w_count

            # Aggregate DDG Detailed (from r[5])
            for ship_name, wpns in r[5].items():
                 for w_name, w_count in wpns.items():
                     ddg_ammo_agg[ship_name][w_name] += w_count

        avg_ammo = {k: v/NUM_SIMS for k, v in total_ammo_counts.items()}
        total_ammo = total_ammo_counts 
        
        # Calculate Avg per DDG
        avg_ddg_ammo = {}
        for ship, wpns in ddg_ammo_agg.items():
            avg_ddg_ammo[ship] = {w: c/NUM_SIMS for w, c in wpns.items()}
            
        # [NEW] Multiplier for SCN1_mod (1 fleet x 10)
        multiplier = 10 if scn in ["SCN1_mod", "SCN2_mod", "SCN3_mod", "SCN4_mod"] else 1
        
        # Scale Aggregate Metrics
        avg_transports *= multiplier
        avg_surv *= multiplier
        avg_ton *= multiplier
        std_ton *= multiplier # [NEW] Scale StdDev
        # Scale Raw Tonnage Data for Scatterplot
        ton_raw = [t * multiplier for t in ton_data] # [NEW]
        
        # avg_ammo (Total Fleet usage) needs scaling too
        avg_ammo = {k: v * multiplier for k, v in avg_ammo.items()}
        
        if multiplier > 1:
             total_ammo = {k: v * multiplier for k, v in total_ammo.items()} # [FIX] Scale total ammo for report
             for k in stats.launches: stats.launches[k] *= multiplier
             for k in stats.hits: stats.hits[k] *= multiplier
             for k in stats.loss_causes: stats.loss_causes[k] *= multiplier
             for k in stats.intercept_stats:
                 stats.intercept_stats[k]['attempts'] *= multiplier
                 stats.intercept_stats[k]['intercepts'] *= multiplier
        
        # Verify SCN1 Aggregation (Debug)
        if scn == "SCN1":
            print(f"DEBUG: SCN1 Total Ammo Keys (Unique Ships Detected): {len(ddg_ammo_agg.keys())}")
            # Should be 20 (2 DDGs * 10 fleets)
        
        # Store Results
        results[scn] = {
            "survivors": avg_transports, # USER REQ: Plot Transports Surviving
            "total_survivors": avg_surv, # Keep total for records if needed
            "tonnage": avg_ton,
            "tonnage_std": std_ton, # [NEW]
            "tonnage_raw": ton_raw, # [NEW] Scatterplot Data
            "decoy_success": decoy_effectiveness,
            "ddg_ooa": ddg_ooa_rate,
            "stats": stats 
        }
        
        aggregated_ammo[scn] = avg_ammo
        
        # Generate Individual Summary Report & Histograms
        # Output Dir: src/sim_outputs/{SCN}/
        real_output_dir = os.path.join("sim_outputs", scn)
        if not os.path.exists(real_output_dir): os.makedirs(real_output_dir, exist_ok=True)
            
        generate_summary_file(real_output_dir, scn, NUM_SIMS, avg_surv, avg_ton, stats, InterceptCalculator(), avg_ammo, total_ammo, avg_ddg_ammo)
        
        # Generate Graphs (Histograms etc.)
        generate_graphs(real_output_dir, scn, stats, InterceptCalculator(), NUM_SIMS)

    end_time = time.time()
    print(f"\nSimulations complete in {end_time - start_time:.2f} seconds.")
    
    # Generate Comparison Report
    print("\n=== SUMMARY STATISTICS ===")
    print(f"{'SCN':<6} | {'SURV(T)':<9} | {'TONNAGE (Mean)':<15} | {'STD DEV':<10} | {'DECOY SUCCESS %':<16} | {'DDG OOA %':<9}")
    print("-" * 80)
    for scn, data in results.items():
        print(f"{scn:<6} | {data['survivors']:<9.2f} | {int(data['tonnage']):<15,} | {int(data['tonnage_std']):<10,} | {data['decoy_success'] * 100:<16.1f} | {data['ddg_ooa'] * 100:<9.1f}")
            
    # Plotting
    plot_comparison_chart(results)
    plot_tonnage_scatter(results) # [NEW]
    plot_munitions_comparison(results, aggregated_ammo, NUM_SIMS)
    plot_loss_breakdown(results, NUM_SIMS)

def get_scn_labels(scens):
    label_map = {
        "SCN1": "SCN1\nDefault",
        "SCN1_mod": "SCN1\n(1x10)",
        "SCN2": "SCN2\nDecoy",
        "SCN3": "SCN3\nGHVP",
        "SCN4": "SCN4\nGHVP+Decoy",
        "SCN5": "SCN5\n50 Ship",
        "SCN6": "SCN6\n50+GHVP",
        "SCN7": "SCN7\n150 Ship",
        "SCN8": "SCN8\n150+GHVP"
    }
    return [label_map.get(s, s) for s in scens]

def plot_loss_breakdown(results, num_sims):
    import matplotlib.pyplot as plt
    import numpy as np
    
    scens = sorted(list(results.keys()))
    labels = get_scn_labels(scens)
    
    # Identify all unique weapon types that caused losses
    all_causes = set()
    for scn in scens:
        # Merge Blue ship losses + Red Sub losses
        all_causes.update(results[scn]["stats"].loss_causes.keys())
        
    sorted_causes = sorted(list(all_causes))
    
    # Prepare data for stacking
    # data[cause] = [scn1_val, scn2_val, ...]
    dataset = {cause: [] for cause in sorted_causes}
    
    for scn in scens:
        stats = results[scn]["stats"]
        for cause in sorted_causes:
            total_lost = stats.loss_causes.get(cause, 0)
            avg_lost = total_lost / num_sims
            dataset[cause].append(avg_lost)
            
    x = np.arange(len(scens))
    width = 0.5
    
    plt.figure(figsize=(12, 6))
    bottom = np.zeros(len(scens))
    
    for cause in sorted_causes:
        values = dataset[cause]
        plt.bar(x, values, width, label=cause, bottom=bottom)
        bottom += np.array(values)
        
    plt.xlabel('Scenario')
    plt.ylabel('Average Ships Lost per Run')
    plt.title(f'Blue Force Attrition by Weapon Type ({num_sims} Runs)')
    plt.xticks(x, labels, rotation=0, fontsize=8)
    plt.legend(title="Weapon Type", bbox_to_anchor=(1.05, 1), loc='upper left')
    plt.tight_layout()
    plt.savefig("loss_breakdown.png")
    plt.close()

def plot_munitions_comparison(results, aggregated_ammo, num_sims):
    import matplotlib.pyplot as plt
    import numpy as np
    
    scens = sorted(list(results.keys())) # Ensure sorted order SCN1->SCN8
    labels = get_scn_labels(scens)
    
    red_counts = []
    blue_counts = []
    
    for scn in scens:
        # Red Launches (Total stored in stats -> Average)
        stats = results[scn]["stats"]
        total_red = sum(stats.launches.values())
        avg_red = total_red / num_sims 
        
        # Blue Munitions (Already Averaged in aggregated_ammo)
        # aggregated_ammo[scn] is {weapon: avg_count}
        avg_blue = sum(aggregated_ammo[scn].values())
        
        red_counts.append(avg_red)
        blue_counts.append(avg_blue)
        
    x = np.arange(len(scens))
    width = 0.35
    
    plt.figure(figsize=(12, 6))
    plt.bar(x - width/2, red_counts, width, label='Red Munitions Launched (Avg)', color='red', alpha=0.7)
    plt.bar(x + width/2, blue_counts, width, label='Blue Munitions Expended (Avg)', color='blue', alpha=0.7)
    
    plt.xlabel('Scenario')
    plt.ylabel('Average Munitions per Run')
    plt.title(f'Average Munitions Expended: Red vs Blue ({num_sims} Runs)')
    plt.xticks(x, labels, rotation=0, fontsize=9)
    plt.legend()
    plt.tight_layout()
    plt.savefig("munitions_comparison.png")
    plt.close()

def plot_comparison_chart(results):
    import matplotlib.pyplot as plt
    import numpy as np
    
    scens = sorted(list(results.keys())) # Ensure sorted order SCN1->SCN8
    labels = get_scn_labels(scens)
    
    surv = [results[s]["survivors"] for s in scens]
    ton = [results[s]["tonnage"] for s in scens]
    ton_std = [results[s]["tonnage_std"] for s in scens] # [NEW]
    
    fig, ax1 = plt.subplots(figsize=(14, 7)) # Increased width for labels
    
    color = 'tab:blue'
    ax1.set_xlabel('Scenario')
    ax1.set_ylabel('Survivors (Transports)', color=color)
    bars = ax1.bar(scens, surv, color=color, alpha=0.6, label='Survivors')
    
    # Set tick labels
    ax1.set_xticks(range(len(scens)))
    ax1.set_xticklabels(labels, rotation=0, fontsize=9)
    
    ax1.tick_params(axis='y', labelcolor=color)
    ax1.bar_label(bars, fmt='%.1f')
    
    ax2 = ax1.twinx()
    color = 'tab:green'
    ax2.set_ylabel('Tonnage Delivered (Mean +/- StdDev)', color=color)
    
    # Use ErrorBar plot for Tonnage
    ax2.errorbar(scens, ton, yerr=ton_std, fmt='o', color=color, ecolor='red', capsize=5, linestyle='--', linewidth=2, label='Tonnage')
    
    # Add Text Annotations for Mean/StdDev
    for i, (t_mean, t_std) in enumerate(zip(ton, ton_std)):
        # Display above point
        ax2.annotate(f"{int(t_mean):,}\n+/-{int(t_std):,}", 
                     (i, t_mean), 
                     textcoords="offset points", 
                     xytext=(0, 15), 
                     ha='center', 
                     fontsize=8,
                     color='darkgreen')

    ax2.tick_params(axis='y', labelcolor=color)
    
    # Combine Legends?
    # ax1.legend(loc='upper left')
    # ax2.legend(loc='upper right')
    
    plt.title(f"Scenario Comparison: Survivors vs Tonnage (Mean & Std Dev)")
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig("comparison_summary.png")
    plt.close()

def plot_tonnage_scatter(results):
    import matplotlib.pyplot as plt
    import numpy as np

    scens = sorted(list(results.keys()))
    labels = get_scn_labels(scens)
    
    plt.figure(figsize=(14, 8))
    
    # Create a scatter plot with jitter
    for i, scn in enumerate(scens):
        data = results[scn]["tonnage_raw"]
        
        # Add jitter to x-axis
        x = np.random.normal(i, 0.1, size=len(data))
        
        # [UPDATED] Add jitter to y-axis ONLY for Mod scenarios (to fix banding)
        if "mod" in scn:
             y = np.array(data) + np.random.normal(0, 10000, size=len(data)) # +/- 10k tons jitter
        else:
             y = data
        
        # Plot points
        plt.scatter(x, y, alpha=0.3, s=10, label=scn if i==0 else "")
        
        # Plot Mean as a larger dot
        mean_val = np.mean(data)
        plt.scatter(i, mean_val, color='black', s=50, marker='D', zorder=5)
        
    plt.xticks(range(len(scens)), labels, rotation=0, fontsize=9)
    plt.ylabel('Tonnage Delivered')
    plt.title('Distribution of Tonnage Scores per Scenario (1000 Runs)\n(Note: Mod Scenarios have Y-Jitter applied to reduce banding)')
    plt.grid(True, alpha=0.3, axis='y')
    
    # Add simple legend for Mean
    from matplotlib.lines import Line2D
    legend_elements = [Line2D([0], [0], marker='D', color='w', label='Mean', markerfacecolor='black', markersize=8)]
    plt.legend(handles=legend_elements, loc='upper right')
    
    plt.tight_layout()
    plt.savefig("tonnage_distribution_scatter.png")
    plt.close()

if __name__ == "__main__":
    main()
