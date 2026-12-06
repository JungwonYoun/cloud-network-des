"""Statistical analysis of resource upgrade experiments."""

from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

from src.config import (
    NUM_REPLICATIONS,
    CONFIDENCE_LEVEL
)

from experiments.statistical_analysis import (
    calculate_confidence_interval
)

from experiments.replication_runner import (
    EXPERIMENT_BASE_SEED
)


# ============================================================
# Analysis settings
# ============================================================

TABLE_DIR = Path("results/tables")

ALPHA = 1 - CONFIDENCE_LEVEL

SCENARIOS = [
    "baseline",
    "upgrade_A",
    "upgrade_B",
    "upgrade_C",
    "upgrade_D"
]

UPGRADES = SCENARIOS[1:]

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

COMPARISON_METRICS = [
    "p99_latency_ms",
    "mean_latency_ms"
]


# ============================================================
# Load and verify experiment data
# ============================================================

def load_data():
    """Load baseline and upgrade experiment results."""

    network = pd.concat(
        [
            pd.read_csv(TABLE_DIR / "baseline_network.csv"),
            pd.read_csv(TABLE_DIR / "upgrades_network.csv")
        ],
        ignore_index=True
    )

    nodes = pd.concat(
        [
            pd.read_csv(TABLE_DIR / "baseline_nodes.csv"),
            pd.read_csv(TABLE_DIR / "upgrades_nodes.csv")
        ],
        ignore_index=True
    )

    assert len(network) == 40
    assert len(nodes) == 280

    assert set(network["scenario"]) == set(SCENARIOS)
    assert set(nodes["scenario"]) == set(SCENARIOS)

    assert not network.duplicated(
        ["scenario", "seed"]
    ).any()

    assert not nodes.duplicated(
        ["scenario", "seed", "node_id"]
    ).any()

    expected_seeds = set(
        range(
            EXPERIMENT_BASE_SEED,
            EXPERIMENT_BASE_SEED + NUM_REPLICATIONS
        )
    )

    for table in [network, nodes]:

        assert table["crn_enabled"].all()

        for scenario, group in table.groupby("scenario"):

            assert set(group["seed"]) == expected_seeds

        for column in [
            "min_rate",
            "peak_rate",
            "warmup_time_ms",
            "observation_time_ms"
        ]:
            assert table[column].nunique() == 1

    assert network[NETWORK_METRICS].notna().all().all()
    assert nodes[NODE_METRICS].notna().all().all()

    assert np.isfinite(
        network[NETWORK_METRICS].to_numpy()
    ).all()

    assert np.isfinite(
        nodes[NODE_METRICS].to_numpy()
    ).all()

    print("\nINPUT DATA VERIFICATION\n")
    print("Network records: 40")
    print("Node records: 280")
    print("Seed pairing: PASS")
    print("Experiment settings: PASS")
    print("Missing values: NONE")
    print("Input data verification: PASS")

    return network, nodes


# ============================================================
# Confidence interval estimation
# ============================================================

def calculate_network_intervals(network):
    """Calculate network-level confidence intervals."""

    records = []

    for scenario in SCENARIOS:

        group = network.loc[
            network["scenario"] == scenario
        ]

        assert len(group) == NUM_REPLICATIONS

        for metric in NETWORK_METRICS:

            interval = calculate_confidence_interval(
                group[metric].to_numpy(),
                confidence_level=CONFIDENCE_LEVEL
            )

            records.append({
                "scenario": scenario,
                "metric": metric,
                **interval
            })

    return pd.DataFrame(records)


def calculate_node_intervals(nodes):
    """Calculate node-level confidence intervals."""

    records = []

    for (scenario, node_id), group in nodes.groupby(
        ["scenario", "node_id"]
    ):

        assert len(group) == NUM_REPLICATIONS

        for metric in NODE_METRICS:

            interval = calculate_confidence_interval(
                group[metric].to_numpy(),
                confidence_level=CONFIDENCE_LEVEL
            )

            records.append({
                "scenario": scenario,
                "node_id": node_id,
                "node_name": group["node_name"].iloc[0],
                "metric": metric,
                **interval
            })

    return pd.DataFrame(records)


