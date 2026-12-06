"""Run traffic sensitivity experiments across resource configurations."""

from pathlib import Path
from time import perf_counter

import numpy as np
import pandas as pd

from src.config import NUM_REPLICATIONS, OBSERVATION_TIME

from experiments.replication_runner import (
    EXPERIMENT_BASE_SEED,
    run_experiment,
    save_experiment_results
)


# ============================================================
# Experimental settings
# ============================================================

TABLE_DIR = Path("results/tables")

CONFIGURATIONS = {
    "baseline": {},
    "upgrade_A": {1: 2},
    "upgrade_B": {1: 1, 6: 1},
    "upgrade_C": {1: 1, 5: 1},
    "upgrade_D": {1: 1, 2: 1}
}

TRAFFIC_SCENARIOS = {
    "low": {
        "min_rate": 0.3,
        "peak_rate": 0.6,
        "warmup_time": 3000.0
    },
    "normal": {
        "min_rate": 0.3,
        "peak_rate": 0.9,
        "warmup_time": 3000.0
    },
    "moderate_high": {
        "min_rate": 0.3,
        "peak_rate": 1.05,
        "warmup_time": 3000.0
    },
    "high": {
        "min_rate": 0.3,
        "peak_rate": 1.2,
        "warmup_time": 3000.0
    },
    "elevated_background": {
        "min_rate": 0.45,
        "peak_rate": 0.9,
        "warmup_time": 5000.0
    }
}

RESULT_CATEGORIES = [
    "network",
    "nodes",
    "littles_law",
    "verification"
]

NETWORK_METRICS = [
    "throughput_packets_per_second",
    "mean_latency_ms",
    "p99_latency_ms",
    "blocking_probability_node3"
]


# ============================================================
# Traffic metadata
# ============================================================

def add_traffic_metadata(results, traffic_name, settings):

    output = {}

    for category, table in results.items():

        table = table.copy()

        table.insert(
            0,
            "traffic_scenario",
            traffic_name
        )

        table["theoretical_mean_arrival_rate"] = (
            settings["min_rate"]
            + settings["peak_rate"]
        ) / 2

        output[category] = table

    return output


# ============================================================
# Reuse existing normal-traffic results
# ============================================================

def load_normal_traffic():

    results = {}

    for category in RESULT_CATEGORIES:

        baseline = pd.read_csv(
            TABLE_DIR / f"baseline_{category}.csv"
        )

        upgrades = pd.read_csv(
            TABLE_DIR / f"upgrades_{category}.csv"
        )

        results[category] = pd.concat(
            [baseline, upgrades],
            ignore_index=True
        )

    results = add_traffic_metadata(
        results,
        "normal",
        TRAFFIC_SCENARIOS["normal"]
    )

    print("\nNORMAL TRAFFIC RESULTS LOADED")

    for category, table in results.items():

        print(f"{category}: {len(table)} records")

    return results


# ============================================================
# Run a new traffic scenario
# ============================================================

def run_traffic_scenario(traffic_name, settings):

    start = perf_counter()

    print("\n" + "=" * 65)
    print(f"TRAFFIC SCENARIO: {traffic_name}")
    print(
        f"Minimum rate: "
        f"{settings['min_rate'] * 1000:.0f} packets/s"
    )
    print(
        f"Peak rate: "
        f"{settings['peak_rate'] * 1000:.0f} packets/s"
    )
    print(
        f"Warm-up: {settings['warmup_time']:.0f} ms"
    )
    print("=" * 65)

    collected = {
        category: []
        for category in RESULT_CATEGORIES
    }

    for scenario, allocation in CONFIGURATIONS.items():

        results = run_experiment(
            scenario_name=scenario,
            allocation=allocation,
            num_replications=NUM_REPLICATIONS,
            base_seed=EXPERIMENT_BASE_SEED,
            min_rate=settings["min_rate"],
            peak_rate=settings["peak_rate"],
            warmup_time=settings["warmup_time"],
            observation_time=OBSERVATION_TIME
        )

        for category in RESULT_CATEGORIES:

            collected[category].append(
                results[category]
            )

    combined = {
        category: pd.concat(
            tables,
            ignore_index=True
        )
        for category, tables in collected.items()
    }

    combined = add_traffic_metadata(
        combined,
        traffic_name,
        settings
    )

    print(
        f"\n{traffic_name} completed in "
        f"{perf_counter() - start:.2f} seconds."
    )

    return combined


# ============================================================
# Verification
# ============================================================

