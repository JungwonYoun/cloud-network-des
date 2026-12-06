"""Evaluate resource allocation robustness across traffic conditions."""

from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import binomtest

from experiments.analyze_sensitivity import holm_adjustment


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

NODE_METRICS = [
    "num_servers",
    "arrival_rate_packets_per_second",
    "throughput_packets_per_second",
    "utilization",
    "server_occupancy",
    "average_queue_length",
    "average_number_in_system",
    "mean_waiting_time_ms",
    "mean_service_time_ms",
    "mean_blocking_time_ms",
    "mean_residence_time_ms"
]


# ============================================================
# 1. Load and verify data
# ============================================================

def load_data():

    nodes = pd.read_csv(
        TABLE_DIR / "sensitivity_nodes.csv"
    )

    network = pd.read_csv(
        TABLE_DIR / "sensitivity_network.csv"
    )

    tests = pd.read_csv(
        TABLE_DIR / "sensitivity_paired_tests.csv"
    )

    differences = pd.read_csv(
        TABLE_DIR / "sensitivity_paired_differences.csv"
    )

    assert len(nodes) == 1400
    assert len(network) == 200
    assert len(tests) == 60
    assert len(differences) == 480

    assert not nodes.duplicated([
        "traffic_scenario",
        "scenario",
        "seed",
        "node_id"
    ]).any()

    assert np.isfinite(
        nodes[NODE_METRICS].to_numpy(dtype=float)
    ).all()

    counts = nodes.groupby([
        "traffic_scenario",
        "scenario",
        "node_id"
    ]).size()

    assert len(counts) == 175
    assert (counts == 8).all()

    print("\nINPUT DATA VERIFICATION: PASS")

    return nodes, network, tests, differences


# ============================================================
# 2. Node-level performance summary
# ============================================================

def summarize_nodes(nodes):

    summary = (
        nodes.groupby([
            "traffic_scenario",
            "scenario",
            "node_id",
            "node_name"
        ], as_index=False)[NODE_METRICS]
        .mean()
    )

    summary["utilization_pct"] = (
        summary["utilization"] * 100
    )

    summary["occupancy_pct"] = (
        summary["server_occupancy"] * 100
    )

    summary["waiting_share_pct"] = (
        100
        * summary["mean_waiting_time_ms"]
        / summary["mean_residence_time_ms"]
    )

    return summary


# ============================================================
# 3. Identify bottlenecks
# ============================================================

def identify_bottlenecks(summary):

    records = []

    for traffic in TRAFFIC_SCENARIOS:

        for scenario in CONFIGURATIONS:

            group = summary[
                (summary["traffic_scenario"] == traffic)
                & (summary["scenario"] == scenario)
            ]

            assert len(group) == 7

            waiting = group.loc[
                group["mean_waiting_time_ms"].idxmax()
            ]

            queue = group.loc[
                group["average_queue_length"].idxmax()
            ]

            utilization = group.loc[
                group["utilization"].idxmax()
            ]

            records.append({
                "traffic_scenario": traffic,
                "scenario": scenario,
                "waiting_bottleneck_node":
                    int(waiting["node_id"]),
                "max_waiting_time_ms":
                    waiting["mean_waiting_time_ms"],
                "queue_bottleneck_node":
                    int(queue["node_id"]),
                "max_queue_length":
                    queue["average_queue_length"],
                "utilization_bottleneck_node":
                    int(utilization["node_id"]),
                "max_utilization_pct":
                    utilization["utilization_pct"]
            })

    return pd.DataFrame(records)


# ============================================================
# 4. Compare Configuration A and B
# ============================================================

def compare_a_b(summary):

    columns = [
        "traffic_scenario",
        "node_id",
        "node_name",
        "utilization_pct",
        "average_queue_length",
        "mean_waiting_time_ms",
        "mean_residence_time_ms"
    ]

    a = summary.loc[
        summary["scenario"] == "upgrade_A",
        columns
    ]

    b = summary.loc[
        summary["scenario"] == "upgrade_B",
        columns
    ]

    comparison = a.merge(
        b,
        on=[
            "traffic_scenario",
            "node_id",
            "node_name"
        ],
        suffixes=("_A", "_B"),
        validate="one_to_one"
    )

    for metric in [
        "utilization_pct",
        "average_queue_length",
        "mean_waiting_time_ms",
        "mean_residence_time_ms"
    ]:

        comparison[f"{metric}_B_minus_A"] = (
            comparison[f"{metric}_B"]
            - comparison[f"{metric}_A"]
        )

    return comparison