# ============================================================
# Holm multiple comparison correction
# ============================================================

def holm_adjust(p_values):
    """Return Holm-adjusted p-values in original order."""

    p_values = np.asarray(p_values, dtype=float)

    assert np.isfinite(p_values).all()
    assert ((p_values >= 0) & (p_values <= 1)).all()

    m = len(p_values)

    order = np.argsort(p_values)

    sorted_p = p_values[order]

    adjusted_sorted = (
        (m - np.arange(m)) * sorted_p
    )

    adjusted_sorted = np.maximum.accumulate(
        adjusted_sorted
    )

    adjusted_sorted = np.minimum(
        adjusted_sorted,
        1.0
    )

    adjusted = np.empty(m)

    adjusted[order] = adjusted_sorted

    return adjusted


# ============================================================
# Paired statistical comparisons
# ============================================================

def paired_comparison(network, metric, scenario_x, scenario_y):
    """Compare two configurations using matched seeds."""

    paired = network.pivot(
        index="seed",
        columns="scenario",
        values=metric
    ).sort_index()

    x = paired[scenario_x].to_numpy(dtype=float)
    y = paired[scenario_y].to_numpy(dtype=float)

    assert len(x) == NUM_REPLICATIONS
    assert len(y) == NUM_REPLICATIONS

    differences = x - y

    interval = calculate_confidence_interval(
        differences,
        confidence_level=CONFIDENCE_LEVEL
    )

    n = len(differences)

    mean_difference = np.mean(differences)

    std_difference = np.std(
        differences,
        ddof=1
    )

    if std_difference == 0:
        raise ValueError(
            "Paired differences have zero variance: "
            f"{scenario_x} vs {scenario_y}, {metric}"
        )

    test = stats.ttest_rel(
        x,
        y,
        alternative="two-sided"
    )

    t_statistic = float(test.statistic)
    p_value = float(test.pvalue)

    manual_t = (
        mean_difference
        / (std_difference / np.sqrt(n))
    )

    assert np.isclose(
        t_statistic,
        manual_t
    )

    manual_p = 2 * stats.t.sf(
        abs(manual_t),
        df=n - 1
    )

    assert np.isclose(
        p_value,
        manual_p
    )

    normality_test = stats.shapiro(
        differences
    )

    covariance = np.cov(
        x,
        y,
        ddof=1
    )[0, 1]

    correlation = np.corrcoef(
        x,
        y
    )[0, 1]

    independent_variance = (
        np.var(x, ddof=1)
        + np.var(y, ddof=1)
    )

    paired_variance = np.var(
        differences,
        ddof=1
    )

    assert np.isclose(
        paired_variance,
        independent_variance - 2 * covariance
    )

    variance_reduction_pct = (
        1 - paired_variance / independent_variance
    ) * 100

    record = {
        "metric": metric,
        "scenario_x": scenario_x,
        "scenario_y": scenario_y,
        "n_pairs": n,
        "mean_x": np.mean(x),
        "mean_y": np.mean(y),
        "mean_difference": mean_difference,
        "std_difference": std_difference,
        "standard_error": std_difference / np.sqrt(n),
        "degrees_of_freedom": n - 1,
        "t_statistic": t_statistic,
        "p_value": p_value,
        "ci_lower": interval["ci_lower"],
        "ci_upper": interval["ci_upper"],
        "cohens_dz": mean_difference / std_difference,
        "shapiro_w": float(normality_test.statistic),
        "shapiro_p": float(normality_test.pvalue),
        "paired_correlation": correlation,
        "paired_variance": paired_variance,
        "independent_variance_estimate": independent_variance,
        "variance_reduction_pct": variance_reduction_pct,
        "x_lower_count": int(np.sum(x < y)),
        "y_lower_count": int(np.sum(y < x)),
        "tie_count": int(np.sum(x == y))
    }

    difference_records = []

    for seed, x_value, y_value, difference in zip(
        paired.index,
        x,
        y,
        differences
    ):

        difference_records.append({
            "metric": metric,
            "scenario_x": scenario_x,
            "scenario_y": scenario_y,
            "seed": seed,
            "value_x": x_value,
            "value_y": y_value,
            "difference": difference
        })

    return record, difference_records


