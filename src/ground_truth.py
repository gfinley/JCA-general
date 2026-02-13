# TODO: Make a blueforce intercept rates and assosciated function to calculate the intercept rate
#define the human_high and human_low modifiers on call relavant calls


human_factor_low = 0.7
human_factor_high = 0.9

def human_modifier(human_factor_low, human_factor_high):
    return random.uniform(human_factor_low, human_factor_high)

#Blue Systems	High	Low 	Layer	Against	Random High / Low	Human effect	Total probability of Blue intercept
#ATT	0.2	0.4		YU-4	0.25	0.80	0.20
#ERAM	0.2	0.4		ASCM	0.38	0.85	0.32
#ERAM	0.2	0.4		YJ-12	0.27	0.79	0.21
#ERAM	0.2	0.4		YJ-82	0.29	0.83	0.24
#ESSM	0.2	0.4		ASCM	0.38	0.73	0.28
#ESSM	0.2	0.4		YJ-12	0.31	0.76	0.24
#ESSM	0.2	0.4		YJ-82	0.28	0.84	0.24
#EW	0.3	0.6		ASCM	0.41	0.71	0.29
#EW	0.1	0.3		DF-17	0.17	0.81	0.13
#EW	0.1	0.3		DF-21	0.19	0.81	0.15
#EW	0.1	0.3		DF-26	0.11	0.76	0.08
#EW	0.3	0.6		YJ-12	0.36	0.82	0.30
#EW	0.3	0.6		YJ-82	0.30	0.87	0.26
#GHVP	0.2	0.3		DF-17	0.30	0.82	0.25
#GHVP	0.2	0.3		DF-21	0.24	0.79	0.19
#GHVP	0.2	0.3		DF-26	0.22	0.87	0.19
#GHVP	0.3	0.6		YJ-12	0.47	0.88	0.41
#GHVP	0.3	0.6		YJ-82	0.32	0.77	0.25
#SM-2	0.2	0.4		YJ-12	0.30	0.90	0.27
#SM-2	0.2	0.4		YJ-82	0.28	0.82	0.23
#SM-3	0.3	0.6		DF-21	0.42	0.79	0.33
#SM-3	0.3	0.6		DF-26	0.56	0.88	0.49
#SM-6	0.2	0.4		DF-17	0.39	0.80	0.31
#SM-6	0.2	0.4		DF-21	0.31	0.80	0.25
#SM-6	0.2	0.4		DF-26	0.34	0.76	0.26
#SM-6	0.5	0.7		YJ-12	0.62	0.73	0.45
#SM-6	0.5	0.7		YJ-82	0.66	0.81	0.54

#lets create a intercept rate class so that we can calculate the random intercept rate
#should hold all blue weapons in a list
#should holf all red weapons in a list
#should have  a [blue_weapon][red_weapon] dictionary that holds the low and high intercept rates

blue_weapons = ["ATT", "ERAM", "ESSM", "EW", "GHVP", "SM-2", "SM-3", "SM-6"]
red_weapons = ["YU-4", "ASCM", "YJ-12", "YJ-82", "DF-17", "DF-21", "DF-26"]

# class weapons: # Unused and broken
#     def __init__(self, blue_weapons, red_weapons):
#         self.blue_weapons = blue_weapons
#         self.red_weapons = red_weapons
#         self.intercept_rates = {}



import random
import random

