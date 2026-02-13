def generate_dot_graph(events, output_file="engagement.dot"):
    """
    Converts a list of engagement events into a Graphviz DOT file.
    events: List of dicts from SimulationLogger
    output_file: Path to save the .dot file
    """
    
    dot_lines = []
    dot_lines.append("digraph Engagement {")
    dot_lines.append("    rankdir=LR;")
    dot_lines.append("    node [shape=box, style=filled, fontname=\"Arial\"];")
    
    # Track unique nodes
    threats = set()
    ships = set()
    
    # 1. Identify Nodes & Pre-process
    for e in events:
        if e['outcome'] in ["STATUS", "SALVO", "INFO", "FLEET_ANNIHILATED", "Global"]:
            continue
            
        threat_id = e['threat']
        threats.add(threat_id)
        
        # Defender/Target is usually a ship name
        ship_name = e['defender']
        if ship_name and ship_name != "N/A":
            ships.add(ship_name)

    # 2. Define Nodes
    # Threats (Red)
    dot_lines.append("    # Threats")
    for t in sorted(threats):
        # Extract Type from ID (e.g. DF-26_W1_0_0 -> DF-26)
        label = t.split('_')[0] 
        dot_lines.append(f"    \"{t}\" [label=\"{label}\", fillcolor=\"#ffcccc\", color=\"red\"];")

    # Ships (Blue)
    dot_lines.append("    # Ships")
    for s in sorted(ships):
        dot_lines.append(f"    \"{s}\" [label=\"{s}\", fillcolor=\"#ccccff\", color=\"blue\"];")

    # 3. Define Edges (Events)
    dot_lines.append("    # Engagements")
    for e in events:
        outcome = e['outcome']
        threat = e['threat']
        ship = e['defender']
        weapon = e['weapon']
        
        if outcome == "INTERCEPT":
            # Ship (Shooter) -> Threat
            dot_lines.append(f"    \"{ship}\" -> \"{threat}\" [label=\"{weapon}\", color=\"blue\"];")
            
        elif outcome == "MISS":
            # Ship (Shooter) -> Threat (Dashed)
            dot_lines.append(f"    \"{ship}\" -> \"{threat}\" [label=\"{weapon} (Miss)\", style=\"dashed\", color=\"blue\"];")
            
        elif outcome == "HIT_SHIP":
            # Threat -> Ship (Target)
            dot_lines.append(f"    \"{threat}\" -> \"{ship}\" [label=\"Impact\", color=\"red\", penwidth=2];")
            
        elif outcome == "HIT_WRECK":
            # Threat -> Ship (Target)
            dot_lines.append(f"    \"{threat}\" -> \"{ship}\" [label=\"Wreck Hit\", style=\"dotted\", color=\"red\"];")
            
        elif outcome == "SPOOFED":
            # Ship (Target) -> Threat (Seduction)
            dot_lines.append(f"    \"{ship}\" -> \"{threat}\" [label=\"Decoy\", style=\"dotted\", color=\"green\"];")

    dot_lines.append("}")
    
    with open(output_file, "w") as f:
        f.write("\n".join(dot_lines))
    print(f"Graphviz DOT file saved to {output_file}")