def run_paired_tests(network):
    """Compare all six upgrade pairs for each latency metric."""

    records = []
    differences = []

    for metric in COMPARISON_METRICS:

        for scenario_x, scenario_y in combinations(
            UPGRADES,
            2
        ):

            record, pair_records = paired_comparison(
                network,
                metric,
                scenario_x,
                scenario_y
            )

            records.append(record)
            differences.extend(pair_records)

    results = pd.DataFrame(records)

    results["p_value_holm"] = np.nan

    # Correct the six comparisons separately for each metric.
    for metric, group in results.groupby("metric"):

        results.loc[
            group.index,
            "p_value_holm"
        ] = holm_adjust(
            group["p_value"].to_numpy()
        )

    results["reject_h0_unadjusted"] = (
        results["p_value"] < ALPHA
    )

    results["reject_h0_holm"] = (
        results["p_value_holm"] < ALPHA
    )

    results["significantly_better"] = "none"

    for index, row in results.iterrows():

        if row["reject_h0_holm"]:

            if row["mean_difference"] > 0:

                results.loc[
                    index,
                    "significantly_better"
                ] = row["scenario_y"]

            else:

                results.loc[
                    index,
                    "significantly_better"
                ] = row["scenario_x"]

    return results, pd.DataFrame(differences)


# ============================================================
# Descriptive performance summary
# ============================================================

def create_performance_summary(network):

    summary = (
        network.groupby("scenario")[NETWORK_METRICS]
        .mean()
        .reindex(SCENARIOS)
        .reset_index()
    )

    baseline = summary.loc[
        summary["scenario"] == "baseline"
    ].iloc[0]

    for metric in COMPARISON_METRICS:

        summary[f"{metric}_reduction_pct"] = (
            1 - summary[metric] / baseline[metric]
        ) * 100

    return summary


# ============================================================
# Verification
# ============================================================

def verify_analysis(
    network_ci,
    node_ci,
    paired_tests,
    paired_differences
):

    assert len(network_ci) == 20
    assert len(node_ci) == 315
    assert len(paired_tests) == 12
    assert len(paired_differences) == 96

    for table in [network_ci, node_ci]:

        assert (table["n"] == NUM_REPLICATIONS).all()

        assert (
            table["degrees_of_freedom"]
            == NUM_REPLICATIONS - 1
        ).all()

        assert (
            table["ci_lower"] <= table["mean"]
        ).all()

        assert (
            table["mean"] <= table["ci_upper"]
        ).all()

    assert (
        paired_tests["n_pairs"]
        == NUM_REPLICATIONS
    ).all()

    assert (
        paired_tests["p_value_holm"]
        >= paired_tests["p_value"] - 1e-12
    ).all()

    assert (
        paired_tests["p_value_holm"] <= 1
    ).all()

    assert (
        paired_tests["ci_lower"]
        <= paired_tests["mean_difference"]
    ).all()

    assert (
        paired_tests["mean_difference"]
        <= paired_tests["ci_upper"]
    ).all()

    for metric, group in paired_tests.groupby("metric"):

        assert len(group) == 6

    assert not paired_differences.duplicated(
        [
            "metric",
            "scenario_x",
            "scenario_y",
            "seed"
        ]
    ).any()

    print("\nSTATISTICAL ANALYSIS VERIFICATION\n")
    print("Network confidence intervals: 20/20")
    print("Node confidence intervals: 315/315")
    print("Paired t-tests: 12/12")
    print("Paired difference records: 96/96")
    print("Manual t-statistic verification: PASS")
    print("Manual p-value verification: PASS")
    print("Holm adjustment consistency: PASS")
    print("All statistical analysis checks passed.")


