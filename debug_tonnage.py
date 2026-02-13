from src.fleets import Ship, Fleet

print("--- DEBUG TONNAGE ---")
s1 = Ship("Test_DDG", "DDG")
print(f"Ship: {s1.ship_type}, Tonnage: {s1.tonnage_capacity}")

s2 = Ship("Test_LCS", "LCS")
print(f"Ship: {s2.ship_type}, Tonnage: {s2.tonnage_capacity}")

s3 = Ship("Test_Trans", "Transport_Large")
print(f"Ship: {s3.ship_type}, Tonnage: {s3.tonnage_capacity}")

s4 = Ship("Test_Decoy", "Decoy_Ship")
print(f"Ship: {s4.ship_type}, Tonnage: {s4.tonnage_capacity}")

# Test SCN1 Logic
print("\n--- SCN1 FLEET TEST ---")
f = Fleet("TestFleet")
f.add_ship(Ship("DDG_1", "DDG"))
f.add_ship(Ship("DDG_2", "DDG"))
f.add_ship(Ship("LCS_1", "LCS"))
for i in range(5): f.add_ship(Ship(f"T_{i}", "Transport_Large"))

print(f"Total Ships: {len(f.ships)}")
print(f"Total Tonnage: {f.get_total_tonnage_delivered()}")
