from pathlib import Path
import math

import pandas as pd

from src.network import NetworkSimulation


SEED = 42
WARMUP_TIME = 0.0
OBSERVATION_TIME = 48000.0

OUTPUT_DIR = (
    Path(__file__).resolve().parents[1]
    / "results"
    / "tables"
)


def main():
    """Verify performance metrics using the full NHPP network."""

    simulation = NetworkSimulation(seed=SEED)

    arrival_times = simulation.schedule_nhpp_arrivals(
        warmup_time=WARMUP_TIME,
        observation_time=OBSERVATION_TIME
    )

    snapshot = simulation.run_observation(
        warmup_time=WARMUP_TIME,
        observation_time=OBSERVATION_TIME,
        drain=True
    )

    # ========================================================
    # Network-level performance metrics
    # ========================================================

    network_stats = (
        simulation.get_network_performance_metrics()
    )

    print("\nNETWORK PERFORMANCE METRICS\n")

    for key, value in network_stats.items():
        print(f"{key}: {value}")

    network_df = pd.DataFrame([network_stats])

    # ========================================================
    # Node-level performance metrics
    # ========================================================

    node_stats = (
        simulation.get_all_node_performance_metrics()
    )

    node_df = pd.DataFrame.from_dict(
        node_stats,
        orient="index"
    )

    print("\nNODE POPULATION AND UTILIZATION\n")

    columns = [
        "arrivals",
        "departures",
        "average_queue_length",
        "average_number_in_system",
        "utilization",
        "blocking_fraction",
        "server_occupancy"
    ]

    print(
        node_df[columns].to_string(
            float_format=lambda x: f"{x:.6f}"
        )
    )

    print("\nNODE LATENCY BREAKDOWN (ms)\n")

    columns = [
        "mean_waiting_time_ms",
        "mean_service_time_ms",
        "mean_blocking_time_ms",
        "mean_residence_time_ms"
    ]

    print(
        node_df[columns].to_string(
            float_format=lambda x: f"{x:.6f}"
        )
    )

    # ========================================================
    # Little's Law verification
    # ========================================================

    little_stats = simulation.verify_all_littles_law()

    little_df = pd.DataFrame.from_dict(
        little_stats,
        orient="index"
    )

    print("\nSYSTEM LITTLE'S LAW\n")

    columns = [
        "observed_L",
        "conventional_L",
        "conventional_L_error_pct",
        "corrected_L",
        "corrected_L_error_pct",
        "corrected_L_passed"
    ]

    print(
        little_df[columns].to_string(
            float_format=lambda x: f"{x:.8f}"
        )
    )

    print("\nQUEUE LITTLE'S LAW\n")

    columns = [
        "observed_Lq",
        "conventional_Lq",
        "conventional_Lq_error_pct",
        "corrected_Lq",
        "corrected_Lq_error_pct",
        "corrected_Lq_passed"
    ]

    print(
        little_df[columns].to_string(
            float_format=lambda x: f"{x:.8f}"
        )
    )

    # ========================================================
    # Preliminary bottleneck indicators
    # ========================================================

    print("\nUTILIZATION RANKING\n")

    print(
        node_df[
            ["node_name", "utilization"]
        ].sort_values(
            "utilization",
            ascending=False
        ).to_string()
    )

    print("\nQUEUE LENGTH RANKING\n")

    print(
        node_df[
            ["node_name", "average_queue_length"]
        ].sort_values(
            "average_queue_length",
            ascending=False
        ).to_string()
    )

    print("\nWAITING TIME RANKING\n")

    print(
        node_df[
            ["node_name", "mean_waiting_time_ms"]
        ].sort_values(
            "mean_waiting_time_ms",
            ascending=False
        ).to_string()
    )

    # ========================================================
    # Verification checks
    # ========================================================

    assert len(node_stats) == 7
    assert len(little_stats) == 7

    assert network_stats["packet_conservation_passed"]

    assert network_stats[
        "incomplete_observation_packets"
    ] == 0

    for node_id, stats in node_stats.items():

        assert stats["incomplete_visits"] == 0

        assert 0 <= stats["utilization"] <= 1 + 1e-9
        assert 0 <= stats["blocking_fraction"] <= 1 + 1e-9
        assert 0 <= stats["server_occupancy"] <= 1 + 1e-9

        assert stats["average_queue_length"] >= 0

        assert math.isclose(
            stats["server_occupancy"],
            stats["utilization"]
            + stats["blocking_fraction"],
            abs_tol=1e-9
        )

        expected_population = (
            stats["average_queue_length"]
            + stats["num_servers"]
            * stats["server_occupancy"]
        )

        assert math.isclose(
            stats["average_number_in_system"],
            expected_population,
            rel_tol=1e-9,
            abs_tol=1e-9
        )

        if stats["visit_sample_size"] > 0:

            assert math.isclose(
                stats["mean_residence_time_ms"],
                stats["mean_waiting_time_ms"]
                + stats["mean_service_time_ms"]
                + stats["mean_blocking_time_ms"],
                rel_tol=1e-9,
                abs_tol=1e-9
            )

        assert little_stats[node_id]["corrected_L_passed"]
        assert little_stats[node_id]["corrected_Lq_passed"]

    assert simulation.arrival_count == len(arrival_times)

    assert len(simulation.completed_packets) == len(
        arrival_times
    )

    assert simulation.number_in_system == 0
    assert simulation.engine.fel.is_empty()

    assert all(
        not queue
        for queue in simulation.blocked_transfers.values()
    )

    # ========================================================
    # Save verification results
    # ========================================================

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    for df in [network_df, node_df, little_df]:

        df.insert(0, "seed", SEED)
        df.insert(1, "warmup_time_ms", WARMUP_TIME)

    network_df.to_csv(
        OUTPUT_DIR / "network_metrics_verification.csv",
        index=False
    )

    node_df.to_csv(
        OUTPUT_DIR / "node_metrics_verification.csv",
        index=False
    )

    little_df.to_csv(
        OUTPUT_DIR / "littles_law_verification.csv",
        index=False
    )

    print("\nFINAL VERIFICATION\n")

    print("Total arrivals:", simulation.arrival_count)

    print(
        "Total departures:",
        len(simulation.completed_packets)
    )

    print("Remaining packets:", simulation.number_in_system)

    print("Final clock:", simulation.engine.clock)

    print("Processed events:", simulation.engine.processed_events)

    print("\nResults saved to:", OUTPUT_DIR)

    print("\nAll full-network metrics checks passed.")


if __name__ == "__main__":
    main()
