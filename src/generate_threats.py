import random

# Ground missile, bomber and submarine attack rates broken up by day

# ATTACK PROBABILITIES
# Format: Day: (Low, High)
missile_probs = {
    1: (0.04, 0.06),
    2: (0.02, 0.03),
    3: (0.03, 0.05),
    4: (0.05, 0.07)
}

bomber_probs = {
    1: (0.02, 0.03),
    2: (0.02, 0.03),
    3: (0.03, 0.05),
    4: (0.06, 0.08)
}

submarine_probs = {
    1: (0.03, 0.06),
    2: (0.02, 0.04),
    3: (0.02, 0.04),
    4: (0.06, 0.08)
}

co_attack_value_low = 0.02
co_attack_value_high = 0.04

# Helper function to check if an attack occurs
def check_attack(probs, day, modifier=1.0):
    # get high and low for the day
    low, high = probs.get(day, (0, 0))
    
    # probability threshold for today
    # Apply modifier (e.g. 15.0 means 1/15th chance)
    prob_threshold = random.uniform(low, high) / modifier
    
    # roll the die
    roll = random.uniform(0, 1)
    
    return roll < prob_threshold

# Attack Generators
ground_missile_types = ["DF-26"]

def generate_missile_attack_payload():
    # 10 DF-26s
    return [ground_missile_types[0]] * 10

def generate_bomber_attack_payload(number_of_bombers):
    # 2 KH-47M2 and 2 YJ-12 per bomber
    missiles = []
    for _ in range(number_of_bombers):
        missiles.extend(["KH-47M2", "KH-47M2", "YJ-12", "YJ-12"])
    return missiles

# Main Generation Logic
def generate_attack_dev(day, modifier=1.0):
    """
    Returns: [num_waves, [wave1_payload, wave2_payload]]
    e.g. [1, [["DF-26", ...]]]
    """
    has_missile_attack = check_attack(missile_probs, day, modifier)
    has_bomber_attack = check_attack(bomber_probs, day, modifier)
    # has_submarine_attack = check_attack(submarine_probs, day) # Handled by RedSubmarine class now
    
    # Logic: If EITHER triggers, BOTH happen.
    # Check for Co-Attack (Combined Wave)
    
    if has_missile_attack or has_bomber_attack:
        # Both types are launched regardless of which triggered the event
        m_payload = generate_missile_attack_payload()
        b_payload = generate_bomber_attack_payload(5) 
        
        # Check for CO-ATTACK (Coordinate Attack)
        is_co_attack = False
        co_roll = random.uniform(0, 1)
        co_threshold = random.uniform(co_attack_value_low, co_attack_value_high)
        
        if co_roll < co_threshold:
            is_co_attack = True

        if is_co_attack:
            # Combined into one large salvo (Wave 1)
            return [1, [m_payload + b_payload]]
        else:
            # Two separate salvos (Wave 1, Wave 2)
            # Order? Maybe random or Missile first?
            # Let's say Missile then Bomber for now.
            return [2, [m_payload, b_payload]]
            
    return [0, []]

# --- RED SUBMARINE LOGIC ---
class RedSubmarine:
    def __init__(self, name):
        self.name = name
        self.ammo_torpedo = 8 # YU-4
        self.ammo_missile = 8 # YJ-82
        self.is_active = True
        
    def attempt_attack(self, day, modifier=1.0):
        if not self.is_active:
            return None
        
        # Check overall engagement prob (detection)
        if check_attack(submarine_probs, day, modifier):
            # Prefer Torpedoes
            if self.ammo_torpedo >= 2:
                shots = 2
                self.ammo_torpedo -= shots
                return ["Identify_Transport", ["YU-4"] * shots]
            elif self.ammo_missile >= 2:
                 shots = 2
                 self.ammo_missile -= shots
                 # YJ-82 is an ASCM (Subsonic Sea Skimmer)
                 # We flag it as Identify_Transport still? Or just standard?
                 # User said "target transports first in fleet engagments".
                 # So yes, keep priority.
                 return ["Identify_Transport", ["YJ-82"] * shots]
                 
        return None

def process_submarine_activities(submarines, day):
    """
    Args: list of RedSubmarine objects
    Returns: list of attack payloads [["Torpedo", "Torpedo"], ...]
    """
    attacks = []
    for sub in submarines:
        payload = sub.attempt_attack(day)
        if payload:
            attacks.append(payload)
    return attacks

def check_ship_under_sub_attack(day, modifier=1.0):
    """
    Checks if a specific ship is targeted by a submarine this day.
    Uses daily submarine_probs.
    """
    return check_attack(submarine_probs, day, modifier)