import csv
from collections import defaultdict

def calculate_intercept_stats(events):
    """
    Parses simulation events and calculates the intercept rate for each 
    Weapon (Blue) vs Threat (Red) pair.
    
    events: List of event dicts from SimulationLogger
    """
    # Dictionary to store stats: stats[(weapon, threat_type)] = {'intercepts': 0, 'attempts': 0}
    stats = defaultdict(lambda: {'intercepts': 0, 'attempts': 0})
    
    print("\n=== INTERCEPT STATISTICS ===")
    
    for e in events:
        outcome = e['outcome']
        
        # We only care about engagement outcomes
        if outcome not in ["INTERCEPT", "MISS"]:
            continue
            
        weapon = e['weapon']
        threat_id = e['threat']
        
        # Extract Threat Type from ID (e.g. "DF-26_W1_0_0" -> "DF-26")
        # If ID doesn't have underscore, assume it is the type (legacy compat)
        threat_type = threat_id.split('_')[0] if "_" in threat_id else threat_id
        
        key = (weapon, threat_type)
        stats[key]['attempts'] += 1
        if outcome == "INTERCEPT":
            stats[key]['intercepts'] += 1
            
    # Print Table Header
    print(f"{'WEAPON':<15} | {'THREAT':<15} | {'ATTEMPTS':<10} | {'KILLS':<8} | {'PK (Observed)':<15}")
    print("-" * 75)
    
    # Sort by Weapon then Threat
    sorted_keys = sorted(stats.keys())
    
    for weapon, threat in sorted_keys:
        data = stats[(weapon, threat)]
        attempts = data['attempts']
        kills = data['intercepts']
        rate = (kills / attempts) * 100 if attempts > 0 else 0.0
        
        print(f"{weapon:<15} | {threat:<15} | {attempts:<10} | {kills:<8} | {rate:.1f}%")

    print("-" * 75)

import matplotlib.pyplot as plt
import os
import numpy as np

def plot_red_weapon_effectiveness(events, output_dir):
    """
    Generates a bar chart showing the effectiveness of Red Weapons.
    Metrics:
    - Launches (Total times weapon appeared in log)
    - Hits (Number of times outcome="HIT_SHIP")
    """
    if not events:
        print("No events to plot.")
        return

    stats = defaultdict(lambda: {'launches': 0, 'hits': 0})
    
    # Pre-process: Identify unique threats to avoid double counting "launches" 
    # if a threat is engaged multiple times (e.g. by SM-6 then ESSM).
    # Assuming "threat" field is unique ID: "DF-26_W1_0_0"
    
    processed_threat_ids = set()
    
    for e in events:
        threat_id = e['threat']
        weapon_type = threat_id.split('_')[0] if "_" in threat_id else threat_id
        
        # Count Launches (Unique Threats)
        if threat_id not in processed_threat_ids:
            stats[weapon_type]['launches'] += 1
            processed_threat_ids.add(threat_id)
            
        # Count Hits
        if e['outcome'] == 'HIT_SHIP':
            stats[weapon_type]['hits'] += 1
            
    # Plotting
    weapons = sorted(stats.keys())
    if not weapons:
        print("No Red Weapons found in logs.")
        return
        
    launches = [stats[w]['launches'] for w in weapons]
    hits = [stats[w]['hits'] for w in weapons]
    
    x = np.arange(len(weapons))
    width = 0.35
    
    fig, ax = plt.subplots(figsize=(10, 6))
    rects1 = ax.bar(x - width/2, launches, width, label='Launches/Attempts', color='skyblue')
    rects2 = ax.bar(x + width/2, hits, width, label='Hits (Damage)', color='salmon')
    
    ax.set_ylabel('Count')
    ax.set_title('Red Weapon Effectiveness (Launches vs Hits)')
    ax.set_xticks(x)
    ax.set_xticklabels(weapons)
    ax.legend()
    
    # Add labels
    ax.bar_label(rects1, padding=3)
    ax.bar_label(rects2, padding=3)
    
    fig.tight_layout()
    
    output_path = os.path.join(output_dir, "red_weapon_effectiveness.png")
    plt.savefig(output_path)
    print(f"Saved {output_path}")