def verify_results(results, traffic_names):

    network = results["network"]
    nodes = results["nodes"]
    little = results["littles_law"]
    verification = results["verification"]

    expected_runs = (
        len(traffic_names)
        * len(CONFIGURATIONS)
        * NUM_REPLICATIONS
    )

    assert len(network) == expected_runs
    assert len(nodes) == expected_runs * 7
    assert len(little) == expected_runs * 7
    assert len(verification) == expected_runs

    expected_seeds = set(
        range(
            EXPERIMENT_BASE_SEED,
            EXPERIMENT_BASE_SEED + NUM_REPLICATIONS
        )
    )

    expected_replications = set(
        range(1, NUM_REPLICATIONS + 1)
    )

    for category, table in results.items():

        keys = [
            "traffic_scenario",
            "scenario",
            "replication"
        ]

        if category in ["nodes", "littles_law"]:
            keys.append("node_id")

        assert not table.duplicated(keys).any()

        assert set(
            table["traffic_scenario"]
        ) == set(traffic_names)

        assert set(
            table["scenario"]
        ) == set(CONFIGURATIONS)

        assert table["crn_enabled"].all()

        assert (
            table["observation_time_ms"]
            == OBSERVATION_TIME
        ).all()

        assert (
            table["seed"]
            == EXPERIMENT_BASE_SEED
            + table["replication"] - 1
        ).all()

        for traffic_name in traffic_names:

            settings = TRAFFIC_SCENARIOS[traffic_name]

            traffic = table.loc[
                table["traffic_scenario"] == traffic_name
            ]

            assert np.allclose(
                traffic["min_rate"],
                settings["min_rate"]
            )

            assert np.allclose(
                traffic["peak_rate"],
                settings["peak_rate"]
            )

            assert np.allclose(
                traffic["warmup_time_ms"],
                settings["warmup_time"]
            )

            for scenario in CONFIGURATIONS:

                group = traffic.loc[
                    traffic["scenario"] == scenario
                ]

                assert set(group["seed"]) == expected_seeds

                assert set(
                    group["replication"]
                ) == expected_replications

                expected_servers = (
                    22 if scenario == "baseline" else 24
                )

                assert (
                    group["total_servers"]
                    == expected_servers
                ).all()

                if category in ["nodes", "littles_law"]:

                    for _, replication in group.groupby(
                        "replication"
                    ):

                        assert set(
                            replication["node_id"]
                        ) == set(range(1, 8))

    # Same external arrivals within each traffic condition.

    arrival_counts = network.pivot(
        index=["traffic_scenario", "seed"],
        columns="scenario",
        values="observation_arrivals"
    )

    assert not arrival_counts.isna().any().any()

    assert (
        arrival_counts.nunique(axis=1) == 1
    ).all()

    # Packet conservation and complete latency samples.

    assert verification["all_checks_passed"].all()

    assert network["packet_conservation_passed"].all()

    assert (
        network["incomplete_observation_packets"] == 0
    ).all()

    assert (
        network["latency_sample_size"]
        == network["observation_arrivals"]
    ).all()

    assert (
        nodes["incomplete_visits"] == 0
    ).all()

    assert np.isfinite(
        network[NETWORK_METRICS].to_numpy(dtype=float)
    ).all()

    # Node resource allocation.

    from src.resources import create_resource_configuration

    for scenario, allocation in CONFIGURATIONS.items():

        config = create_resource_configuration(allocation)

        selected = nodes.loc[
            nodes["scenario"] == scenario
        ]

        for node_id in range(1, 8):

            node_rows = selected.loc[
                selected["node_id"] == node_id
            ]

            assert (
                node_rows["num_servers"]
                == config[node_id]["servers"]
            ).all()

    # Time-weighted metric consistency.

    assert np.allclose(
        nodes["server_occupancy"],
        nodes["utilization"] + nodes["blocking_fraction"]
    )

    assert np.allclose(
        nodes["average_number_in_system"],
        nodes["average_queue_length"]
        + nodes["num_servers"] * nodes["server_occupancy"]
    )

    # Boundary-corrected Little's Law.

    assert little["corrected_L_passed"].all()
    assert little["corrected_Lq_passed"].all()

    print("\nSENSITIVITY EXPERIMENT VERIFICATION\n")

    print(f"Simulation runs: {len(network)}")
    print(f"Network records: {len(network)}")
    print(f"Node records: {len(nodes)}")
    print(f"Little's Law records: {len(little)}")
    print(f"Verification records: {len(verification)}")

    print("Replication completeness: PASS")
    print("Traffic parameter consistency: PASS")
    print("Warm-up consistency: PASS")
    print("Resource allocation: PASS")
    print("Seed pairing: PASS")
    print("Observation arrival counts: PASS")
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

    print("\nAll sensitivity experiment checks passed.")


