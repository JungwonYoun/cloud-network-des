"""Statistical analysis of traffic sensitivity experiments."""

from pathlib import Path
from itertools import combinations

import numpy as np
import pandas as pd
from scipy import stats

from experiments.statistical_analysis import (
    calculate_confidence_interval
)


TABLE_DIR = Path("results/tables")

TRAFFIC_SCENARIOS = [
    "low",
    "normal",
    "moderate_high",
    "high",
    "elevated_background"
]

CONFIGURATIONS = [
    "baseline",
    "upgrade_A",
    "upgrade_B",
    "upgrade_C",
    "upgrade_D"
]

UPGRADES = CONFIGURATIONS[1:]

EXPECTED_SEEDS = set(range(2000, 2008))

ALPHA = 0.05

NETWORK_METRICS = [
    "throughput_packets_per_second",
    "mean_latency_ms",
    "p99_latency_ms",
    "blocking_probability_node3"
]

NODE_METRICS = [
    "utilization",
    "average_queue_length",
    "average_number_in_system",
    "mean_waiting_time_ms",
    "mean_service_time_ms",
    "mean_blocking_time_ms",
    "mean_residence_time_ms",
    "blocking_fraction",
    "server_occupancy"
]

TEST_METRICS = [
    "p99_latency_ms",
    "mean_latency_ms"
]


# ============================================================
# 1. Load and verify input data
# ============================================================

def load_data():

    network = pd.read_csv(
        TABLE_DIR / "sensitivity_network.csv"
    )

    nodes = pd.read_csv(
        TABLE_DIR / "sensitivity_nodes.csv"
    )

    verification = pd.read_csv(
        TABLE_DIR / "sensitivity_verification.csv"
    )

    assert len(network) == 200
    assert len(nodes) == 1400
    assert len(verification) == 200

    assert verification["all_checks_passed"].all()

    assert not network.duplicated(
        ["traffic_scenario", "scenario", "seed"]
    ).any()

    assert not nodes.duplicated(
        ["traffic_scenario", "scenario", "seed", "node_id"]
    ).any()

    assert np.isfinite(
        network[NETWORK_METRICS].to_numpy(dtype=float)
    ).all()

    assert np.isfinite(
        nodes[NODE_METRICS].to_numpy(dtype=float)
    ).all()

    for traffic in TRAFFIC_SCENARIOS:

        selected = network[
            network["traffic_scenario"] == traffic
        ]

        assert len(selected) == 40

        for scenario in CONFIGURATIONS:

            group = selected[
                selected["scenario"] == scenario
            ]

            assert len(group) == 8
            assert set(group["seed"]) == EXPECTED_SEEDS
            assert group["crn_enabled"].all()

            node_group = nodes[
                (nodes["traffic_scenario"] == traffic)
                & (nodes["scenario"] == scenario)
            ]

            assert len(node_group) == 56

            for node_id in range(1, 8):

                node_rows = node_group[
                    node_group["node_id"] == node_id
                ]

                assert len(node_rows) == 8
                assert set(node_rows["seed"]) == EXPECTED_SEEDS

        arrivals = selected.pivot(
            index="seed",
            columns="scenario",
            values="observation_arrivals"
        )

        assert not arrivals.isna().any().any()
        assert (arrivals.nunique(axis=1) == 1).all()

        for column in [
            "min_rate",
            "peak_rate",
            "warmup_time_ms",
            "observation_time_ms"
        ]:

            assert selected[column].nunique() == 1

    print("\nINPUT DATA VERIFICATION\n")
    print(f"Network records: {len(network)}")
    print(f"Node records: {len(nodes)}")
    print("Replication completeness: PASS")
    print("Seed pairing: PASS")
    print("Experiment settings: PASS")
    print("CRN configuration: PASS")
    print("Missing metric values: NONE")
    print("Input data verification: PASS")

    return network, nodes


# ============================================================
# 2. Confidence intervals
# ============================================================

def calculate_network_intervals(network):

    records = []

    for (traffic, scenario), group in network.groupby(
        ["traffic_scenario", "scenario"]
    ):

        for metric in NETWORK_METRICS:

            result = calculate_confidence_interval(
                group[metric].to_numpy(dtype=float)
            )

            records.append({
                "traffic_scenario": traffic,
                "scenario": scenario,
                "metric": metric,
                **result
            })

    return pd.DataFrame(records)


