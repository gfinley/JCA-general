import math

def calculate_distance(obj1, obj2):
    """
    Euclidean distance between two objects (Ship or Missile).
    """
    # Check if obj1 is a Ship/Missile object or a coordinate tuple
    x1 = obj1.x if hasattr(obj1, 'x') else obj1.source_x
    y1 = obj1.y if hasattr(obj1, 'y') else obj1.source_y
    
    x2 = obj2.x if hasattr(obj2, 'x') else obj2.source_x
    y2 = obj2.y if hasattr(obj2, 'y') else obj2.source_y
    
    return math.sqrt((x2 - x1)**2 + (y2 - y1)**2)

def is_within_range(defender, threat, max_range):
    """
    Simple check if threat is within max_range of defender.
    """
    dist = calculate_distance(defender, threat)
    return dist <= max_range

def get_capable_defenders(fleet, threat, layer, weapon_range):
    """
    Returns valid defenders for a specific threat and defense layer.
    
    Args:
        fleet (Fleet): The fleet object.
        threat (Missile/Object): The finding threat.
        layer (str): "Layer2", "Layer3", etc.
        weapon_range (float): Max range of the weapon in this layer.
        
    Returns:
        list: List of Ship objects that can fire.
    """
    valid_defenders = []
    
    for ship in fleet.get_surviving_ships():
        # 1. Check Ammo
        # Check if ship has ANY weapon in this layer with ammo > 0
        layer_weapons = ship.weapons.get(layer, {})
        has_ammo = any(count > 0 for count in layer_weapons.values())
        
        if not has_ammo:
            continue
            
        # 2. Check Range
        if is_within_range(ship, threat, weapon_range):
            valid_defenders.append(ship)
            
    return valid_defenders
