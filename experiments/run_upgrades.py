"""Execute and verify all resource upgrade experiments."""

from time import perf_counter

import numpy as np
import pandas as pd

from src.config import (
    NUM_REPLICATIONS,
    ADDITIONAL_RESOURCES,
    NODE_CONFIG
)

from src.resources import create_resource_configuration

from experiments.replication_runner import (
    EXPERIMENT_BASE_SEED,
    run_experiment,
    save_experiment_results
)


# ============================================================
# Upgrade configurations
# ============================================================

UPGRADE_CONFIGURATIONS = {
    "upgrade_A": {1: 2},
    "upgrade_B": {1: 1, 6: 1},
    "upgrade_C": {1: 1, 5: 1},
    "upgrade_D": {1: 1, 2: 1}
}

RESULT_CATEGORIES = [
    "network",
    "nodes",
    "littles_law",
    "verification"
]


# ============================================================
# Configuration verification
# ============================================================

def verify_configurations():
    """Verify that every upgrade uses exactly two resources."""

    baseline_servers = sum(
        node["servers"]
        for node in NODE_CONFIG.values()
    )

    expected_servers = (
        baseline_servers + ADDITIONAL_RESOURCES
    )

    print("\nRESOURCE CONFIGURATION VERIFICATION\n")

    for name, allocation in UPGRADE_CONFIGURATIONS.items():

        config = create_resource_configuration(
            allocation
        )

        total_servers = sum(
            node["servers"]
            for node in config.values()
        )

        assert sum(allocation.values()) == (
            ADDITIONAL_RESOURCES
        )

        assert total_servers == expected_servers

        for node_id in NODE_CONFIG:

            expected = (
                NODE_CONFIG[node_id]["servers"]
                + allocation.get(node_id, 0)
            )

            assert config[node_id]["servers"] == expected

        print(
            f"{name}: "
            f"allocation={allocation}, "
            f"servers={total_servers}, PASS"
        )


# ============================================================
# Upgrade experiments
# ============================================================

def run_all_upgrades():
    """Run all upgrade configurations."""

    collected = {
        category: []
        for category in RESULT_CATEGORIES
    }

    for name, allocation in UPGRADE_CONFIGURATIONS.items():

        print("\n" + "=" * 65)
        print(f"RUNNING CONFIGURATION: {name}")
        print(f"Resource allocation: {allocation}")
        print("=" * 65)

        start_time = perf_counter()

        results = run_experiment(
            scenario_name=name,
            allocation=allocation,
            num_replications=NUM_REPLICATIONS,
            base_seed=EXPERIMENT_BASE_SEED
        )

        for category in RESULT_CATEGORIES:

            collected[category].append(
                results[category]
            )

        elapsed = perf_counter() - start_time

        print(
            f"\n{name} completed in "
            f"{elapsed:.2f} seconds."
        )

    combined = {
        category: pd.concat(
            tables,
            ignore_index=True
        )
        for category, tables in collected.items()
    }

    return combined


# ============================================================
# Experiment output verification
# ============================================================

