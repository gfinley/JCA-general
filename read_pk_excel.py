import pandas as pd
import os

excel_path = r"c:\Users\matth_yliidp5\OneDrive\01 School\JCA general\Base Documents\Operational Analysis Scratch.xlsx"

if not os.path.exists(excel_path):
    print(f"Error: File not found at {excel_path}")
    exit(1)

try:
    # Read the summary sheet "total probability of blue intercepts"
    # Note: User said "total probability of blue intercepts" in the sheet. 
    # Sheet name might be different. Let's list sheets first.
    xl = pd.ExcelFile(excel_path)
    print("Sheet Names:", xl.sheet_names)
    
    print(f"\nReading Sheet: {target_sheet}")
    df = pd.read_excel(excel_path, sheet_name=target_sheet, header=2) # Header likely on row 3 (0-indexed 2)
    print(df.head(20))
    
    print("-" * 50)
    print("Reading Sheet: Missile Defense P (Check)")
    try:
        df2 = pd.read_excel(excel_path, sheet_name="Missile Defense P")
        print(df2.head(20))
    except:
        print("Could not read Missile Defense P")

        
except Exception as e:
    print(f"Error reading Excel: {e}")
