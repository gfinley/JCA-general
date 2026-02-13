import random
import math

class EngagementEngine:
    def __init__(self, intercept_calculator, logger, coverage_checker=None):
        self.calc = intercept_calculator
        self.logger = logger
        self.coverage_checker = coverage_checker # Function(target_ship) -> bool
        self.salvo_coverage_cache = {} # Cache for current salvo
        
        # Define Layer Logic
        # (Layer Name, Valid Weapons, Range Constraint, Targets)
        self.layers = [
            ("Layer1_Exo",    ["SM-3"],         200, ["DF-21", "DF-26"]),
            ("Layer2_Area",   ["SM-6"],         80,  ["DF-21", "DF-26", "DF-17", "KH-47M2", "YJ-12", "YJ-82", "ASCM"]),
            ("Layer3_Volume", ["GHVP", "SM-2"], 40,  ["YJ-12", "YJ-82", "KH-47M2", "DF-17", "DF-21", "DF-26", "ASCM"]),
            ("Layer4_Point",  ["ESSM", "RAM", "CIWS"], 10, ["ALL"]) 
        ]

    def resolve_salvo(self, fleet, threat_package, day, forced_target=None):
        # Reset Cache at start of salvo
        self.salvo_coverage_cache = {}
        seduced_flag = False
        
        num_waves = threat_package[0]
        if num_waves == 0: return

        payloads = threat_package[1]
        
        # Log Fleet Status at Start of Salvo
        valid_targets_at_start = fleet.get_alive_ships()
        self.logger.log_engagement(day, "Status", "Fleet_Start", "Fleet", "N/A", "STATUS", 
            details=f"Alive: {len(valid_targets_at_start)}/{len(fleet.ships)}")

        # Iterate through waves (e.g. Missile Wave, Bomber Wave, Submarine Wave)
        for i, wave in enumerate(payloads):
            # [Standard Loop Logic...]
            current_wave = wave
            target_priority = "Random"

            # Check for 'Identify_Transport' flag (from RedSubmarine)
            if isinstance(wave, list) and len(wave) > 0 and wave[0] == "Identify_Transport":
                target_priority = "Transport"
                current_wave = wave[1] # The actual list of torpedoes

            # Auto-detect Torpedo targeting based on threat type if flag is missing but implied
            if "YU-4" in current_wave or "Torpedo" in current_wave:
                 target_priority = "Transport"

            # 1. Threat Parsing & Target Assignment
            real_threats = []
            
            # --- TARGET ASSIGNMENT PHASE ---
            alive_ships = fleet.get_alive_ships()
            if not alive_ships:
                self.logger.log_engagement(day, "Status", "Fleet_Eliminated", "Fleet", "N/A", "STATUS", details="No targets remaining.")
                return

            for threat_type in current_wave:
                 # Target Assignment Logic
                target = None
                
                # [NEW] Forced Target Override
                if forced_target:
                    # Validate forced target is alive
                    if not forced_target.is_sunk:
                        target = forced_target
                    else:
                        # Fallback if specific target died mid-salvo
                        target = random.choice(alive_ships)
                else:
                    if target_priority == "Transport":
                         transports = [s for s in alive_ships if "Transport" in s.ship_type]
                         if transports:
                             target = random.choice(transports)
                         else:
                             target = random.choice(alive_ships) # Fallback to any ship
                    else:
                        target = random.choice(alive_ships)

                # Create Threat Object
                t_obj = {
                    "id": f"{threat_type}_W{i}_{random.randint(1000,9999)}",
                    "type": threat_type,
                    "target": target,
                    "status": "INBOUND"
                }
                real_threats.append(t_obj)
            
            # Log Salvo Composition
            if real_threats:
                from collections import Counter
                counts = Counter([t['type'] for t in real_threats])
                summary = ", ".join([f"{v}x {k}" for k, v in counts.items()])
                self.logger.log_engagement(day, "Status", "Salvo_Inbound", "Aggressor", "N/A", "SALVO", 
                    details=summary)

            # 2. Execution Phase (Layer by Layer)
            for threat in real_threats:
                if threat["target"].is_sunk:
                    # Wreck Hit Logic
                    self.logger.log_engagement(day, "Impact", threat["type"], "Warhead", threat["target"].name, "HIT_WRECK")
                    continue
                
                # Check Global Seduction Flag for this Salvo
                if getattr(fleet, "is_seduced_today", False) and getattr(fleet, "seduced_day", 0) == day:
                     threat["status"] = "SEDUCED"
                     self.logger.log_engagement(day, "Layer5_Decoy", threat["type"], "Decoy_Ship", "Seduction", "SEDUCED_PREVIOUS")
                     continue

                # Attempt Seduction IF Decoy Ship is Present
                if fleet.has_active_decoys() and threat["status"] == "INBOUND":
                    random_hour = random.randint(0, 23)
                    total_hours = 96.0 # 4 days
                    current_hours = (day - 1) * 24 + random_hour # Day is 1-based
                    progress = current_hours / total_hours
                    
                    efficiency = self.calculate_decoy_efficiency(progress)
                    
                    # Roll for Seduction
                    if random.random() < efficiency:
                        # SUCCESSFUL SEDUCTION
                        fleet.is_seduced_today = True
                        fleet.seduced_day = day
                        
                        threat["status"] = "SEDUCED"
                        self.logger.log_engagement(day, "Layer5_Decoy", threat["type"], "Decoy_Ship", "Seduction", "SEDUCED_ACTIVE", 
                            details=f"Eff={efficiency:.2f}")
                        
                        # Decoy Destroyed Logic
                        for s in fleet.ships:
                            if s.ship_type == "Decoy_Ship" and not s.is_sunk:
                                s.is_sunk = True
                                self.logger.log_engagement(day, "Status", "Decoy_Sacrificed", "Decoy_Ship", "N/A", "SUNK",
                                    details="Decoy sacrificed after successful seduction.")
                                break
                                
                        continue

                start_dist = 400 # km
                threat["dist"] = start_dist
                
                # --- TORPEDO SPECIFIC LOGIC ---
                if threat["type"] == "YU-4" or threat["type"] == "Torpedo":
                    target_ship = threat["target"]
                    torp_status = threat["status"]
                    
                    if torp_status == "SEDUCED":
                         continue # Already handled

                    # Layer 5: Decoys (Soft Kill) - MOVED TO FRONT
                    if torp_status == "INBOUND":
                        if target_ship.fire_weapon("Layer5_Soft", "Decoy_Countermeasures"): 
                             if self.calc.is_intercept_successful("Decoy_Countermeasures", threat["type"]):
                                torp_status = "SEDUCED"
                                threat["status"] = "SEDUCED"
                                self.logger.log_engagement(day, "Layer5_Soft", threat["type"], "Decoy", target_ship.name, "INTERCEPT", details="SEDUCED")
                                seduced_flag = True
                             else:
                                 self.logger.log_engagement(day, "Layer5_Soft", threat["type"], "Decoy", target_ship.name, "MISS", details="DECOY_FAIL")

                    # Layer 6: ATT (Anti-Torpedo Torpedo) - Hard Kill
                    if torp_status == "INBOUND":
                         att_shooters = []
                         att_range = 10 
                         
                         # ATT is considered Point Defense/Close Range, assuming inherent capability if fitted
                         # We allow checking checks for ATT availability
                         for defender in fleet.get_alive_ships():
                             if defender.weapons.get("Layer6_ASW", {}).get("ATT", 0) > 0:
                                 dist = self.calculate_distance(defender, target_ship)
                                 if dist <= att_range:
                                     att_shooters.append(defender)
                         
                         shots_fired = 0
                         for shooter in att_shooters:
                             if torp_status != "INBOUND": break
                             if shots_fired >= 2: break 
                             
                             if shooter.fire_weapon("Layer6_ASW", "ATT"):
                                 shots_fired += 1
                                 if self.calc.is_intercept_successful("ATT", threat["type"]):
                                     torp_status = "INTERCEPTED"
                                     threat["status"] = "INTERCEPTED"
                                     self.logger.log_engagement(day, "Layer6_ASW", threat["type"], shooter.name, "ATT", "INTERCEPT")
                                 else:
                                     self.logger.log_engagement(day, "Layer6_ASW", threat["type"], shooter.name, "ATT", "LEAKER")



                    # Impact
                    if torp_status == "INBOUND":
                        threat["status"] = "HIT"
                        target_ship.take_damage()
                        self.logger.log_engagement(day, "Impact", threat["type"], "Warhead", threat["target"].name, "HIT_SHIP", details=f"Target Sunk: {threat['target'].is_sunk}")
                    
                    continue # Skip standard missile layers
                # ------------------------------

                # Layer 5: Soft Kill (EW/Decoy) - MOVED TO FRONT
                # (User Request: Decoy layer first)
                if threat["status"] == "INBOUND":
                    ew_result = self.attempt_soft_kill(threat["target"], threat["type"])
                    if ew_result is True:
                        threat["status"] = "SPOOFED"
                        self.logger.log_engagement(day, "Layer5_Soft", threat["type"], threat["target"].name, "EW", "INTERCEPT", details="SPOOFED")
                    elif ew_result is False:
                        self.logger.log_engagement(day, "Layer5_Soft", threat["type"], threat["target"].name, "EW", "MISS", details="EW_FAIL")

                # Standard Missile Logic (Layers 1-4)
                for layer_name, valid_weapons, max_range, valid_targets in self.layers:
                    if threat["status"] != "INBOUND": break
                    
                    # Check Validity
                    if "ALL" not in valid_targets and threat["type"] not in valid_targets: continue
                    
                    # Find Shooters
                    defenders = self.get_eligible_shooters(fleet, layer_name, threat["target"], max_range, threat["type"])
                    
                    intercept_achieved = False
                    shots_on_target = 0
                    
                    # if not defenders:
                    #     print(f"DEBUG: No shooters for {threat['type']} targeting {threat['target'].name} in {layer_name}")

                    for defender in defenders:
                        if threat["status"] != "INBOUND": break
                        
                        # Prioritize Weapons
                        weapons_to_try = []
                        if layer_name == "Layer4_Point":
                             weapons_to_try = valid_weapons 
                        else:
                             weapons_to_try = valid_weapons
                             
                        for weapon in weapons_to_try:
                            if threat["status"] != "INBOUND": break
                            
                            # [FIX] Check if weapon effectively engages this specific threat
                            rates = self.calc.intercept_rates.get(weapon, {}).get(threat["type"])
                            if not rates or rates == (0.0, 0.0):
                                # print(f"DEBUG: {weapon} cannot engage {threat['type']} (Pk=0)")
                                continue
                            
                            # Simultaneous Fire Logic
                            # Allow up to 2 interceptors to fire at this threat before resolving
                            # "Salvos should be 1 round" -> Each shot costs 1 ammo
                            # "Usually gets at least 2 outer interceptors" -> Try to fire 2 missiles
                            
                            ammo_cost = 1
                            if weapon == "GHVP": ammo_cost = 3
                            
                            # Fire
                            if defender.fire_weapon(layer_name, weapon, count=ammo_cost):
                                shots_on_target += 1
                                # print(f"DEBUG: {defender.name} Fired {weapon} at {threat['type']}")
                                
                                # Check Pk
                                if self.calc.is_intercept_successful(weapon, threat["type"]):
                                    intercept_achieved = True
                                    self.logger.log_engagement(day, layer_name, threat["type"], defender.name, weapon, "INTERCEPT")
                                else:
                                    self.logger.log_engagement(day, layer_name, threat["type"], defender.name, weapon, "MISS")
                                    
                                # If we have fired enough shots (e.g. 2), break loop
                                if shots_on_target >= 2:
                                    break
                            else:
                                 # print(f"DEBUG: {defender.name} OUT OF AMMO for {weapon}")
                                 pass
                                    
                        if intercept_achieved and shots_on_target >= 1: 
                            break
                            
                    if intercept_achieved:
                        threat["status"] = "INTERCEPTED"
                        # Stop processing this threat (it's dead)

                # Layer 5 moved to top...

                # Impact
                if threat["status"] == "INBOUND":
                    threat["status"] = "HIT"
                    was_sunk_now = threat["target"].take_damage()
                    
                    if was_sunk_now:
                        self.logger.log_engagement(day, "Impact", threat["type"], "Warhead", threat["target"].name, "HIT_SHIP", details="Target Sunk: True")
                    else:
                        # Already sunk or not sunk by this hit (if we had HP logic)
                        # For now, if take_damage returns False, it means already sunk.
                        self.logger.log_engagement(day, "Impact", threat["type"], "Warhead", threat["target"].name, "HIT_WRECK", details="Target Sunk: False (Already Sunk)")

        # Log End Status
        alive_end = fleet.get_alive_ships()
        self.logger.log_engagement(day, "Status", "Fleet_End", "Fleet", "N/A", "STATUS", 
            details=f"Alive: {len(alive_end)}/{len(fleet.ships)}")
            
        return seduced_flag

    def get_eligible_shooters(self, fleet, layer_name, target_ship, max_range, threat_type="ASCM"):
        """
        Returns list of ships that can fire at this threat based on ammo and range.
        Logic:
        - Layer 1/2/3 (Area): Check Coverage Checker if present.
        - Layer 4 (Point): Only the TARGET SHIP itself can fire.
        """
        shooters = []
        
        if layer_name == "Layer4_Point":
            # Self Defense Only
            return [target_ship]
        
        # Area Defense (Protecting others)
        
        if self.coverage_checker:
             # Check Cache
             if target_ship.name not in self.salvo_coverage_cache:
                 # Roll for coverage
                 is_covered = self.coverage_checker(target_ship, threat_type) # Checking coverage!
                 self.salvo_coverage_cache[target_ship.name] = is_covered
             
             if not self.salvo_coverage_cache[target_ship.name]:

                 return [] # TARGET IS NOT COVERED BY AREA DEFENSE
        
        # Iterate all active ships, check if they have ammo for this layer
        for ship in fleet.get_alive_ships():
            # Check Ammo/Capability
            layer_weapons = ship.weapons.get(layer_name, {})
            has_ammo = any(count > 0 for count in layer_weapons.values())
            
            if not has_ammo:
                continue
                
            dist = self.calculate_distance(ship, target_ship)
            # In Distributed Mode, if we passed the coverage check, assume we found a defender.
            # However, if we preserve standard logic, we might need to assume 'dist' 
            # is valid if coverage passed.
            # But standard logic uses strict geometry (x, y). 
            # If SCN5 stats are abstract, ships might be at (0,0).
            # If ships are at (0,0), dist is 0, so <= max_range is True.
            # So as long as we don't change ship coordinates (or keep them uniform), standard logic works
            # AFTER the coverage check allows it.
            if dist <= max_range:
                shooters.append(ship)
        
        # [CRITICAL FIX] Distributed Mode Logic
        # If we relied on abstract coverage (self.coverage_checker), we likely have all ships at (0,0).
        # This causes the entire fleet to fire if coverage passes, which violates K-clustering physics.
        # We limit the engagement to 1 shooter (the "covering" unit).
        if self.coverage_checker and len(shooters) > 0:
            # Pick one random capable shooter to represent the local asset involved
            # This prevents 6 DDGs from firing at 1 missile just because "Coverage" passed.
            return [random.choice(shooters)]
                
        return shooters

    def attempt_soft_kill(self, ship, threat_type):
        """Last ditch roll for EW/Chaff"""
        # Check if ship has EW ammo/capacity
        # Using a probability based on EW presence
        if ship.weapons["Layer5_Soft"]["EW"] > 0:
             # Basic Soft Kill Pk
             return self.calc.is_intercept_successful("EW", threat_type)
        return None # No Capability (Do not count as Miss)

    def calculate_distance(self, ship1, ship2):
        return math.sqrt((ship1.x - ship2.x)**2 + (ship1.y - ship2.y)**2)

    def calculate_decoy_efficiency(self, progress):
        """
        Calculates seduction factor based on daily progress.
        Formula: 0.5 * sin(pi * progress)
        progress: 0.0 to 1.0
        """
        return 0.5 * math.sin(math.pi * progress)