# ============================================================
# Output
# ============================================================

def print_results(summary, network_ci, paired_tests):

    print("\nNETWORK PERFORMANCE SUMMARY\n")

    print(
        summary.round(4).to_string(index=False)
    )

    for metric in COMPARISON_METRICS:

        print(f"\n95% CONFIDENCE INTERVALS: {metric}\n")

        selected = network_ci.loc[
            network_ci["metric"] == metric
        ]

        print(
            selected[
                [
                    "scenario",
                    "mean",
                    "std",
                    "ci_lower",
                    "ci_upper"
                ]
            ].round(6).to_string(index=False)
        )

        print(f"\nPAIRED T-TEST RESULTS: {metric}\n")

        selected = paired_tests.loc[
            paired_tests["metric"] == metric
        ]

        print(
            selected[
                [
                    "scenario_x",
                    "scenario_y",
                    "mean_difference",
                    "t_statistic",
                    "p_value",
                    "p_value_holm",
                    "ci_lower",
                    "ci_upper",
                    "significantly_better"
                ]
            ].round(6).to_string(index=False)
        )

    print("\nNORMALITY AND CRN DIAGNOSTICS\n")

    print(
        paired_tests[
            [
                "metric",
                "scenario_x",
                "scenario_y",
                "shapiro_p",
                "paired_correlation",
                "variance_reduction_pct"
            ]
        ].round(6).to_string(index=False)
    )

    print("\nPRIMARY METRIC RANKING\n")

    ranking = (
        summary.loc[
            summary["scenario"] != "baseline"
        ]
        .sort_values("p99_latency_ms")
    )

    print(
        ranking[
            [
                "scenario",
                "p99_latency_ms",
                "p99_latency_ms_reduction_pct"
            ]
        ].round(4).to_string(index=False)
    )

    candidate = ranking.iloc[0]["scenario"]

    primary_tests = paired_tests.loc[
        paired_tests["metric"] == "p99_latency_ms"
    ]

    candidate_tests = primary_tests.loc[
        (primary_tests["scenario_x"] == candidate)
        | (primary_tests["scenario_y"] == candidate)
    ]

    wins = (
        candidate_tests["significantly_better"]
        == candidate
    ).sum()

    print(f"\nBest observed configuration: {candidate}")

    print(
        f"Significant P99 improvements after Holm correction: "
        f"{wins}/3"
    )

    if wins == 3:

        print(
            "The candidate has significantly lower mean "
            "replication-level P99 latency than all "
            "three tested alternatives."
        )

    else:

        print(
            "The candidate has the lowest observed P99 "
            "latency, but superiority over every "
            "alternative has not been established."
        )


# ============================================================
# Main execution
# ============================================================

def main():

    network, nodes = load_data()

    network_ci = calculate_network_intervals(network)

    node_ci = calculate_node_intervals(nodes)

    paired_tests, paired_differences = run_paired_tests(
        network
    )

    summary = create_performance_summary(network)

    verify_analysis(
        network_ci,
        node_ci,
        paired_tests,
        paired_differences
    )

    outputs = {
        "upgrades_network_ci": network_ci,
        "upgrades_nodes_ci": node_ci,
        "upgrade_paired_tests": paired_tests,
        "upgrade_paired_differences": paired_differences,
        "upgrade_performance_summary": summary
    }

    for name, table in outputs.items():

        output = TABLE_DIR / f"{name}.csv"

        table.to_csv(
            output,
            index=False
        )

        print(
            f"Saved: {output} ({len(table)} rows)"
        )

    print_results(
        summary,
        network_ci,
        paired_tests
    )

    print("\nUpgrade statistical analysis completed.")


if __name__ == "__main__":
    main()