def calculate_node_intervals(nodes):

    records = []

    grouping = [
        "traffic_scenario",
        "scenario",
        "node_id",
        "node_name"
    ]

    for keys, group in nodes.groupby(grouping):

        traffic, scenario, node_id, node_name = keys

        for metric in NODE_METRICS:

            result = calculate_confidence_interval(
                group[metric].to_numpy(dtype=float)
            )

            records.append({
                "traffic_scenario": traffic,
                "scenario": scenario,
                "node_id": node_id,
                "node_name": node_name,
                "metric": metric,
                **result
            })

    return pd.DataFrame(records)


# ============================================================
# 3. Holm multiple-comparison adjustment
# ============================================================

def holm_adjustment(p_values):

    p_values = np.asarray(p_values, dtype=float)

    n = len(p_values)

    order = np.argsort(p_values)

    sorted_p = p_values[order]

    adjusted_sorted = np.maximum.accumulate(
        sorted_p * (n - np.arange(n))
    )

    adjusted_sorted = np.minimum(
        adjusted_sorted, 1.0
    )

    adjusted = np.empty(n)

    adjusted[order] = adjusted_sorted

    return adjusted


# ============================================================
# 4. Paired statistical comparison
# ============================================================

def paired_comparison(x, y):

    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)

    differences = x - y

    n = len(differences)

    assert n == 8

    mean_difference = differences.mean()

    std_difference = differences.std(ddof=1)

    standard_error = std_difference / np.sqrt(n)

    t_critical = stats.t.ppf(
        1 - ALPHA / 2, df=n - 1
    )

    ci_lower = (
        mean_difference
        - t_critical * standard_error
    )

    ci_upper = (
        mean_difference
        + t_critical * standard_error
    )

    if std_difference == 0:

        if mean_difference == 0:

            t_statistic = 0.0
            p_value = 1.0

        else:

            t_statistic = np.sign(mean_difference) * np.inf
            p_value = 0.0

        shapiro_p = np.nan

    else:

        test = stats.ttest_rel(x, y)

        t_statistic = float(test.statistic)
        p_value = float(test.pvalue)

        manual_t = (
            mean_difference / standard_error
        )

        manual_p = (
            2 * stats.t.sf(abs(manual_t), df=n - 1)
        )

        assert np.isclose(t_statistic, manual_t)
        assert np.isclose(p_value, manual_p)

        shapiro_p = float(
            stats.shapiro(differences).pvalue
        )

    variance_x = x.var(ddof=1)
    variance_y = y.var(ddof=1)

    unpaired_variance = variance_x + variance_y

    paired_variance = differences.var(ddof=1)

    if unpaired_variance > 0:

        variance_reduction = (
            1 - paired_variance / unpaired_variance
        ) * 100

    else:

        variance_reduction = np.nan

    if variance_x > 0 and variance_y > 0:

        correlation = np.corrcoef(x, y)[0, 1]

    else:

        correlation = np.nan

    return {
        "n": n,
        "degrees_of_freedom": n - 1,
        "mean_x": x.mean(),
        "mean_y": y.mean(),
        "mean_difference": mean_difference,
        "std_difference": std_difference,
        "standard_error": standard_error,
        "t_statistic": t_statistic,
        "p_value": p_value,
        "ci_lower": ci_lower,
        "ci_upper": ci_upper,
        "shapiro_p": shapiro_p,
        "paired_correlation": correlation,
        "paired_variance": paired_variance,
        "unpaired_variance": unpaired_variance,
        "variance_reduction_pct": variance_reduction
    }


