import os
import re
import json

def parse_run_summary(file_path):
    """
    Parses run_summary.txt and extracts attack frequency table.
    Returns: dict {day: {type: {0: count, 1: count, 2: count, 3+: count}}}
    """
    if not os.path.exists(file_path):
        return None

    with open(file_path, 'r') as f:
        content = f.read()

    # Find total runs
    runs_match = re.search(r"Total Runs: (\d+)", content)
    total_runs = int(runs_match.group(1)) if runs_match else 1000

    # Extract Table Section
    table_pattern = r"--- ATTACK FREQUENCY PER DAY \(By Type\) ---(.*?)--- WEAPON PERFORMANCE"
    table_match = re.search(table_pattern, content, re.DOTALL)
    
    if not table_match:
        print(f"Warning: Could not find table in {file_path}")
        return None

    table_lines = table_match.group(1).strip().split('\n')
    
    data = {} # Day -> Type -> Counts

    # Regex for table rows: 1     | Missile    | 69.0     % | ...
    # row_pattern = r"(\d+)\s+\|\s+(\w+)\s+\|\s+([\d\.]+)\s+%\s+\|\s+([\d\.]+)\s+%\s+\|\s+([\d\.]+)\s+%\s+\|\s+([\d\.]+)\s+%"
    
    for line in table_lines:
        if "|" not in line or "DAY" in line or "---" in line: continue
        
        parts = [p.strip().replace('%', '') for p in line.split('|')]
        # parts: [Day, Type, 0%, 1%, 2%, 3+%]
        
        if len(parts) < 6: continue
        
        day = int(parts[0])
        atype = parts[1]
        
        # Convert % back to approximate counts (simpler for plotting if we use % directly?)
        # Let's store percentages, but logic asks for counts.
        # Actually, let's store PROBABILITIES (0.0 - 1.0)
        
        probs = {
            0: float(parts[2])/100,
            1: float(parts[3])/100,
            2: float(parts[4])/100,
            3: float(parts[5])/100
        }
        
        if day not in data: data[day] = {}
        data[day][atype] = probs

    return data

def main():
    base_dir = "sim_outputs"
    # Scenarios to process
    scenarios = [
        "SCN1", "SCN2", "SCN3", "SCN4",
        "SCN5", "SCN6", "SCN7", "SCN8",
        # Mods
        "SCN1_mod", "SCN2_mod", "SCN3_mod", "SCN4_mod"
    ]
    
    observed_data = {}
    
    for scn in scenarios:
        path = os.path.join(base_dir, scn, "run_summary.txt")
        print(f"Parsing {path}...")
        parsed = parse_run_summary(path)
        if parsed:
            observed_data[scn] = parsed
            
    output_file = "Binomial Attack Analysis/observed_distributions.json"
    with open(output_file, "w") as f:
        json.dump(observed_data, f, indent=4)
        
    print(f"Saved observed data to {output_file}")

if __name__ == "__main__":
    main()
