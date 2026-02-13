#import other modules
import sys
import os

# Adds the parent directory to the path so we can import src
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.ground_truth import InterceptCalculator
from src.simulation_logger import SimulationLogger
from src.engagement_engine import EngagementEngine
from src.fleets import Fleet, Ship
from src.generate_threats import generate_attack_dev
from src.ground_truth import InterceptCalculator
from src.simulation_logger import SimulationLogger
from src.engagement_engine import EngagementEngine
from src.log_visualizer import generate_dot_graph
from src.analyst import calculate_intercept_stats

# Setup
calc = InterceptCalculator()
logger = SimulationLogger()
logger.start_new_run("Test_Engagement")
engine = EngagementEngine(calc, logger) 

fleet_00 = Fleet("Task Force 1")
fleet_00.add_ship(Ship("DDG_01", "DDG", 0, 0))
fleet_00.add_ship(Ship("DDG_02", "DDG", 0, 0))
fleet_00.add_ship(Ship("LCS_01", "LCS", 0, 0))
fleet_00.add_ship(Ship("Logistics_01", "Transport_Small", 0, 0)) # Using "Transport_Small" as per fleets.py
fleet_00.add_ship(Ship("Logistics_02", "Transport_Small", 0, 0))
fleet_00.add_ship(Ship("Logistics_03", "Transport_Small", 0, 0))
fleet_00.add_ship(Ship("Logistics_04", "Transport_Small", 0, 0))
fleet_00.add_ship(Ship("Logistics_05", "Transport_Small", 0, 0))


#genereate a missile attack from 

#loop trhough untill an attack is gnerated)
attack = False
test_atack = []
while attack == False:
    result = generate_attack_dev(1) # Removed fleet arg
    # generate_attack_dev returns [num, [...]]
    if result[0] > 0:
        test_atack = result
        attack = True
#print the attack
#print(the test attack is ...
print(test_atack)

# Run Battle
engine.resolve_salvo(fleet_00, test_atack, day=1)

#print the log
events = logger.get_log()
# print(events) # Reduced clutter

# Calculate Stats
calculate_intercept_stats(events)

# Generate Graphviz
generate_dot_graph(events, output_file="test_engagement.dot")