class InterceptCalculator:
    def __init__(self):
        # Initialize the dictionary to hold the Low/High ranges
        # Structure: self.intercept_rates[BlueSystem][RedThreat] = (Low, High)
        self.intercept_rates = {}
        
        # --- POPULATE DATA ---
        # Helper function to keep data entry clean
        def add_rate(blue, red, low, high):
            if blue not in self.intercept_rates:
                self.intercept_rates[blue] = {}
            self.intercept_rates[blue][red] = (low, high)

        # 1. Anti-Torpedo Torpedo (ATT)
        add_rate("ATT", "YU-4", 0.2, 0.4)

        # 2. ERAM (Extended Range Active Missile) - Point Defense
        add_rate("ERAM", "ASCM",  0.2, 0.4)
        add_rate("ERAM", "YJ-12", 0.2, 0.4)
        add_rate("ERAM", "YJ-82", 0.2, 0.4)

        # 3. ESSM (Evolved SeaSparrow Missile) - Point Defense
        add_rate("ESSM", "ASCM",  0.2, 0.4)
        add_rate("ESSM", "YJ-12", 0.2, 0.4)
        add_rate("ESSM", "YJ-82", 0.2, 0.4)

        # 4. Electronic Warfare (EW) - Soft Kill
        add_rate("EW", "ASCM",  0.3, 0.6)
        add_rate("EW", "DF-17", 0.1, 0.3)
        add_rate("EW", "DF-21", 0.1, 0.3)
        add_rate("EW", "DF-26", 0.1, 0.3)
        add_rate("EW", "YJ-12", 0.3, 0.6)
        add_rate("EW", "YJ-82", 0.3, 0.6)
        add_rate("EW", "KH-47M2", 0.1, 0.3)

        # 5. GHVP (Guided Hypervelocity Projectile)
        add_rate("GHVP", "DF-17", 0.2, 0.3)
        add_rate("GHVP", "DF-21", 0.2, 0.3)
        add_rate("GHVP", "DF-26", 0.2, 0.3)
        add_rate("GHVP", "YJ-12", 0.3, 0.6)
        add_rate("GHVP", "YJ-82", 0.3, 0.6)
        add_rate("GHVP", "KH-47M2", 0.2, 0.3)

        # 6. SM-2 (Standard Missile 2) - Volume Defense
        add_rate("SM-2", "YJ-12", 0.2, 0.4)
        add_rate("SM-2", "YJ-82", 0.2, 0.4)

        # 7. SM-3 (Standard Missile 3) - Exo-atmospheric (Ballistic Only)
        add_rate("SM-3", "DF-21", 0.3, 0.6)
        add_rate("SM-3", "DF-26", 0.3, 0.6)

        # 8. SM-6 (Standard Missile 6) - Area Defense
        add_rate("SM-6", "DF-17", 0.2, 0.4)
        add_rate("SM-6", "DF-21", 0.2, 0.4)
        add_rate("SM-6", "DF-26", 0.2, 0.4)
        add_rate("SM-6", "YJ-12", 0.5, 0.7)
        add_rate("SM-6", "YJ-82", 0.5, 0.7)

        #9 add the rate for KH-47M2
        add_rate("SM-6", "KH-47M2", 0.2, 0.4)
        add_rate("SM-3", "KH-47M2", 0.3, 0.6)
        
        # RAM vs ASCM (Missing earlier)
        add_rate("RAM", "ASCM",  0.5, 0.7)
        add_rate("RAM", "YJ-12", 0.3, 0.5)
        add_rate("RAM", "YJ-82", 0.6, 0.8)

        # Decoys vs Torpedoes
        add_rate("Decoy_Countermeasures", "YU-4", 0.3, 0.6)
        
        # Explicitly disable KH-47M2 intercepts for lower tier defenses (Hypersonic vs Subsonic/Point)
        add_rate("ESSM", "KH-47M2", 0.0, 0.0)
        add_rate("RAM",  "KH-47M2", 0.0, 0.0)
        add_rate("CIWS", "KH-47M2", 0.0, 0.0)
        add_rate("SM-2", "KH-47M2", 0.1, 0.2)
        
        # Explicitly disable Point Defense against DF-26 (ASBM)
        add_rate("ESSM", "DF-26", 0.0, 0.0)
        add_rate("RAM",  "DF-26", 0.0, 0.0)
        add_rate("CIWS", "DF-26", 0.0, 0.0)


    def get_pk(self, blue_weapon, red_threat, reliability=None):
        """
        Calculates the Probability of Kill (Pk) for a specific engagement.
        
        Args:
            blue_weapon (str): The defending system (e.g., "SM-6")
            red_threat (str): The incoming missile (e.g., "DF-21")
            reliability (float): The 'Human effect' or sensor reliability (0.0 to 1.0).
                                 If None, generates a random reliability between 0.7-0.9.
        
        Returns:
            float: The final probability of intercept (0.0 to 1.0)
        """
        # 1. Retrieve the Base Range (Low, High)
        if blue_weapon in self.intercept_rates and red_threat in self.intercept_rates[blue_weapon]:
            low, high = self.intercept_rates[blue_weapon][red_threat]
        else:
            # Fallback if specific threat not found (e.g. generic ASCM)
            if "ASCM" in self.intercept_rates.get(blue_weapon, {}):
                low, high = self.intercept_rates[blue_weapon]["ASCM"]
                print(f"Warning: Using generic ASCM rates for {red_threat} vs {blue_weapon}")
            else:
                print(f"Error: No data for {blue_weapon} vs {red_threat}")
                return 0.0

        # 2. Calculate Random Base Performance
        # Pick a random float between low and high
        base_performance = random.uniform(low, high)

        # 3. Apply Human/Reliability Factor
        if reliability is None:
            reliability = random.uniform(0.7, 0.9)
            
        final_pk = base_performance * reliability
        return round(final_pk, 3)

    def is_intercept_successful(self, blue_weapon, red_threat):
        """
        Runs the full RNG check to see if the missile is actually hit.
        Returns: True (Hit) / False (Miss)
        """
        pk = self.get_pk(blue_weapon, red_threat)
        roll = random.random()
        return roll < pk


