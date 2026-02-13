# WarSIM Configuration Guide

The configuration for the WarSIM simulation is currently distributed across several key files. There is no single `config.py` file yet, although one was proposed.

## 1. Scenario Settings (Fleet Composition & Duration)
Each scenario file defines its own fleet composition and simulation duration.
- **SCN1 (Baseline)**: `src/scenarios/scn1_baseline.py`
  - Defines `NUM_FLEETS = 10`
  - Defines `SIM_DURATION = 4`
  - Sets up fleets with Standard Ships (DDG, LCS, Transport).
  - Explicitly disables GHVP on LCS.
- **SCN2 (Decoy)**: `src/scenarios/scn2_decoy.py`
  - Adds `Decoy_Ship` to fleets.
- **SCN3 (GHVP)**: `src/scenarios/scn3_ghvp.py`
  - Uses `DDG_Advanced` (with GHVP) and standard LCS (with GHVP).
- **SCN4 (Combined)**: `src/scenarios/scn4_combined.py`
  - Combines advanced ships and decoys.

## 2. Threat Settings (Attack Probabilities)
- **File**: `src/generate_threats.py`
  - **Daily Attack Probability**: Defined in `generate_attack_dev(day)`.
  - **Submarine Logic**: `process_submarine_activities(subs, day)` handles daily detection and attack rolls for submarines.
  - **Weapon Types**: Defines valid Red weapons (e.g., YJ-12, DF-26).

## 3. Ship Capabilities (Ammo & Tonnage)
- **File**: `src/fleets.py`
  - **Ship Classes**: `DDG`, `LCS`, `Transport_Large`, `Decoy_Ship`.
  - **Magazine Sizes**: Defines ammo defaults (e.g., `self.weapons["Layer3_Volume"]["GHVP"] = 300`).
  - **Tonnage**: Defines `self.tonnage_capacity` (e.g., 30,000 for Large Transport).

## 4. Engagement Logic (Pk & Range)
- **File**: `src/ground_truth.py`
  - **Pk Tables**: `InterceptCalculator` class defines Base Probability of Kill (Low/High) for every Blue Weapon vs Red Threat pair.
  - **Hard/Soft Kill**: Defines interaction rules (e.g., Torpedoes only engaged by ATT/Decoy).

## 5. Spatial Logic (Range Checks)
- **File**: `src/spatial_engine.py`
  - Defines `calculate_distance` and `is_within_range`.
  - Standard engagement ranges are hardcoded in `engagement_engine.py` (e.g., 50km for Layer 2).
