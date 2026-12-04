"""Statistical analysis of baseline simulation results."""

from pathlib import Path

import pandas as pd

from src.config import NUM_REPLICATIONS

from experiments.statistical_analysis import (
    calculate_confidence_interval
)


TABLE_DIR = Path("results/tables")


NETWORK_METRICS = {
    "throughput_packets_per_second": "packets/s",
    "mean_latency_ms": "ms",
    "p99_latency_ms": "ms",
    "blocking_probability_node3": "proportion"
}


NODE_METRICS = {
    "utilization": "proportion",
    "average_queue_length": "packets",
    "average_number_in_system": "packets",
    "mean_waiting_time_ms": "ms",
    "mean_service_time_ms": "ms",
    "mean_blocking_time_ms": "ms",
    "mean_residence_time_ms": "ms",
    "blocking_fraction": "proportion",
    "server_occupancy": "proportion"
}


def analyze_network_metrics(network):
    """Calculate confidence intervals for network metrics."""

    records = []

    for metric, unit in NETWORK_METRICS.items():

        result = calculate_confidence_interval(
            network[metric].to_numpy()
        )

        records.append({
            "scenario": "baseline",
            "metric": metric,
            "unit": unit,
            **result
        })

    return pd.DataFrame(records)


def analyze_node_metrics(nodes):
    """Calculate confidence intervals for each processing node."""

    records = []

    for (node_id, node_name), group in nodes.groupby(
        ["node_id", "node_name"]
    ):

        assert len(group) == NUM_REPLICATIONS

        for metric, unit in NODE_METRICS.items():

            result = calculate_confidence_interval(
                group[metric].to_numpy()
            )

            records.append({
                "scenario": "baseline",
                "node_id": node_id,
                "node_name": node_name,
                "metric": metric,
                "unit": unit,
                **result
            })

    return pd.DataFrame(records)


def main():
    """Analyze and save baseline confidence intervals."""

    # Load replication-level results
    network = pd.read_csv(
        TABLE_DIR / "baseline_network.csv"
    )

    nodes = pd.read_csv(
        TABLE_DIR / "baseline_nodes.csv"
    )

    assert len(network) == NUM_REPLICATIONS
    assert len(nodes) == NUM_REPLICATIONS * 7

    # Calculate confidence intervals
    network_ci = analyze_network_metrics(network)
    nodes_ci = analyze_node_metrics(nodes)

    # Verify result dimensions
    assert len(network_ci) == len(NETWORK_METRICS)

    assert len(nodes_ci) == 7 * len(NODE_METRICS)

    assert (
        network_ci["n"] == NUM_REPLICATIONS
    ).all()

    assert (
        nodes_ci["n"] == NUM_REPLICATIONS
    ).all()

    # Save statistical summaries
    network_ci.to_csv(
        TABLE_DIR / "baseline_network_ci.csv",
        index=False
    )

    nodes_ci.to_csv(
        TABLE_DIR / "baseline_nodes_ci.csv",
        index=False
    )

    # Display network-level results
    columns = [
        "metric",
        "mean",
        "std",
        "ci_lower",
        "ci_upper",
        "half_width",
        "relative_half_width_pct",
        "zero_variance"
    ]

    print("\nNETWORK-LEVEL CONFIDENCE INTERVALS\n")

    print(
        network_ci[columns]
        .round(6)
        .to_string(index=False)
    )

    # Display key node-level results
    selected_metrics = [
        "utilization",
        "average_queue_length",
        "mean_waiting_time_ms",
        "mean_residence_time_ms"
    ]

    for metric in selected_metrics:

        selected = nodes_ci[
            nodes_ci["metric"] == metric
        ]

        print(f"\nNODE-LEVEL CI: {metric.upper()}\n")

        print(
            selected[
                [
                    "node_id",
                    "mean",
                    "std",
                    "ci_lower",
                    "ci_upper",
                    "relative_half_width_pct"
                ]
            ]
            .round(6)
            .to_string(index=False)
        )

    # Identify zero-variance results
    print("\nZERO-VARIANCE METRICS\n")

    print(
        network_ci.loc[
            network_ci["zero_variance"],
            ["metric", "mean", "ci_lower", "ci_upper"]
        ].to_string(index=False)
    )

    print(
        nodes_ci.loc[
            nodes_ci["zero_variance"],
            ["node_id", "metric", "mean"]
        ].to_string(index=False)
    )

    # Output summary
    print("\nSTATISTICAL OUTPUT SUMMARY\n")

    print(f"Network CI table: {network_ci.shape}")
    print(f"Node CI table: {nodes_ci.shape}")

    print(
        f"Total confidence intervals: "
        f"{len(network_ci) + len(nodes_ci)}"
    )

    print("\nBaseline statistical analysis completed.")


if __name__ == "__main__":
    main()