# ============================================================
# 5. Mean-tail latency trade-off
# ============================================================

def evaluate_tradeoff(network):

    metrics = [
        "mean_latency_ms",
        "p99_latency_ms",
        "throughput_packets_per_second"
    ]

    means = (
        network.groupby([
            "traffic_scenario",
            "scenario"
        ], as_index=False)[metrics]
        .mean()
    )

    records = []

    for traffic in TRAFFIC_SCENARIOS:

        selected = means[
            means["traffic_scenario"] == traffic
        ].set_index("scenario")

        a = selected.loc["upgrade_A"]
        b = selected.loc["upgrade_B"]

        records.append({
            "traffic_scenario": traffic,
            "mean_latency_A_ms":
                a["mean_latency_ms"],
            "mean_latency_B_ms":
                b["mean_latency_ms"],
            "mean_latency_B_minus_A_ms":
                b["mean_latency_ms"]
                - a["mean_latency_ms"],
            "p99_latency_A_ms":
                a["p99_latency_ms"],
            "p99_latency_B_ms":
                b["p99_latency_ms"],
            "p99_latency_B_reduction_pct":
                100 * (
                    1 - b["p99_latency_ms"]
                    / a["p99_latency_ms"]
                ),
            "throughput_A":
                a["throughput_packets_per_second"],
            "throughput_B":
                b["throughput_packets_per_second"]
        })

    return pd.DataFrame(records)


# ============================================================
# 6. Supplementary exact paired sign tests
# ============================================================

def run_sign_tests(differences):

    records = []

    p99 = differences[
        differences["metric"] == "p99_latency_ms"
    ]

    grouping = [
        "traffic_scenario",
        "scenario_x",
        "scenario_y"
    ]

    for keys, group in p99.groupby(grouping):

        traffic, x, y = keys

        assert len(group) == 8

        d = group["difference"].to_numpy()

        ties = np.isclose(
            d, 0, atol=1e-10, rtol=0
        )

        x_wins = int(((d < 0) & ~ties).sum())
        y_wins = int(((d > 0) & ~ties).sum())

        n = x_wins + y_wins

        p_value = (
            binomtest(
                x_wins,
                n,
                p=0.5,
                alternative="two-sided"
            ).pvalue
            if n > 0 else 1.0
        )

        records.append({
            "traffic_scenario": traffic,
            "scenario_x": x,
            "scenario_y": y,
            "x_wins": x_wins,
            "y_wins": y_wins,
            "ties": int(ties.sum()),
            "n_nonzero": n,
            "p_value": p_value
        })

    results = pd.DataFrame(records)

    results["p_value_holm"] = (
        results.groupby("traffic_scenario")["p_value"]
        .transform(holm_adjustment)
    )

    results["p_value_holm_global"] = (
        holm_adjustment(results["p_value"])
    )

    return results


# ============================================================
# 7. Diagnostic summary
# ============================================================

def summarize_diagnostics(tests):

    records = []

    for metric, group in tests.groupby("metric"):

        records.append({
            "metric": metric,
            "total_tests": len(group),
            "normality_rejections": int(
                (group["shapiro_p"] < 0.05).sum()
            ),
            "variance_reduction_positive": int(
                (group["variance_reduction_pct"] > 0).sum()
            ),
            "variance_reduction_negative": int(
                (group["variance_reduction_pct"] < 0).sum()
            ),
            "variance_reduction_zero": int(
                (group["variance_reduction_pct"] == 0).sum()
            ),
            "mean_variance_reduction_pct":
                group["variance_reduction_pct"].mean(),
            "min_variance_reduction_pct":
                group["variance_reduction_pct"].min(),
            "max_variance_reduction_pct":
                group["variance_reduction_pct"].max()
        })

    return pd.DataFrame(records)


# ============================================================
# 8. Verification
# ============================================================

