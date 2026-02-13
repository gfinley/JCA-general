import graphviz
import os

OUTPUT_DIR = os.path.join("sim_outputs", "logic_flows")
os.makedirs(OUTPUT_DIR, exist_ok=True)

def render_graph(dot, filename):
    """Saves the graph as a .dot file (Source)."""
    output_path = os.path.join(OUTPUT_DIR, filename)
    # Save the DOT source
    dot.save(output_path + ".dot")
    print(f"Generated: {output_path}.dot (Graphviz binary not found, source saved)")

def visualize_decoy_logic():
    dot = graphviz.Digraph(comment='Decoy Logic Flow')
    dot.attr(rankdir='TB', size='10')
    
    # Nodes
    dot.node('Start', 'Incoming Salvo (Threats)', shape='oval')
    dot.node('CheckDecoy', 'Ship Has Decoy Ammo?', shape='diamond')
    dot.node('FireDecoy', 'Fire Decoy (Attempt Soft Kill)', shape='box')
    dot.node('CalcPk', 'Calculate Intercept Success\n(Base Pk * Human Factor)', shape='box')
    dot.node('Success', 'Seduction Successful?', shape='diamond')
    dot.node('Immunity', 'TRIGGER IMMUNITY\n(Cancel Rest of Day Attacks)', shape='doubleoctagon', style='filled', color='lightgreen')
    dot.node('Fail', 'Decoy Failed', shape='box', color='red')
    dot.node('NextLayer', 'Proceed to Hard Kill / Impact', shape='oval')
    
    # Edges
    dot.edge('Start', 'CheckDecoy')
    dot.edge('CheckDecoy', 'FireDecoy', label='Yes')
    dot.edge('CheckDecoy', 'NextLayer', label='No (No Ammo/System)', style='dashed')
    
    dot.edge('FireDecoy', 'CalcPk')
    dot.edge('CalcPk', 'Success')
    
    dot.edge('Success', 'Immunity', label='Yes (Seduction Success)')
    dot.edge('Success', 'Fail', label='No (Seduction Fail)')
    
    dot.edge('Fail', 'NextLayer', label='Threat remains Inbound')
    
    # Context Note
    dot.node('Context', 'Note: Decoy Layer (L5) occurs\nAFTER Hard Kill Layers (L1-4)\nand BEFORE Impact', shape='note', color='lightyellow')
    dot.edge('Context', 'Start', style='dotted', arrowhead='none')
    
    render_graph(dot, 'decoy_logic_flow')

def visualize_air_defense_logic():
    dot = graphviz.Digraph(comment='Air Defense Logic')
    dot.attr(rankdir='LR')
    
    # Layers
    dot.node('Threat', 'Incoming Threat\n(ASBM, ASCM)', shape='oval')
    
    # Layer 1
    with dot.subgraph(name='cluster_L1') as c:
        c.attr(label='Layer 1: Exo-Atmospheric (200nm)')
        c.node('L1_Check', 'Valid Target?\n(DF-21, DF-26)', shape='diamond')
        c.node('SM3', 'Fire SM-3', shape='box')
    
    # Layer 2
    with dot.subgraph(name='cluster_L2') as c:
        c.attr(label='Layer 2: Area Defense (80nm)')
        c.node('L2_Check', 'Valid Target?\n(ASBM, ASCM, Hypersonic)', shape='diamond')
        c.node('SM6', 'Fire SM-6', shape='box')

    # Layer 3
    with dot.subgraph(name='cluster_L3') as c:
        c.attr(label='Layer 3: Volume Defense (40nm)')
        c.node('L3_Check', 'Valid Target?\n(ASCM, Cruise)', shape='diamond')
        c.node('GHVP', 'Fire GHVP / SM-2', shape='box')

    # Layer 4
    with dot.subgraph(name='cluster_L4') as c:
        c.attr(label='Layer 4: Point Defense (10nm)')
        c.node('ESSM', 'Fire ESSM / RAM / CIWS', shape='box')

    # Layer 5 (Decoy)
    with dot.subgraph(name='cluster_L5') as c:
        c.attr(label='Layer 5: Soft Kill (Decoy)')
        c.node('Decoy', 'Fire Decoy\n(Seduction)', shape='box', color='orange')
        
    dot.node('Impact', 'Impact / Damage', shape='doublecircle', style='filled', color='red')
    
    # Flow
    dot.edge('Threat', 'L1_Check')
    
    # L1
    dot.edge('L1_Check', 'SM3', label='Yes')
    dot.edge('L1_Check', 'L2_Check', label='No / Miss')
    dot.edge('SM3', 'L2_Check', label='Intercept Fail')
    dot.edge('SM3', 'Impact', label='Intercept Success (Stop)', style='dashed') 

    # L2
    dot.edge('L2_Check', 'SM6', label='Yes')
    dot.edge('L2_Check', 'L3_Check', label='No / Miss')
    dot.edge('SM6', 'L3_Check', label='Intercept Fail')
    
    # L3
    dot.edge('L3_Check', 'GHVP', label='Yes')
    dot.edge('L3_Check', 'ESSM', label='No / Miss')
    dot.edge('GHVP', 'ESSM', label='Intercept Fail')

    # L4
    dot.edge('ESSM', 'Decoy', label='Intercept Fail')
    
    # L5
    dot.edge('Decoy', 'Impact', label='Seduction Fail')
    # Success in Decoy stops impact (Immunity logic handled in overarching loop)
    # But for flow:
    dot.node('Spoofed', 'Threat Seduced\n(Miss)', shape='octagon', color='green')
    dot.edge('Decoy', 'Spoofed', label='Success')
    
    render_graph(dot, 'air_defense_flow')

