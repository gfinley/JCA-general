
import sys
import os
import random
import numpy as np

# Add Source Paths
sys.path.append(os.path.join(os.getcwd(), "src"))
sys.path.append(os.path.join(os.getcwd(), "ASW defense analysis"))
sys.path.append(os.path.join(os.getcwd(), "Air defense analysis"))

from fleets import Fleet, Ship
from engagement_engine import EngagementEngine
from ground_truth import InterceptCalculator
from generate_threats import (
    generate_missile_attack_payload, generate_bomber_attack_payload,
    missile_probs, bomber_probs
)
from logistics_detection_lookup import get_detection_chance # ASW
# from air_defense_lookup import get_air_defense_rate # Not strictly needed if we assume standard coverage

# --- Configuration ---
RUNS = 50

# --- Logger Mock ---
class StatsLogger:
    def __init__(self): pass
    def log_attack(self, *args): pass
    def log_engagement(self, *args, **kwargs): pass

# --- Simulation Function ---
def run_simulation(scenario_name, num_ddgs, total_ships, modifier, coverage_prob):
    depletion_counts = [] # list of (num_depleted, num_alive_ddgs) per run
    
    for _ in range(RUNS):
        # 1. Setup Fleet
        fleet = Fleet(f"Fleet_{scenario_name}")
        
        # Standard Mix
        # if 12% Escorts
        # SCN1: 2 DDG, 1 LCS, 5 Transports (8 total per convoy).
        # SCN7: 18 DDG, 132 Transports.
        
        for i in range(num_ddgs): 
            s = Ship(f"DDG_{i}", "DDG_Advanced")
            # Ensure full magazine
            # Based on fleets.py default:
            # SM-2: 24, SM-6: 24, ESSM: 32, SM-3: 8
            fleet.add_ship(s)
            
        num_trans = total_ships - num_ddgs
        for i in range(num_trans): fleet.add_ship(Ship(f"T_{i}", "Transport_Small"))
        
        # 2. Setup Engine
        calc = InterceptCalculator()
        logger = StatsLogger()
        
        def check_coverage(target, threat):
            return random.random() < coverage_prob

        engine = EngagementEngine(calc, logger, check_coverage)
        
        for day in range(1, 5):
            # ASW Detection
            detect_prob = get_detection_chance("150 Ships" if total_ships > 100 else "50 Ships", day)
             
            alive_ships = fleet.get_alive_ships()
            random.shuffle(alive_ships)
            
            for ship in alive_ships:
                # Missile
                m_low, m_high = missile_probs.get(day, (0,0))
                m_prob = random.uniform(m_low, m_high) / modifier
                if random.random() < m_prob:
                    payload = generate_missile_attack_payload()
                    engine.resolve_salvo(fleet, [1, [payload]], day, forced_target=ship)
                    if ship.is_sunk: continue

                # Bomber
                b_low, b_high = bomber_probs.get(day, (0,0))
                b_prob = random.uniform(b_low, b_high) / modifier
                if random.random() < b_prob:
                    payload = generate_bomber_attack_payload(5)
                    engine.resolve_salvo(fleet, [1, [payload]], day, forced_target=ship)
                    if ship.is_sunk: continue
                    
                # Submarine
                if random.random() < detect_prob:
                    s_low, s_high = (0.03, 0.06) 
                    s_prob = random.uniform(s_low, s_high) / modifier
                    if random.random() < s_prob:
                        payload = ["Identify_Transport", ["YU-4", "YU-4"]]
                        engine.resolve_salvo(fleet, [1, [payload]], day, forced_target=ship)

        # 3. Check Ammo of ALIVE DDGs
        alive_ddgs = [s for s in fleet.ships if not s.is_sunk and "DDG" in s.ship_type]
        if not alive_ddgs:
            continue
            
        depleted = 0
        for s in alive_ddgs:
            # Check depletion
            # SM-2 (Volume) and SM-6 (Area)
            sm2 = s.weapons["Layer3_Volume"].get("SM-2", 0)
            sm6 = s.weapons["Layer2_Area"].get("SM-6", 0)
            
            # User asked "Run out of ammunition?"
            # Interpret as: Cannot fire primary interceptors.
            if sm2 == 0 and sm6 == 0:
                depleted += 1
                
        depletion_counts.append((depleted, len(alive_ddgs)))

    # Aggregate
    total_depleted = sum(x[0] for x in depletion_counts)
    total_alive = sum(x[1] for x in depletion_counts)
    
    if total_alive == 0: return 0.0
    return float(total_depleted) / total_alive

# --- Main Execution ---
print(f"Running DDG Ammo Check ({RUNS} runs each)...")
print("-" * 60)
print(f"{'Scenario':<20} | {'Modifier':<10} | {'% Alive DDGs Empty':<20}")
print("-" * 60)

# SCN1 (Convoy)
# 8 Ships, Mod 1.0 (Wait, SCN1 is 8 ships per convoy. But Mod 1.0 applies to the convoy?)
# Yes.
rate_scn1 = run_simulation("SCN1", 2, 8, 1.0, 0.95) # High coverage for convoy
print(f"{'SCN1 (Convoy)':<20} | {1.0:<10} | {rate_scn1:.1%}")

# SCN5 (50 Ships)
# 50 Ships, 6 DDG. Mod 5.0. Coverage ~20%
rate_scn5 = run_simulation("SCN5", 6, 50, 5.0, 0.20)
print(f"{'SCN5 (50 Ships)':<20} | {5.0:<10} | {rate_scn5:.1%}")

# SCN7 (150 Ships)
# 150 Ships, 18 DDG. Mod 15.0. Coverage ~15%
rate_scn7 = run_simulation("SCN7", 18, 150, 15.0, 0.15)
print(f"{'SCN7 (150 Ships)':<20} | {15.0:<10} | {rate_scn7:.1%}")