def verify_results(
    summary,
    bottlenecks,
    comparison,
    tradeoff,
    sign_tests,
    diagnostics
):

    assert len(summary) == 175
    assert len(bottlenecks) == 25
    assert len(comparison) == 35
    assert len(tradeoff) == 5
    assert len(sign_tests) == 30
    assert len(diagnostics) == 2

    assert summary["utilization"].between(
        0, 1
    ).all()

    assert (
        summary["mean_waiting_time_ms"] >= 0
    ).all()

    assert (
        summary["average_queue_length"] >= 0
    ).all()

    assert np.allclose(
        summary["mean_residence_time_ms"],
        summary["mean_waiting_time_ms"]
        + summary["mean_service_time_ms"]
        + summary["mean_blocking_time_ms"]
    )

    assert (
        sign_tests["x_wins"]
        + sign_tests["y_wins"]
        + sign_tests["ties"] == 8
    ).all()

    assert sign_tests["p_value"].between(
        0, 1
    ).all()

    assert (
        sign_tests["p_value_holm"]
        >= sign_tests["p_value"] - 1e-12
    ).all()

    assert (
        sign_tests["p_value_holm_global"]
        >= sign_tests["p_value_holm"] - 1e-12
    ).all()

    print("\nROBUSTNESS ANALYSIS VERIFICATION\n")

    print("Node summaries: 175/175")
    print("Bottleneck summaries: 25/25")
    print("A-B node comparisons: 35/35")
    print("Mean-tail trade-off summaries: 5/5")
    print("Supplementary sign tests: 30/30")
    print("Diagnostic summaries: 2/2")
    print("Residence time consistency: PASS")
    print("Sign test consistency: PASS")
    print("Holm adjustment consistency: PASS")
    print("All robustness checks passed.")


# ============================================================
# 9. Print results
# ============================================================

def print_results(
    summary,
    bottlenecks,
    comparison,
    tradeoff,
    sign_tests,
    diagnostics
):

    print("\nBOTTLENECK IDENTIFICATION\n")

    for traffic in TRAFFIC_SCENARIOS:

        selected = bottlenecks[
            bottlenecks["traffic_scenario"] == traffic
        ]

        print(f"\nTRAFFIC: {traffic}\n")

        print(
            selected.drop(
                columns="traffic_scenario"
            ).round(4).to_string(index=False)
        )

    print("\nNODE-LEVEL WAITING TIME COMPARISON (ms)\n")

    for traffic in TRAFFIC_SCENARIOS:

        selected = summary[
            summary["traffic_scenario"] == traffic
        ]

        pivot = selected.pivot(
            index="node_id",
            columns="scenario",
            values="mean_waiting_time_ms"
        )

        print(f"\nTRAFFIC: {traffic}\n")

        print(
            pivot[CONFIGURATIONS]
            .round(4).to_string()
        )

    print("\nCONFIGURATION A VS B: NODE-LEVEL COMPARISON\n")

    print(
        comparison[[
            "traffic_scenario",
            "node_id",
            "utilization_pct_A",
            "utilization_pct_B",
            "mean_waiting_time_ms_A",
            "mean_waiting_time_ms_B",
            "mean_waiting_time_ms_B_minus_A"
        ]].round(4).to_string(index=False)
    )

    print("\nMEAN-TAIL LATENCY TRADE-OFF\n")

    print(
        tradeoff.round(4).to_string(index=False)
    )

    print("\nSUPPLEMENTARY SIGN TESTS: CONFIGURATION B\n")

    candidate_tests = sign_tests[
        (sign_tests["scenario_x"] == "upgrade_B")
        | (sign_tests["scenario_y"] == "upgrade_B")
    ]

    print(
        candidate_tests.round(6).to_string(index=False)
    )

    print("\nNORMALITY AND CRN DIAGNOSTIC SUMMARY\n")

    print(
        diagnostics.round(4).to_string(index=False)
    )


# ============================================================
# Main execution
# ============================================================

def main():

    nodes, network, tests, differences = load_data()

    summary = summarize_nodes(nodes)

    bottlenecks = identify_bottlenecks(summary)

    comparison = compare_a_b(summary)

    tradeoff = evaluate_tradeoff(network)

    sign_tests = run_sign_tests(differences)

    diagnostics = summarize_diagnostics(tests)

    verify_results(
        summary,
        bottlenecks,
        comparison,
        tradeoff,
        sign_tests,
        diagnostics
    )

    outputs = {
        "sensitivity_node_summary.csv": summary,
        "sensitivity_bottleneck_summary.csv": bottlenecks,
        "sensitivity_ab_comparison.csv": comparison,
        "sensitivity_latency_tradeoff.csv": tradeoff,
        "sensitivity_sign_tests.csv": sign_tests,
        "sensitivity_diagnostic_summary.csv": diagnostics
    }

    for filename, table in outputs.items():

        path = TABLE_DIR / filename

        table.to_csv(path, index=False)

        print(f"Saved: {path} ({len(table)} rows)")

    print_results(
        summary,
        bottlenecks,
        comparison,
        tradeoff,
        sign_tests,
        diagnostics
    )

    print("\nRobustness evaluation completed.")


if __name__ == "__main__":
    main()
