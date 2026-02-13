
from src.compare_scenarios import main
import sys
from unittest.mock import patch

# Mock sys.argv to run specific scenarios
test_args = ["compare_scenarios.py", "--runs", "50", "--scn", "SCN1_mod,SCN2_mod"]
with patch.object(sys, 'argv', test_args):
    # We want to capture the results. main() doesn't return them, but it prints them.
    # Actually, main() in compare_scenarios.py doesn't return the dict.
    # However, it prints "SURV(T)" and "Average Survivors" in summary.
    # I'll just run it and parse the output.
    try:
        main()
    except SystemExit:
        pass