# ============================================================
# Preliminary performance summary
# ============================================================

def create_summary(network):

    summary = (
        network.groupby(
            ["traffic_scenario", "scenario"],
            as_index=False
        )[NETWORK_METRICS]
        .mean()
    )

    baseline = summary.loc[
        summary["scenario"] == "baseline",
        [
            "traffic_scenario",
            "mean_latency_ms",
            "p99_latency_ms"
        ]
    ].rename(
        columns={
            "mean_latency_ms": "baseline_mean_latency_ms",
            "p99_latency_ms": "baseline_p99_latency_ms"
        }
    )

    summary = summary.merge(
        baseline,
        on="traffic_scenario",
        validate="many_to_one"
    )

    summary["mean_latency_reduction_pct"] = (
        1
        - summary["mean_latency_ms"]
        / summary["baseline_mean_latency_ms"]
    ) * 100

    summary["p99_latency_reduction_pct"] = (
        1
        - summary["p99_latency_ms"]
        / summary["baseline_p99_latency_ms"]
    ) * 100

    summary["traffic_scenario"] = pd.Categorical(
        summary["traffic_scenario"],
        categories=list(TRAFFIC_SCENARIOS),
        ordered=True
    )

    summary = summary.sort_values(
        ["traffic_scenario", "scenario"]
    ).reset_index(drop=True)

    return summary


def print_summary(summary):

    print("\nPRELIMINARY SENSITIVITY RESULTS\n")

    for traffic_name in TRAFFIC_SCENARIOS:

        selected = summary.loc[
            summary["traffic_scenario"] == traffic_name
        ]

        print(f"\nTRAFFIC: {traffic_name}\n")

        print(
            selected[
                [
                    "scenario",
                    "throughput_packets_per_second",
                    "mean_latency_ms",
                    "p99_latency_ms",
                    "blocking_probability_node3",
                    "p99_latency_reduction_pct"
                ]
            ].round(4).to_string(index=False)
        )

    upgrades = summary.loc[
        summary["scenario"] != "baseline"
    ]

    ranking = upgrades.pivot(
        index="traffic_scenario",
        columns="scenario",
        values="p99_latency_ms"
    ).reindex(list(TRAFFIC_SCENARIOS))

    print("\nP99 LATENCY COMPARISON (ms)\n")
    print(ranking.round(4).to_string())

    print("\nBEST OBSERVED UPGRADE BY TRAFFIC\n")

    for traffic_name in TRAFFIC_SCENARIOS:

        selected = upgrades.loc[
            upgrades["traffic_scenario"] == traffic_name
        ]

        best = selected.loc[
            selected["p99_latency_ms"].idxmin()
        ]

        print(
            f"{traffic_name}: "
            f"{best['scenario']} | "
            f"P99 = {best['p99_latency_ms']:.4f} ms"
        )

    print(
        "\nRankings are descriptive only. "
        "Statistical comparisons will follow."
    )


# ============================================================
# Main execution
# ============================================================

def main():

    start = perf_counter()

    TABLE_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    collected = {
        category: []
        for category in RESULT_CATEGORIES
    }

    for traffic_name, settings in TRAFFIC_SCENARIOS.items():

        if traffic_name == "normal":

            results = load_normal_traffic()

        else:

            results = run_traffic_scenario(
                traffic_name,
                settings
            )

        # Verify and save each traffic scenario separately.

        verify_results(
            results,
            [traffic_name]
        )

        save_experiment_results(
            results=results,
            prefix=f"sensitivity_{traffic_name}"
        )

        for category in RESULT_CATEGORIES:

            collected[category].append(
                results[category]
            )

    combined = {
        category: pd.concat(
            tables,
            ignore_index=True
        )
        for category, tables in collected.items()
    }

    verify_results(
        combined,
        list(TRAFFIC_SCENARIOS)
    )

    save_experiment_results(
        results=combined,
        prefix="sensitivity"
    )

    summary = create_summary(
        combined["network"]
    )

    assert len(summary) == 25

    output = (
        TABLE_DIR
        / "sensitivity_performance_summary.csv"
    )

    summary.to_csv(
        output,
        index=False
    )

    print(f"Saved: {output}")

    print_summary(summary)

    print(
        f"\nTotal execution time: "
        f"{perf_counter() - start:.2f} seconds"
    )

    print(
        "\nAll sensitivity experiments "
        "completed successfully."
    )


if __name__ == "__main__":
    main()