def run_paired_tests(network):

    records = []
    difference_records = []

    for traffic in TRAFFIC_SCENARIOS:

        selected = network[
            network["traffic_scenario"] == traffic
        ]

        for metric in TEST_METRICS:

            paired = selected.pivot(
                index="seed",
                columns="scenario",
                values=metric
            ).sort_index()

            assert not paired.isna().any().any()

            for scenario_x, scenario_y in combinations(
                UPGRADES, 2
            ):

                x = paired[scenario_x].to_numpy()
                y = paired[scenario_y].to_numpy()

                result = paired_comparison(x, y)

                records.append({
                    "traffic_scenario": traffic,
                    "metric": metric,
                    "scenario_x": scenario_x,
                    "scenario_y": scenario_y,
                    **result
                })

                for seed, vx, vy in zip(
                    paired.index, x, y
                ):

                    difference_records.append({
                        "traffic_scenario": traffic,
                        "metric": metric,
                        "scenario_x": scenario_x,
                        "scenario_y": scenario_y,
                        "seed": seed,
                        "value_x": vx,
                        "value_y": vy,
                        "difference": vx - vy
                    })

    tests = pd.DataFrame(records)

    differences = pd.DataFrame(difference_records)

    # Six comparisons within each traffic and metric.

    tests["p_value_holm"] = (
        tests.groupby(
            ["traffic_scenario", "metric"]
        )["p_value"].transform(holm_adjustment)
    )

    # Additional adjustment across all 30 comparisons
    # for each metric.

    tests["p_value_holm_global"] = (
        tests.groupby("metric")["p_value"]
        .transform(holm_adjustment)
    )

    tests["reject_h0"] = (
        tests["p_value_holm"] < ALPHA
    )

    tests["reject_h0_global"] = (
        tests["p_value_holm_global"] < ALPHA
    )

    def identify_better(row, rejection_column):

        if not row[rejection_column]:
            return "none"

        if row["mean_difference"] < 0:
            return row["scenario_x"]

        if row["mean_difference"] > 0:
            return row["scenario_y"]

        return "none"

    tests["significantly_better"] = tests.apply(
        lambda row: identify_better(row, "reject_h0"),
        axis=1
    )

    tests["significantly_better_global"] = tests.apply(
        lambda row: identify_better(
            row, "reject_h0_global"
        ),
        axis=1
    )

    return tests, differences


# ============================================================
# 5. Robustness summary
# ============================================================

def create_robustness_summary(network, tests):

    records = []

    for traffic in TRAFFIC_SCENARIOS:

        selected = network[
            network["traffic_scenario"] == traffic
        ]

        means = selected.groupby(
            "scenario"
        )[NETWORK_METRICS].mean()

        upgrades = means.loc[UPGRADES]

        best_p99 = upgrades["p99_latency_ms"].idxmin()

        best_mean = upgrades["mean_latency_ms"].idxmin()

        candidate = "upgrade_B"

        baseline_p99 = means.loc[
            "baseline", "p99_latency_ms"
        ]

        candidate_p99 = means.loc[
            candidate, "p99_latency_ms"
        ]

        candidate_tests = tests[
            (tests["traffic_scenario"] == traffic)
            & (tests["metric"] == "p99_latency_ms")
            & (
                (tests["scenario_x"] == candidate)
                | (tests["scenario_y"] == candidate)
            )
        ]

        assert len(candidate_tests) == 3

        significant_wins = (
            candidate_tests["significantly_better"]
            == candidate
        ).sum()

        global_wins = (
            candidate_tests[
                "significantly_better_global"
            ] == candidate
        ).sum()

        records.append({
            "traffic_scenario": traffic,
            "best_p99_configuration": best_p99,
            "best_mean_configuration": best_mean,
            "baseline_p99_ms": baseline_p99,
            "candidate_p99_ms": candidate_p99,
            "candidate_p99_reduction_pct": (
                1 - candidate_p99 / baseline_p99
            ) * 100,
            "candidate_p99_rank": int(
                upgrades["p99_latency_ms"]
                .rank(method="min")[candidate]
            ),
            "significant_wins": significant_wins,
            "global_significant_wins": global_wins,
            "total_comparisons": 3
        })

    return pd.DataFrame(records)


# ============================================================
# 6. Statistical verification
# ============================================================

