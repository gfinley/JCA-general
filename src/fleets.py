import math

print("LOADED FLEETS V2 - DEBUG MODE")

class Ship:
    def __init__(self, name, ship_type, x=0, y=0):
        self.name = name
        self.ship_type = ship_type  # "DDG", "LCS", "Transport", "Decoy_Ship"
        self.x = x
        self.y = y
        self.is_sunk = False
        self.damage_taken = 0
        
        # Tonnage (For Victory Conditions)
        self.tonnage_capacity = 0
        if "Large" in ship_type: self.tonnage_capacity = 30000
        elif "Small" in ship_type: self.tonnage_capacity = 10000 
        elif "Transport" in ship_type: self.tonnage_capacity = 30000 # Default to 30k
        
        # Initialize Weapons (Ammo Counts)
        self.weapons = {
            "Layer1_Exo": {"SM-3": 0},
            "Layer2_Area": {"SM-6": 0},
            "Layer3_Volume": {"SM-2": 0, "GHVP": 0},
            "Layer4_Point": {"ESSM": 0, "RAM": 0, "CIWS": 0, "ERAM": 0},
            "Layer5_Soft": {"Decoy_Countermeasures": 0, "EW": 0},
            "Layer6_ASW": {"ATT": 0}
        }
        
        self.load_magazines()

    def load_magazines(self):
        """Sets ammo counts based on 2045 assignment specs."""
        if self.ship_type == "DDG":
            self.weapons["Layer1_Exo"]["SM-3"] = 12
            self.weapons["Layer2_Area"]["SM-6"] = 24
            self.weapons["Layer3_Volume"]["SM-2"] = 30
            self.weapons["Layer4_Point"]["ESSM"] = 32
            self.weapons["Layer4_Point"]["ERAM"] = 16 
            self.weapons["Layer5_Soft"]["EW"] = 1       
            self.weapons["Layer6_ASW"]["ATT"] = 12

        elif self.ship_type == "DDG_Advanced":
            self.weapons["Layer1_Exo"]["SM-3"] = 12
            self.weapons["Layer2_Area"]["SM-6"] = 24
            self.weapons["Layer3_Volume"]["SM-2"] = 30
            self.weapons["Layer3_Volume"]["GHVP"] = 600 # 600 rounds
            self.weapons["Layer4_Point"]["ESSM"] = 32
            self.weapons["Layer4_Point"]["ERAM"] = 16 
            self.weapons["Layer5_Soft"]["EW"] = 1       
            self.weapons["Layer6_ASW"]["ATT"] = 12

        elif self.ship_type == "LCS":
            self.weapons["Layer4_Point"]["ERAM"] = 0 
            # Standard LCS has no GHVP
            self.weapons["Layer5_Soft"]["EW"] = 1
            self.weapons["Layer6_ASW"]["ATT"] = 6

        elif self.ship_type == "LCS_Advanced":
            self.weapons["Layer4_Point"]["ERAM"] = 0 
            self.weapons["Layer3_Volume"]["GHVP"] = 300 # 300 rounds
            self.weapons["Layer5_Soft"]["EW"] = 1
            self.weapons["Layer6_ASW"]["ATT"] = 6

        elif "Transport" in self.ship_type: # Setup expects Transport_Small
            self.weapons["Layer5_Soft"]["EW"] = 0 
        
        elif self.ship_type == "Decoy_Ship":
            self.weapons["Layer5_Soft"]["Decoy_Countermeasures"] = 1 
            # Decoy Ship now has 100 "charges" of seduction capability 

    def fire_weapon(self, layer, weapon_name, count=1):
        """
        Attempts to fire. Returns True if successful, False if out of ammo.
        """
        if self.is_sunk: return False
        if layer not in self.weapons: return False
        if weapon_name not in self.weapons[layer]: return False
            
        current_ammo = self.weapons[layer].get(weapon_name, 0)
        
        if weapon_name == "EW" and current_ammo > 0: return True 
            
        if current_ammo >= count:
            self.weapons[layer][weapon_name] -= count
            return True
        else:
            return False

    def take_damage(self):
        self.damage_taken += 1
        if self.is_sunk:
             return False # Already sunk
             
        # Simple Logic: 1 Hit Sinks small ships, DDGs can take 2?
        # User requested 1 hit kill generally for simplicity unless specific armor logic
        # Let's keep it simple: 1 hit = sunk
        self.is_sunk = True
        return True # Sunk by this hit

    def update_position(self, new_x, new_y):
        if not self.is_sunk:
            self.x = new_x
            self.y = new_y

    def __repr__(self):
        return f"[{'SUNK' if self.is_sunk else 'ACTIVE'}] {self.ship_type} {self.name}"


class Fleet:
    def __init__(self, name):
        self.name = name
        self.ships = []

    def add_ship(self, ship):
        self.ships.append(ship)

    def get_alive_ships(self): 
        return [s for s in self.ships if not s.is_sunk]

    def has_active_decoys(self):
        """Check if any Decoy Ships are alive and have countermeasures."""
        for s in self.get_alive_ships():
            if s.ship_type == "Decoy_Ship" and s.weapons["Layer5_Soft"]["Decoy_Countermeasures"] > 0:
                return True
        return False
    
    def get_total_tonnage_delivered(self):
        return sum([s.tonnage_capacity for s in self.get_alive_ships()])

    def __repr__(self):
        return f"Fleet: {self.name} | Ships: {len(self.ships)} | Survivors: {len(self.get_alive_ships())}"