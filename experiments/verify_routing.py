"""
Statistical verification of network routing probabilities.

Compares empirical routing frequencies with
theoretical probabilities using chi-square
goodness-of-fit tests.
"""

from pathlib import Path
from collections import Counter

import pandas as pd

from scipy.stats import chisquare

from src.network import NetworkSimulation


# ==================================================
# 1. EXPERIMENT SETTINGS
# ==================================================

NUM_PACKETS = 100000
SEED = 42
SIGNIFICANCE_LEVEL = 0.05

OUTPUT_DIR = Path("results/tables")


# ==================================================
# 2. ROUTING EXPERIMENT
# ==================================================

def run_routing_experiment():

    simulation = NetworkSimulation(seed=SEED)

    node2_counts = Counter()
    node3_counts = Counter()
    path_counts = Counter()

    for _ in range(NUM_PACKETS):

        next_node = simulation.select_next_node(2)

        node2_counts[next_node] += 1

        if next_node == 3:

            destination = simulation.select_next_node(3)

            node3_counts[destination] += 1

            if destination == 4:

                path_counts["CPU"] += 1

            elif destination == 5:

                path_counts["GPU"] += 1

            else:

                raise RuntimeError(
                    "Invalid Node 3 destination."
                )

        elif next_node == 6:

            path_counts["Quarantine"] += 1

        else:

            raise RuntimeError(
                "Invalid Node 2 destination."
            )

    return node2_counts, node3_counts, path_counts


# ==================================================
# 3. STATISTICAL VERIFICATION
# ==================================================

def verify_probabilities(
    experiment,
    observed_counts,
    expected_probabilities
):

    total = sum(observed_counts.values())

    categories = list(
        expected_probabilities.keys()
    )

    observed = [
        observed_counts[category]
        for category in categories
    ]

    expected = [
        total * expected_probabilities[category]
        for category in categories
    ]

    chi2_statistic, p_value = chisquare(
        f_obs=observed,
        f_exp=expected
    )

    rows = []

    for category in categories:

        observed_count = observed_counts[category]

        observed_probability = (
            observed_count / total
        )

        expected_probability = (
            expected_probabilities[category]
        )

        rows.append({
            "experiment": experiment,
            "category": category,
            "sample_size": total,
            "observed_count": observed_count,
            "expected_count":
                total * expected_probability,
            "observed_probability":
                observed_probability,
            "expected_probability":
                expected_probability,
            "absolute_error":
                abs(
                    observed_probability
                    - expected_probability
                )
        })

    summary = {
        "experiment": experiment,
        "sample_size": total,
        "chi_square": chi2_statistic,
        "degrees_of_freedom":
            len(categories) - 1,
        "p_value": p_value,
        "reject_null":
            p_value < SIGNIFICANCE_LEVEL
    }

    return rows, summary


# ==================================================
# 4. MAIN EXPERIMENT
# ==================================================

def main():

    node2_counts, node3_counts, path_counts = (
        run_routing_experiment()
    )

    experiments = [
        (
            "Node 2 Routing",
            node2_counts,
            {3: 0.9, 6: 0.1}
        ),
        (
            "Node 3 Routing",
            node3_counts,
            {4: 0.6, 5: 0.4}
        ),
        (
            "End-to-End Paths",
            path_counts,
            {
                "CPU": 0.54,
                "GPU": 0.36,
                "Quarantine": 0.10
            }
        )
    ]

    all_rows = []
    summaries = []

    for name, counts, probabilities in experiments:

        rows, summary = verify_probabilities(
            name,
            counts,
            probabilities
        )

        all_rows.extend(rows)
        summaries.append(summary)

    results = pd.DataFrame(all_rows)

    test_results = pd.DataFrame(summaries)

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    results.to_csv(
        OUTPUT_DIR / "routing_verification.csv",
        index=False
    )

    test_results.to_csv(
        OUTPUT_DIR / "routing_chi_square_tests.csv",
        index=False
    )

    print("\nROUTING PROBABILITY VERIFICATION\n")

    print(
        results.to_string(
            index=False,
            float_format=lambda x: f"{x:.6f}"
        )
    )

    print("\nCHI-SQUARE GOODNESS-OF-FIT TESTS\n")

    print(
        test_results.to_string(
            index=False,
            float_format=lambda x: f"{x:.6f}"
        )
    )


if __name__ == "__main__":

    main()
