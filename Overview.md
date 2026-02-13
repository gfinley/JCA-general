# WarSIM Refactoring Plan: Campaign, Logistics, Spatial Defense & Audit

## 1. Architectural Goal
To transition the codebase from a single-engagement "skirmish" model to a multi-day "campaign" simulation. This architecture is specifically designed to satisfy the **Auditability**, **Distributed Lethality**, and **Statistical Validation** requirements of the "Battle of the Philippine Sea" assignment.

**The Core Shift:** 1.  **From Probability to Geometry:** Moving from "Group Defense %" to "Individual Spatial Coverage."
2.  **From Print to Data:** Moving from console text to structured JSON/CSV logs for validation.

---

## 2. The 6 Discrete Modules

### Module A: The Campaign Manager (`run_campaign`)
**Purpose:** Manages the persistent state of the fleet over the 4-day transit.
* **Logic:**
    1.  Initializes Fleet based on `Scenario_Config`.
    2.  Loops from **Day 1 to Day 4**.
    3.  Updates Ship Positions (Day 1: x=0 -> Day 4: x=900).
    4.  Calls the **Avoidance Layer** (Did they find us?).
    5.  Calls the **Spatial Engine** (Can we shoot back at long range?).
    6.  Calls the **Engagement Engine** (Close-in survival).
    7.  Removes sunk ships and decrements ammo.
* **Output:** Final list of surviving ships and total tonnage delivered.

### Module B: The Avoidance Layer (Pre-Engagement)
**Purpose:** To handle non-lethal defenses that prevent the battle from occurring (Source 22/43).
* **Function:** `apply_decoy_check(fleet_decoy_level)` - Binary check. If successful, Threat Gen = 0.
* **Function:** `apply_area_asw(asw_density)` - Modifies probability of Submarine encounter.

### Module C: The Spatial Engine (Area Defense / Outer Layer)
**Purpose:** To determine if a specific missile *can* be engaged by Area Defense (SM-6/SM-3) based on geometry. This differentiates **Convoy** vs. **Distributed**.
* **Logic:** "Point-to-Line" Geometry check.
    * **Inputs:** Missile Source, Target Ship Location, Escort Location, Interceptor Range.
    * **Rule:** If `distance < range`, the DDG fires. If `distance > range`, the missile passes through untouched.
* **Audit Value:** Logs "Out of Range" failures, proving the vulnerability of spread-out formations.

### Module D: The Engagement Engine (Terminal Defense)
**Purpose:** Handles the "Leakers" that survived Area Defense using Source 43 probabilities.
* **Targeting Logic:**
    * **Torpedoes:** Priority `Transport` > `Escort`.
    * **ASBM:** Random distribution.

### Module E: The Data Logger (The Recorder)
**Purpose:** Decouples "Running the Sim" from "Analyzing the Stats."
* **Per-Run Log:** Saves a detailed `.json` file for every single run (e.g., `Scn1_Run24.json`).
* **Summary Log:** Appends a row to `summary_stats.csv` for Excel analysis.

### Module F: The Analyst (The Validator)
**Purpose:** The "Call Up" functionality. A separate script that loads the JSON logs to verify that the simulation logic matches the required probabilities.
* **Logic:**
    1.  Load all JSON files for a specific scenario.
    2.  Filter events by `Weapon == "SM-6"` and `Threat == "ASBM"`.
    3.  Calculate `Kills / Attempts`.
    4.  Compare result against Source 43 (e.g., "Observed Pk: 0.68" vs "Required: 0.7").

---

## 3. Implementation Roadmap & Verification

### Phase 1: Config & Fleet Geometry
* **Task:** Create `SCENARIO_CONFIG` dict (8 scenarios).
* **Task:** Update `Ship` class with `x, y` coordinates.
* **✅ Verify:** Print Fleet list. Confirm Ship #1 is at `x=0`, Ship #150 is at `x=4500` (Distributed).

### Phase 2: The Spatial Engine
* **Task:** Implement `is_within_interception_range()`.
* **✅ Verify:** Place DDG at `(0,0)`, Target at `(200,0)`. Fire missile. Confirm `False` (Out of Range). Move Target to `(10,0)`. Confirm `True`.

### Phase 3: The Campaign Loop
* **Task:** Build `run_campaign()` loop Days 1-4.
* **✅ Verify:** Run test where ships have 1 HP. Ensure ships sunk on Day 1 are removed from Day 2.

### Phase 4: Data Logging
* **Task:** Implement `SimulationLogger` class with JSON/CSV export.
* **✅ Verify:** Run 10 iterations. Check `data/` folder for 10 JSON files.

### Phase 5: The "Call Up" Validation (Module F)
* **Task:** Create `validate_stats.py` using Pandas.
* **✅ Verify:** Run the script. Output should look like:
    > "Validation Report: SM-6 vs ASBM"
    > "Total Shots: 500"
    > "Intercepts: 345"
    > "Calculated Pk: 0.69" (Passes "0.7 +/- 0.05" criteria)

---

## 4. Data Structure Reference

### JSON Log Schema (The "Glass Box")
This is the artifact you show to prove you simulated every shot.
```json
{
  "run_id": "A1B2",
  "scenario": "8_Distributed_Max",
  "events": [
    {
      "day": 2,
      "threat_id": "ASBM_04",
      "layer": "Area_Defense",
      "defender": "DDG_Alpha",
      "weapon": "SM-6",
      "outcome": "INTERCEPT" 
    },
    {
      "day": 2,
      "threat_id": "ASBM_05",
      "layer": "Area_Defense",
      "defender": "DDG_Alpha",
      "weapon": "SM-6",
      "outcome": "MISS"
    }
  ]
} 