def verify_upgrade_results(results):
    """Verify completeness and consistency of upgrade results."""

    network = results["network"]
    nodes = results["nodes"]
    little = results["littles_law"]
    verification = results["verification"]

    num_configs = len(UPGRADE_CONFIGURATIONS)

    num_runs = (
        num_configs * NUM_REPLICATIONS
    )

    num_nodes = 7

    expected_seeds = set(
        range(
            EXPERIMENT_BASE_SEED,
            EXPERIMENT_BASE_SEED + NUM_REPLICATIONS
        )
    )

    expected_scenarios = set(
        UPGRADE_CONFIGURATIONS
    )

    assert len(network) == num_runs
    assert len(nodes) == num_runs * num_nodes
    assert len(little) == num_runs * num_nodes
    assert len(verification) == num_runs

    assert set(network["scenario"]) == expected_scenarios

    for category, table in results.items():

        assert set(table["scenario"]) == expected_scenarios

        assert table["crn_enabled"].all()

        assert (table["total_servers"] == 24).all()

        keys = [
            "scenario",
            "replication"
        ]

        if category in ["nodes", "littles_law"]:
            keys.append("node_id")

        assert not table.duplicated(keys).any()

        for scenario, group in table.groupby("scenario"):

            assert set(group["seed"]) == expected_seeds

            assert set(group["replication"]) == set(
                range(1, NUM_REPLICATIONS + 1)
            )

            assert (
                group["seed"]
                == EXPERIMENT_BASE_SEED
                + group["replication"] - 1
            ).all()

            if category in ["nodes", "littles_law"]:

                for _, replication in group.groupby(
                    "replication"
                ):

                    assert set(
                        replication["node_id"]
                    ) == set(range(1, 8))

    assert verification["all_checks_passed"].all()

    assert network["packet_conservation_passed"].all()

    assert (
        network["incomplete_observation_packets"] == 0
    ).all()

    assert (
        network["latency_sample_size"]
        == network["observation_arrivals"]
    ).all()

    assert little["corrected_L_passed"].all()
    assert little["corrected_Lq_passed"].all()

    assert (
        nodes["incomplete_visits"] == 0
    ).all()

    assert np.allclose(
        nodes["server_occupancy"],
        nodes["utilization"] + nodes["blocking_fraction"]
    )

    assert np.allclose(
        nodes["average_number_in_system"],
        nodes["average_queue_length"]
        + nodes["num_servers"] * nodes["server_occupancy"]
    )

    for name, allocation in UPGRADE_CONFIGURATIONS.items():

        selected = nodes.loc[
            nodes["scenario"] == name
        ]

        for node_id in range(1, 8):

            expected = (
                NODE_CONFIG[node_id]["servers"]
                + allocation.get(node_id, 0)
            )

            actual = selected.loc[
                selected["node_id"] == node_id,
                "num_servers"
            ]

            assert (actual == expected).all()

    print("\nUPGRADE EXPERIMENT VERIFICATION\n")

    print(f"Configurations: {num_configs}")
    print(f"Total replications: {num_runs}")
    print(f"Network records: {len(network)}")
    print(f"Node records: {len(nodes)}")
    print(f"Little's Law records: {len(little)}")
    print(f"Verification records: {len(verification)}")

    print("\nResource allocation: PASS")
    print("Replication completeness: PASS")
    print("Seed consistency: PASS")
    print("CRN configuration: PASS")
    print("Packet conservation: PASS")
    print("Latency completeness: PASS")
    print("Node occupancy consistency: PASS")
    print("Node population consistency: PASS")

    print(
        f"Corrected Little's Law L: "
        f"{little['corrected_L_passed'].sum()}/{len(little)}"
    )

    print(
        f"Corrected Little's Law Lq: "
        f"{little['corrected_Lq_passed'].sum()}/{len(little)}"
    )

    print("\nAll upgrade experiment checks passed.")


# ============================================================
# Preliminary comparison
# ============================================================

def print_preliminary_results(network):
    """Print descriptive results without statistical inference."""

    baseline = pd.read_csv(
        "results/tables/baseline_network.csv"
    )

    combined = pd.concat(
        [baseline, network],
        ignore_index=True
    )

    metrics = [
        "throughput_packets_per_second",
        "mean_latency_ms",
        "p99_latency_ms",
        "blocking_probability_node3"
    ]

    summary = (
        combined.groupby("scenario")[metrics]
        .mean()
        .reindex([
            "baseline",
            "upgrade_A",
            "upgrade_B",
            "upgrade_C",
            "upgrade_D"
        ])
    )

    baseline_mean = summary.loc[
        "baseline", "mean_latency_ms"
    ]

    baseline_p99 = summary.loc[
        "baseline", "p99_latency_ms"
    ]

    summary["mean_latency_reduction_pct"] = (
        1 - summary["mean_latency_ms"] / baseline_mean
    ) * 100

    summary["p99_latency_reduction_pct"] = (
        1 - summary["p99_latency_ms"] / baseline_p99
    ) * 100

    print("\nPRELIMINARY NETWORK PERFORMANCE\n")

    print(
        summary.round(4).to_string()
    )

    print("\nPRELIMINARY P99 LATENCY RANKING\n")

    ranking = (
        summary.drop(index="baseline")
        .sort_values("p99_latency_ms")
    )

    print(
        ranking[
            [
                "p99_latency_ms",
                "p99_latency_reduction_pct"
            ]
        ].round(4).to_string()
    )

    print(
        "\nThese rankings are descriptive only."
    )

    print(
        "Statistical comparisons will be performed "
        "in the subsequent analysis."
    )


# ============================================================
# Main execution
# ============================================================

def main():
    """Execute the complete upgrade experiment."""

    start_time = perf_counter()

    verify_configurations()

    results = run_all_upgrades()

    verify_upgrade_results(results)

    save_experiment_results(
        results=results,
        prefix="upgrades"
    )

    print_preliminary_results(
        results["network"]
    )

    elapsed = perf_counter() - start_time

    print(
        f"\nTotal execution time: "
        f"{elapsed:.2f} seconds"
    )

    print(
        "\nAll upgrade experiments completed successfully."
    )


if __name__ == "__main__":
    main()
