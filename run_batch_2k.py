
import os
import subprocess
import concurrent.futures
import time
import statistics
import csv

SCENARIOS = [
    "src/scenarios/scn5_distributed_50.py",
    "src/scenarios/scn6_distributed_50_ghvp.py",
    "src/scenarios/scn7_distributed_150.py",
    "src/scenarios/scn8_distributed_150_ghvp.py"
]

NUM_RUNS = 2000
MAX_WORKERS = 12 # Adjust based on CPU

def run_single_simulation(script_path):
    try:
        # Run the script
        start = time.time()
        result = subprocess.run(
            ["python", script_path], 
            capture_output=True, 
            text=True, 
            cwd=os.getcwd()
        )
        duration = time.time() - start
        
        if result.returncode != 0:
            return {"status": "ERROR", "script": script_path, "error": result.stderr}

        # Parse Output
        survivors = None
        for line in result.stdout.split('\n'):
            if "Survivors:" in line:
                # Format: "Survivors: 39 / 56"
                try:
                    parts = line.split(":")[1].strip().split("/")
                    survivors = int(parts[0].strip())
                    total = int(parts[1].strip())
                except:
                    pass
        
        if survivors is not None:
             return {"status": "SUCCESS", "script": script_path, "survivors": survivors, "duration": duration}
        else:
             return {"status": "parsed_error", "script": script_path, "error": "Could not find Survivors line"}

    except Exception as e:
        return {"status": "EXCEPTION", "script": script_path, "error": str(e)}

def main():
    print(f"Starting {NUM_RUNS} runs for {len(SCENARIOS)} scenarios...")
    print(f"Max Workers: {MAX_WORKERS}")
    
    overall_results = {scn: [] for scn in SCENARIOS}
    errors = []
    
    start_total = time.time()
    
    with concurrent.futures.ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        futures = []
        # specific implementation: submit all? 
        # 8000 tasks might be okay.
        for scn in SCENARIOS:
            for i in range(NUM_RUNS):
                futures.append(executor.submit(run_single_simulation, scn))
        
        total_tasks = len(futures)
        completed = 0
        
        print("Tasks submitted. Processing...")
        
        for future in concurrent.futures.as_completed(futures):
            res = future.result()
            completed += 1
            
            if completed % 100 == 0:
                print(f"Progress: {completed}/{total_tasks} ({completed/total_tasks:.1%})")
                
            if res["status"] == "SUCCESS":
                overall_results[res["script"]].append(res["survivors"])
            else:
                errors.append(res)
                # print(f"Error in {res['script']}: {res.get('error')}")

    end_total = time.time()
    print(f"\nAll runs completed in {end_total - start_total:.2f} seconds.")
    
    # Report
    print("\n=== BATCH VERIFICATION RESULTS (2000 RUNS) ===")
    print(f"{'Scenario':<45} | {'Mean':<8} | {'Min':<6} | {'Max':<6} | {'StdDev':<8}")
    print("-" * 85)
    
    csv_rows = []
    
    for scn in SCENARIOS:
        data = overall_results[scn]
        if not data:
            print(f"{scn:<45} | NO DATA")
            continue
            
        avg = statistics.mean(data)
        minimum = min(data)
        maximum = max(data)
        stdev = statistics.stdev(data) if len(data) > 1 else 0
        
        short_name = os.path.basename(scn)
        print(f"{short_name:<45} | {avg:<8.2f} | {minimum:<6} | {maximum:<6} | {stdev:<8.2f}")
        
        csv_rows.append([short_name, avg, minimum, maximum, stdev, len(data)])

    if errors:
        print(f"\nErrors: {len(errors)}")
        # print(errors[:5])

    # Save to CSV
    with open("batch_verification_results.csv", "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["Scenario", "Mean_Survivors", "Min", "Max", "StdDev", "Count"])
        writer.writerows(csv_rows)
    print("Saved results to batch_verification_results.csv")

if __name__ == "__main__":
    main()
