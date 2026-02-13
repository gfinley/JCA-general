
import os
import sys
import time
import concurrent.futures
import statistics
import csv
import importlib.util
import multiprocessing

# Paths
SCENARIOS = [
    ("SCN5", "src/scenarios/scn5_distributed_50.py"),
    ("SCN6", "src/scenarios/scn6_distributed_50_ghvp.py"),
    ("SCN7", "src/scenarios/scn7_distributed_150.py"),
    ("SCN8", "src/scenarios/scn8_distributed_150_ghvp.py")
]

NUM_RUNS = 2000
MAX_WORKERS = max(1, os.cpu_count() - 2) # Leave some cores free

def run_simulation_in_worker(name, path):
    """
    Worker function: Imports and runs the simulation.
    Output suppression is done by redirecting to devnull within the process.
    """
    try:
        # Suppress Output
        with open(os.devnull, 'w') as fnull:
            sys.stdout = fnull
            sys.stderr = fnull
            
            # Dynamic Import
            spec = importlib.util.spec_from_file_location(name, path)
            module = importlib.util.module_from_spec(spec)
            sys.modules[name] = module
            spec.loader.exec_module(module)
            
            # Run
            survivors, tonnage = module.run_simulation()
            
        return (name, survivors, tonnage)
    except Exception as e:
        # If logging/printing fails even with suppression, return error
        return (name, "ERROR", str(e))

def main():
    print(f"Starting PROCESS batch: {NUM_RUNS} runs per scenario.")
    print(f"Workers: {MAX_WORKERS}")
    
    overall_results = {scn[0]: {'survivors': [], 'tonnage': []} for scn in SCENARIOS}
    
    start_total = time.time()
    
    # Prepare all tasks
    tasks = []
    for name, path in SCENARIOS:
        for _ in range(NUM_RUNS):
            tasks.append((name, path))
            
    total_tasks = len(tasks)
    
    with concurrent.futures.ProcessPoolExecutor(max_workers=MAX_WORKERS) as executor:
        # Map tasks to futures
        futures = {executor.submit(run_simulation_in_worker, name, path): name for name, path in tasks}
        
        print(f"Submitted {total_tasks} tasks. Processing...")
        
        completed = 0
        for future in concurrent.futures.as_completed(futures):
            res = future.result()
            name = res[0]
            if res[1] == "ERROR":
                pass
            else:
                overall_results[name]['survivors'].append(res[1])
                overall_results[name]['tonnage'].append(res[2])
            
            completed += 1
            if completed % 2000 == 0:
                 print(f"  Progress: {completed}/{total_tasks} ({completed/total_tasks:.1%})")

    end_total = time.time()
    print(f"\nAll runs completed in {end_total - start_total:.2f} seconds.")

    # Save Results
    print("\n=== FAST BATCH VERIFICATION RESULTS (2000 RUNS) ===")
    print(f"{'Scenario':<10} | {'Surv(Mean)':<12} | {'Tonn(Mean)':<12} | {'Tonn(Std)':<12}")
    print("-" * 60)
    
    csv_rows = []
    for name, _ in SCENARIOS:
        data = overall_results[name]
        if not data['survivors']:
            print(f"{name:<10} | NO DATA")
            continue
            
        avg_surv = statistics.mean(data['survivors'])
        
        tonnage_list = data['tonnage']
        avg_ton = statistics.mean(tonnage_list)
        std_ton = statistics.stdev(tonnage_list) if len(tonnage_list) > 1 else 0
        
        print(f"{name:<10} | {avg_surv:<12.2f} | {avg_ton:<12.0f} | {std_ton:<12.0f}")
        csv_rows.append([name, avg_surv, avg_ton, std_ton, len(tonnage_list)])
        
    with open("fast_batch_results.csv", "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["Scenario", "Mean_Survivors", "Mean_Tonnage", "StdDev_Tonnage", "Count"])
        writer.writerows(csv_rows)
    print("Saved results to fast_batch_results.csv")

if __name__ == "__main__":
    main()
