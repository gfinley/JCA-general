import json
import matplotlib.pyplot as plt
import os

OUTPUT_DIR = "plots/Logistics_Exposure"
JSON_FILE = os.path.join(OUTPUT_DIR, "exposure_summary.json")

def main():
    if not os.path.exists(JSON_FILE):
        print(f"Error: {JSON_FILE} not found.")
        return

    with open(JSON_FILE, 'r') as f:
        summary = json.load(f)

    plt.figure(figsize=(12, 8))
    
    # Custom styling
    plt.style.use('default') 
    
    for name, stats in summary.items():
        if not stats: continue
        days = [d['Day'] for d in stats]
        areas = [d['Exposed_Area_NM2'] for d in stats]
        
        # Clean label
        label = name.replace("_CSV", "").replace("_", " ")
        
        plt.plot(days, areas, marker='o', linewidth=2, label=label)
        
        # Annotate last point
        plt.annotate(f"{int(areas[-1]):,}", 
                     (days[-1], areas[-1]), 
                     textcoords="offset points", 
                     xytext=(10,-5), 
                     ha='left')
        
    plt.title("Daily Total Exposed Logistics Area\n(20nm Threat Range - 1440 ticks/day)")
    plt.xlabel("Day of Transit")
    plt.ylabel("Cumulative Exposed Area ($nm^2$)")
    plt.grid(True, which='both', linestyle='--', alpha=0.7)
    plt.legend()
    plt.tight_layout()
    
    output_path = os.path.join(OUTPUT_DIR, "Logistics_Exposure_Comparison.png")
    plt.savefig(output_path, dpi=300)
    print(f"Graph saved to {output_path}")

if __name__ == "__main__":
    main()
