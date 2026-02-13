import sys
import os
import matplotlib.pyplot as plt

# Adds the parent directory to the path so we can import src
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.ground_truth import InterceptCalculator

#defualt init main function
def main():
    # 1. Create the calculator
    calc = InterceptCalculator()

    # 2. Example: Test an engagement
    threat = "DF-21"
    defense = "SM-6"

    # Get the raw probability
    prob = calc.get_pk(defense, threat)
    print(f"Probability of {defense} hitting {threat}: {prob*100:.1f}%")

    # Check if it actually hit
    if calc.is_intercept_successful(defense, threat):
        print(">> INTERCEPT SUCCESSFUL")
    else:
        print(">> INTERCEPT FAILED - LEAKER!")


#function to test an interception x number of times and report the intercept rate
def test_interception(calc, defense, threat, num_tests):
    success_count = 0
    for _ in range(num_tests):
        if calc.is_intercept_successful(defense, threat):
            success_count += 1
    intercept_rate = success_count / num_tests
    return intercept_rate

import matplotlib.pyplot as plt

def get_intercept_histogram(calc, defense, threat, num_tests):
    results = [1 if calc.is_intercept_successful(defense, threat) else 0 for _ in range(num_tests)]
    intercept_rate = sum(results) / num_tests

    plt.hist(results, bins=[-0.5, 0.5, 1.5], rwidth=0.7, color='skyblue', edgecolor='black')
    plt.xticks([0, 1], ['Failure', 'Success'])
    plt.title(f"Intercept Results: {defense} vs {threat}\nSuccess Rate: {intercept_rate:.2%}")
    plt.xlabel("Outcome")
    plt.ylabel("Frequency")
    plt.show()

    return intercept_rate



if __name__ == "__main__":
    calc = InterceptCalculator()
    defense = "SM-6"
    threat = "DF-21"
    num_tests = 1000
    main()
    print(test_interception(calc, defense, threat, num_tests))
    get_intercept_histogram(calc, defense, threat, num_tests)