def visualize_asw_logic():
    dot = graphviz.Digraph(comment='ASW Logic')
    dot.attr(rankdir='TB')
    
    dot.node('RedSub', 'Red Submarine Active', shape='box')
    dot.node('HidingArea', 'Calculate Red Hiding Area\n(Range - 50nm)', shape='box')
    
    dot.node('BlueAssets', 'Blue ASW Assets\n(MPRA, Helo, Surface)', shape='box')
    dot.node('SearchArea', 'Calculate Blue Search Area\n(Platform Count * Hourly Sweep)', shape='box')
    
    dot.node('Overlap', 'Calculate Coverage %\n(Search Capacity / Hiding Area)', shape='diamond')
    
    dot.node('Pdet', 'Calculate P(detection)\n(Linear Saturation: Min(1.0, Coverage))', shape='box')
    dot.node('Roll', 'Stochastic Roll vs P(det)', shape='diamond')
    
    dot.node('Engage', 'ASW Engagement\n(Torps vs Evasion)', shape='box')
    dot.node('Sunk', 'Sub Sunk', shape='doubleoctagon', color='red')
    dot.node('Safe', 'Sub Survives\n(Attacks Convoy)', shape='oval')
    
    dot.edge('RedSub', 'HidingArea')
    dot.edge('BlueAssets', 'SearchArea')
    
    dot.edge('HidingArea', 'Overlap')
    dot.edge('SearchArea', 'Overlap')
    
    dot.edge('Overlap', 'Pdet')
    dot.edge('Pdet', 'Roll')
    
    dot.edge('Roll', 'Engage', label='Detected')
    dot.edge('Roll', 'Safe', label='Hidden')
    
    dot.edge('Engage', 'Sunk', label='Hit')
    dot.edge('Engage', 'Safe', label='Miss')
    
    render_graph(dot, 'asw_logic_flow')

def visualize_module_dependency():
    dot = graphviz.Digraph(comment='Module Dependency')
    dot.attr(rankdir='BT') # Bottom to Top (Low level to High level)
    
    dot.node('Main', 'compare_scenarios.py\n(Main Simulation Loop)', shape='box', style='filled', color='lightblue')
    dot.node('Engine', 'engagement_engine.py\n(Combat Resolution)', shape='box')
    dot.node('Fleets', 'fleets.py\n(Entity Definitions)', shape='box')
    dot.node('Threats', 'generate_threats.py\n(Attack Generation)', shape='box')
    dot.node('Truth', 'ground_truth.py\n(Pk Lookup Tables)', shape='box')
    dot.node('ASW', 'asw_runner.py\n(ASW Sub-Model)', shape='box')
    
    dot.edge('Main', 'Engine', label='Uses')
    dot.edge('Main', 'Fleets', label='Instantiates')
    dot.edge('Main', 'Threats', label='Calls')
    dot.edge('Main', 'Truth', label='References')
    
    dot.edge('Engine', 'Fleets', label='Modifies (Ammo/HP)')
    dot.edge('Engine', 'Truth', label='Queries Pk')
    
    dot.edge('Main', 'ASW', label='Integrates (Abstracted)')
    
    render_graph(dot, 'module_dependency')

if __name__ == "__main__":
    print("Generating Graphviz Visualizations...")
    visualize_decoy_logic()
    visualize_air_defense_logic()
    visualize_asw_logic()
    visualize_module_dependency()
    print("Done. Check sim_outputs/logic_flows/")
