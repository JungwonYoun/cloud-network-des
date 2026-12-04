"""Final integration verification of the network simulation."""

import math

import numpy as np
import pandas as pd

from src.network import NetworkSimulation
from src.resources import create_resource_configuration


SEED = 42
WARMUP_TIME = 5000.0
OBSERVATION_TIME = 48000.0


def run_scenario(name, allocation):

    config = create_resource_configuration(allocation)

    simulation = NetworkSimulation(
        node_config=config,
        seed=SEED,
        use_crn=True,
        enable_finite_buffer=True
    )

    arrivals = simulation.schedule_nhpp_arrivals(
        warmup_time=WARMUP_TIME,
        observation_time=OBSERVATION_TIME
    )

    snapshot = simulation.run_observation(
        warmup_time=WARMUP_TIME,
        observation_time=OBSERVATION_TIME,
        drain=True
    )

    metrics = simulation.get_network_performance_metrics()

    # Verify observation boundaries
    assert snapshot["start_time"] == WARMUP_TIME

    assert snapshot["end_time"] == (
        WARMUP_TIME + OBSERVATION_TIME
    )

    assert snapshot["duration"] == OBSERVATION_TIME

    # Verify packet conservation
    assert metrics["packet_conservation_passed"]

    assert simulation.number_in_system == 0

    assert len(simulation.completed_packets) == len(arrivals)

    assert metrics["incomplete_observation_packets"] == 0

    assert metrics["latency_sample_size"] == (
        metrics["observation_arrivals"]
    )

    # Verify node statistics
    for node_id, stats in snapshot["node_statistics"].items():

        utilization = stats["utilization"]
        blocking = stats["blocking_fraction"]
        occupancy = stats["server_occupancy"]

        assert 0 <= utilization <= 1 + 1e-9
        assert 0 <= blocking <= 1 + 1e-9
        assert 0 <= occupancy <= 1 + 1e-9

        assert math.isclose(
            occupancy,
            utilization + blocking,
            abs_tol=1e-9
        )

        expected_population = (
            stats["average_queue_length"]
            + simulation.nodes[node_id].num_servers
            * occupancy
        )

        assert math.isclose(
            stats["average_number_in_system"],
            expected_population,
            rel_tol=1e-9,
            abs_tol=1e-9
        )

    # Verify Little's Law
    little_results = simulation.verify_all_littles_law()

    for node_id, result in little_results.items():

        assert result["corrected_L_passed"]
        assert result["corrected_Lq_passed"]

    print(f"\n{name}: ALL CHECKS PASSED")

    print("Total servers:", simulation.total_servers)
    print("Scheduled arrivals:", len(arrivals))
    print("Final clock:", simulation.engine.clock)
    print("Remaining packets:", simulation.number_in_system)
    print("Little's Law: PASS (7/7 nodes)")

    return simulation, arrivals, metrics


def verify_crn(baseline, upgrade):

    assert baseline.packets.keys() == upgrade.packets.keys()

    service_checks = 0

    for packet_id in baseline.packets:

        packet_a = baseline.packets[packet_id]
        packet_b = upgrade.packets[packet_id]

        assert packet_a.arrival_time == packet_b.arrival_time

        path_a = [v.node_id for v in packet_a.visits]
        path_b = [v.node_id for v in packet_b.visits]

        assert path_a == path_b

        for visit_a, visit_b in zip(
            packet_a.visits,
            packet_b.visits
        ):

            assert math.isclose(
                visit_a.service_time,
                visit_b.service_time,
                rel_tol=1e-9,
                abs_tol=1e-9
            )

            service_checks += 1

    print("\nCRN SYNCHRONIZATION")

    print("Matched packets:", len(baseline.packets))
    print("Matched service times:", service_checks)
    print("CRN synchronization: PASS")


def main():

    baseline, arrivals_a, metrics_a = run_scenario(
        "Baseline",
        {}
    )

    upgrade, arrivals_b, metrics_b = run_scenario(
        "Upgrade",
        {1: 2}
    )

    assert baseline.total_servers == 22
    assert upgrade.total_servers == 24

    assert np.array_equal(arrivals_a, arrivals_b)

    verify_crn(baseline, upgrade)

    comparison = pd.DataFrame(
        {
            "Baseline": metrics_a,
            "Upgrade": metrics_b
        }
    )

    print("\nPRELIMINARY PERFORMANCE COMPARISON\n")

    print(comparison.to_string())

    print("\nAll final integration checks passed.")


if __name__ == "__main__":
    main()