def verify_analysis(
    network_ci,
    node_ci,
    tests,
    differences,
    robustness
):

    assert len(network_ci) == 100
    assert len(node_ci) == 1575
    assert len(tests) == 60
    assert len(differences) == 480
    assert len(robustness) == 5

    for table in [network_ci, node_ci]:

        assert (table["n"] == 8).all()

        assert (
            table["degrees_of_freedom"] == 7
        ).all()

        assert (
            table["ci_lower"] <= table["mean"]
        ).all()

        assert (
            table["ci_upper"] >= table["mean"]
        ).all()

    assert (tests["n"] == 8).all()

    assert (
        tests["degrees_of_freedom"] == 7
    ).all()

    for column in [
        "p_value",
        "p_value_holm",
        "p_value_holm_global"
    ]:

        assert tests[column].between(0, 1).all()

    assert (
        tests["p_value_holm"]
        >= tests["p_value"] - 1e-12
    ).all()

    assert (
        tests["p_value_holm_global"]
        >= tests["p_value_holm"] - 1e-12
    ).all()

    assert np.allclose(
        differences["difference"],
        differences["value_x"]
        - differences["value_y"]
    )

    print("\nSTATISTICAL ANALYSIS VERIFICATION\n")

    print("Network confidence intervals: 100/100")
    print("Node confidence intervals: 1575/1575")
    print("Paired t-tests: 60/60")
    print("Paired difference records: 480/480")
    print("Robustness summaries: 5/5")
    print("Confidence interval consistency: PASS")
    print("Manual t-statistic verification: PASS")
    print("Manual p-value verification: PASS")
    print("Holm adjustment consistency: PASS")

    print("\nAll statistical analysis checks passed.")


# ============================================================
# 7. Save results
# ============================================================

def save_results(tables):

    for filename, table in tables.items():

        output = TABLE_DIR / filename

        table.to_csv(output, index=False)

        print(f"Saved: {output} ({len(table)} rows)")


# ============================================================
# 8. Print analysis results
# ============================================================

def print_results(network_ci, tests, robustness):

    for traffic in TRAFFIC_SCENARIOS:

        print("\n" + "=" * 70)
        print(f"TRAFFIC SCENARIO: {traffic}")
        print("=" * 70)

        for metric in TEST_METRICS:

            intervals = network_ci[
                (network_ci["traffic_scenario"] == traffic)
                & (network_ci["metric"] == metric)
            ]

            print(f"\n95% CONFIDENCE INTERVALS: {metric}\n")

            print(
                intervals[[
                    "scenario",
                    "mean",
                    "std",
                    "ci_lower",
                    "ci_upper"
                ]].round(6).to_string(index=False)
            )

            selected = tests[
                (tests["traffic_scenario"] == traffic)
                & (tests["metric"] == metric)
            ]

            print(f"\nPAIRED T-TESTS: {metric}\n")

            print(
                selected[[
                    "scenario_x",
                    "scenario_y",
                    "mean_difference",
                    "t_statistic",
                    "p_value",
                    "p_value_holm",
                    "p_value_holm_global",
                    "ci_lower",
                    "ci_upper",
                    "significantly_better"
                ]].round(6).to_string(index=False)
            )

    print("\nNORMALITY AND CRN DIAGNOSTICS\n")

    print(
        tests[[
            "traffic_scenario",
            "metric",
            "scenario_x",
            "scenario_y",
            "shapiro_p",
            "paired_correlation",
            "variance_reduction_pct"
        ]].round(6).to_string(index=False)
    )

    print("\nROBUSTNESS SUMMARY\n")

    print(
        robustness.round(4).to_string(index=False)
    )

    print("\nOVERALL CANDIDATE PERFORMANCE\n")

    best_count = (
        robustness["best_p99_configuration"]
        == "upgrade_B"
    ).sum()

    mean_count = (
        robustness["best_mean_configuration"]
        == "upgrade_B"
    ).sum()

    print(f"Best observed P99 ranking: {best_count}/5")

    print(f"Best observed mean ranking: {mean_count}/5")

    print(
        "Significant P99 wins "
        "(within-traffic Holm correction): "
        f"{robustness['significant_wins'].sum()}/15"
    )

    print(
        "Significant P99 wins "
        "(global Holm correction): "
        f"{robustness['global_significant_wins'].sum()}/15"
    )

    print("\nSensitivity statistical analysis completed.")


# ============================================================
# Main execution
# ============================================================

def main():

    network, nodes = load_data()

    network_ci = calculate_network_intervals(network)

    node_ci = calculate_node_intervals(nodes)

    tests, differences = run_paired_tests(network)

    robustness = create_robustness_summary(
        network, tests
    )

    verify_analysis(
        network_ci,
        node_ci,
        tests,
        differences,
        robustness
    )

    save_results({
        "sensitivity_network_ci.csv": network_ci,
        "sensitivity_nodes_ci.csv": node_ci,
        "sensitivity_paired_tests.csv": tests,
        "sensitivity_paired_differences.csv": differences,
        "sensitivity_robustness_summary.csv": robustness
    })

    print_results(
        network_ci,
        tests,
        robustness
    )


if __name__ == "__main__":
    main()
