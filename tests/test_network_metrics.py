from copy import deepcopy

import pytest

from src.config import NODE_CONFIG, ROUTING
from src.network import NetworkSimulation


# ============================================================
# Test network helpers
# ============================================================

def create_blocking_network():
    """Create a deterministic network with manufacturing blocking."""

    config = deepcopy(NODE_CONFIG)
    routing = deepcopy(ROUTING)

    routing[2] = {3: 1.0}
    routing[3] = {4: 1.0}

    config[3]["servers"] = 1
    config[3]["capacity"] = 1

    simulation = NetworkSimulation(
        node_config=config,
        routing=routing,
        seed=42,
        service_time_sampler=lambda node_id: (
            10.0 if node_id == 3 else 1.0
        ),
        enable_finite_buffer=True,
        buffer_capacity_mode="total_system"
    )

    for _ in range(3):
        simulation.schedule_arrival(0.0)

    return simulation


def create_boundary_network():
    """Create a network with observation-boundary events."""

    routing = deepcopy(ROUTING)

    routing[2] = {3: 1.0}
    routing[3] = {4: 1.0}

    simulation = NetworkSimulation(
        routing=routing,
        seed=42,
        service_time_sampler=lambda node_id: 1.0
    )

    for arrival_time in [0.0, 5.0, 10.0, 14.0]:
        simulation.schedule_arrival(arrival_time)

    return simulation


# ============================================================
# Time-weighted statistics
# ============================================================

def test_initial_time_weighted_statistics():

    simulation = NetworkSimulation()

    stats = simulation.get_all_node_time_weighted_statistics()

    assert len(stats) == 7

    for node_stats in stats.values():
        assert node_stats["observation_time"] == 0.0
        assert node_stats["utilization"] is None


@pytest.mark.parametrize(
    "node_id, utilization, blocking, queue, population",
    [
        (1, 0.025, 0.0, 0.0, 0.075),
        (2, 0.0375, 0.3625, 0.025, 0.825),
        (3, 0.75, 0.0, 0.0, 0.75),
        (4, 0.015, 0.0, 0.0, 0.075),
        (5, 0.0, 0.0, 0.0, 0.0),
        (6, 0.0, 0.0, 0.0, 0.0),
        (7, 0.01875, 0.0, 0.0, 0.075)
    ]
)
def test_node_time_weighted_statistics(
    node_id,
    utilization,
    blocking,
    queue,
    population
):

    simulation = create_blocking_network()

    simulation.run(until=40.0)

    stats = simulation.get_node_time_weighted_statistics(
        node_id
    )

    assert stats["observation_time"] == 40.0

    assert stats["utilization"] == pytest.approx(
        utilization
    )

    assert stats["blocking_fraction"] == pytest.approx(
        blocking
    )

    assert stats["average_queue_length"] == pytest.approx(
        queue
    )

    assert stats["average_number_in_system"] == pytest.approx(
        population
    )

    assert stats["server_occupancy"] == pytest.approx(
        utilization + blocking
    )


def test_node2_area_consistency():

    simulation = create_blocking_network()

    simulation.run(until=40.0)

    metrics = simulation.metrics[2]

    assert metrics.queue_area == pytest.approx(1.0)
    assert metrics.system_area == pytest.approx(33.0)
    assert metrics.busy_area == pytest.approx(3.0)
    assert metrics.blocked_area == pytest.approx(29.0)

    assert metrics.system_area == pytest.approx(
        metrics.queue_area
        + metrics.busy_area
        + metrics.blocked_area
    )


# ============================================================
# Observation period and warm-up exclusion
# ============================================================

def test_reset_statistics_preserves_network_state():

    simulation = create_blocking_network()

    simulation.run(until=5.0)

    state_before = simulation.get_network_state()
    fel_size_before = len(simulation.engine.fel)
    blocked_before = list(simulation.blocked_transfers[3])

    simulation.reset_statistics()

    assert simulation.engine.clock == 5.0

    assert simulation.get_network_state() == state_before

    assert len(simulation.engine.fel) == fel_size_before

    assert list(
        simulation.blocked_transfers[3]
    ) == blocked_before

    assert simulation.arrival_count == 3

    for metrics in simulation.metrics.values():

        assert metrics.start_time == 5.0
        assert metrics.queue_area == 0.0
        assert metrics.system_area == 0.0
        assert metrics.busy_area == 0.0
        assert metrics.blocked_area == 0.0

    assert not simulation.transfer_attempts
    assert not simulation.blocked_attempts


def test_observation_window_statistics():

    simulation = create_blocking_network()

    snapshot = simulation.run_observation(
        warmup_time=5.0,
        observation_time=10.0,
        drain=True
    )

    assert snapshot["start_time"] == 5.0
    assert snapshot["end_time"] == 15.0
    assert snapshot["duration"] == 10.0

    assert snapshot["arrivals"] == 0
    assert snapshot["departures"] == 1

    assert snapshot["initial_population"] == 3
    assert snapshot["final_population"] == 2

    node2 = snapshot["node_statistics"][2]
    node3 = snapshot["node_statistics"][3]

    assert node2["blocking_fraction"] == pytest.approx(
        0.85
    )

    assert node2["average_number_in_system"] == pytest.approx(
        1.7
    )

    assert node3["utilization"] == pytest.approx(1.0)


def test_snapshot_unchanged_after_drain():

    simulation = create_boundary_network()

    snapshot = simulation.run_observation(
        warmup_time=5.0,
        observation_time=10.0,
        drain=False
    )

    saved_snapshot = deepcopy(snapshot)

    assert simulation.engine.clock == 15.0
    assert simulation.number_in_system == 2

    simulation.run()

    assert simulation.engine.clock == 19.0
    assert simulation.number_in_system == 0

    assert simulation.observation_snapshot == saved_snapshot


def test_observation_boundary_events():

    simulation = create_boundary_network()

    snapshot = simulation.run_observation(
        warmup_time=5.0,
        observation_time=10.0,
        drain=True
    )

    assert snapshot["arrivals"] == 3
    assert snapshot["departures"] == 2
    assert snapshot["initial_population"] == 1
    assert snapshot["final_population"] == 2


@pytest.mark.parametrize(
    "warmup, observation",
    [
        (-1.0, 10.0),
        (0.0, 0.0),
        (0.0, -1.0),
        (float("inf"), 10.0),
        (0.0, float("nan"))
    ]
)
def test_invalid_observation_parameters(
    warmup,
    observation
):

    simulation = NetworkSimulation()

    with pytest.raises(ValueError):

        simulation.run_observation(
            warmup_time=warmup,
            observation_time=observation
        )


def test_observation_cannot_run_twice():

    simulation = create_boundary_network()

    simulation.run_observation(
        warmup_time=5.0,
        observation_time=10.0
    )

    with pytest.raises(RuntimeError):

        simulation.run_observation(
            warmup_time=5.0,
            observation_time=10.0
        )


# ============================================================
# Network-level performance metrics
# ============================================================

def test_network_metrics_before_observation():

    simulation = NetworkSimulation()

    with pytest.raises(RuntimeError):

        simulation.get_network_performance_metrics()


def test_observation_packet_cohort():

    simulation = create_boundary_network()

    simulation.run_observation(
        warmup_time=5.0,
        observation_time=10.0
    )

    packet_ids = [
        packet.packet_id
        for packet in simulation.get_observation_packets()
    ]

    assert packet_ids == [2, 3, 4]


def test_network_performance_metrics():

    simulation = create_boundary_network()

    simulation.run_observation(
        warmup_time=5.0,
        observation_time=10.0
    )

    stats = simulation.get_network_performance_metrics()

    assert stats["observation_arrivals"] == 3
    assert stats["observation_departures"] == 2

    assert stats[
        "arrival_rate_packets_per_second"
    ] == pytest.approx(300.0)

    assert stats[
        "throughput_packets_per_second"
    ] == pytest.approx(200.0)

    assert stats["mean_latency_ms"] == pytest.approx(5.0)
    assert stats["p99_latency_ms"] == pytest.approx(5.0)

    assert stats["latency_sample_size"] == 3
    assert stats["incomplete_observation_packets"] == 0

    assert stats["blocking_probability_node3"] == 0.0

    assert stats["packet_conservation_passed"]


def test_incomplete_latency_cohort():

    simulation = create_boundary_network()

    simulation.run_observation(
        warmup_time=5.0,
        observation_time=10.0,
        drain=False
    )

    stats = simulation.get_network_performance_metrics()

    assert stats["incomplete_observation_packets"] == 2

    assert stats["mean_latency_ms"] is None
    assert stats["p99_latency_ms"] is None

    simulation.run()

    stats = simulation.get_network_performance_metrics()

    assert stats["incomplete_observation_packets"] == 0

    assert stats["mean_latency_ms"] == pytest.approx(5.0)
    assert stats["p99_latency_ms"] == pytest.approx(5.0)


def test_no_observation_arrivals():

    simulation = create_blocking_network()

    simulation.run_observation(
        warmup_time=5.0,
        observation_time=10.0
    )

    stats = simulation.get_network_performance_metrics()

    assert stats["observation_arrivals"] == 0
    assert stats["latency_sample_size"] == 0

    assert stats["mean_latency_ms"] is None
    assert stats["p99_latency_ms"] is None


def test_observation_blocking_probability():

    simulation = create_blocking_network()

    simulation.run_observation(
        warmup_time=0.0,
        observation_time=40.0
    )

    assert simulation.get_observation_blocking_probability(
        3
    ) == pytest.approx(2 / 3)


def test_blocking_probability_without_attempts():

    simulation = create_blocking_network()

    simulation.run_observation(
        warmup_time=5.0,
        observation_time=10.0
    )

    assert simulation.get_observation_blocking_probability(
        3
    ) is None


# ============================================================
# Node-level performance metrics
# ============================================================

@pytest.mark.parametrize(
    "node_id, waiting, service, blocking, residence",
    [
        (1, 0.0, 1.0, 0.0, 1.0),
        (2, 1 / 3, 1.0, 29 / 3, 11.0),
        (3, 0.0, 10.0, 0.0, 10.0),
        (4, 0.0, 1.0, 0.0, 1.0),
        (7, 0.0, 1.0, 0.0, 1.0)
    ]
)
def test_node_duration_metrics(
    node_id,
    waiting,
    service,
    blocking,
    residence
):

    simulation = create_blocking_network()

    simulation.run_observation(
        warmup_time=0.0,
        observation_time=40.0
    )

    stats = simulation.get_node_performance_metrics(
        node_id
    )

    assert stats["arrivals"] == 3
    assert stats["departures"] == 3

    assert stats["mean_waiting_time_ms"] == pytest.approx(
        waiting
    )

    assert stats["mean_service_time_ms"] == pytest.approx(
        service
    )

    assert stats["mean_blocking_time_ms"] == pytest.approx(
        blocking
    )

    assert stats["mean_residence_time_ms"] == pytest.approx(
        residence
    )

    assert stats["mean_residence_time_ms"] == pytest.approx(
        stats["mean_waiting_time_ms"]
        + stats["mean_service_time_ms"]
        + stats["mean_blocking_time_ms"]
    )


@pytest.mark.parametrize("node_id", [5, 6])
def test_unvisited_node_metrics(node_id):

    simulation = create_blocking_network()

    simulation.run_observation(
        warmup_time=0.0,
        observation_time=40.0
    )

    stats = simulation.get_node_performance_metrics(
        node_id
    )

    assert stats["arrivals"] == 0
    assert stats["departures"] == 0

    assert stats["mean_waiting_time_ms"] is None
    assert stats["mean_service_time_ms"] is None
    assert stats["mean_blocking_time_ms"] is None
    assert stats["mean_residence_time_ms"] is None

    assert stats["utilization"] == 0.0


def test_node_residence_time_matches_network_latency():

    simulation = create_blocking_network()

    simulation.run_observation(
        warmup_time=0.0,
        observation_time=40.0
    )

    node_stats = simulation.get_all_node_performance_metrics()

    network_stats = simulation.get_network_performance_metrics()

    total_residence = sum(
        stats["mean_residence_time_ms"]
        for stats in node_stats.values()
        if stats["mean_residence_time_ms"] is not None
    )

    assert total_residence == pytest.approx(24.0)

    assert total_residence == pytest.approx(
        network_stats["mean_latency_ms"]
    )


def test_node_arrival_cohort_differs_from_network_cohort():

    simulation = create_boundary_network()

    simulation.run_observation(
        warmup_time=5.0,
        observation_time=10.0
    )

    node7 = simulation.get_node_performance_metrics(7)

    # Packet 1 arrives at Node 7 before observation.
    # Packets 2 and 3 arrive during observation.
    # Packet 4 arrives at Node 7 during drain.

    assert node7["arrivals"] == 2
    assert node7["departures"] == 2
    assert node7["visit_sample_size"] == 2


# ============================================================
# Little's Law verification
# ============================================================

@pytest.mark.parametrize(
    "start, end, expected",
    [
        (1.0, 3.0, 0.0),
        (2.0, 8.0, 3.0),
        (6.0, 10.0, 4.0),
        (12.0, 20.0, 3.0),
        (2.0, 20.0, 10.0),
        (16.0, 20.0, 0.0),
        (8.0, None, 7.0),
        (None, None, 0.0)
    ]
)
def test_observed_duration(start, end, expected):

    simulation = create_blocking_network()

    simulation.run_observation(
        warmup_time=5.0,
        observation_time=10.0
    )

    assert simulation.calculate_observed_duration(
        start,
        end
    ) == pytest.approx(expected)


@pytest.mark.parametrize(
    "warmup, observation",
    [
        (0.0, 40.0),
        (5.0, 10.0)
    ]
)
def test_all_nodes_corrected_littles_law(
    warmup,
    observation
):

    simulation = create_blocking_network()

    simulation.run_observation(
        warmup_time=warmup,
        observation_time=observation
    )

    results = simulation.verify_all_littles_law()

    assert len(results) == 7

    for result in results.values():

        assert result["corrected_L_passed"]
        assert result["corrected_Lq_passed"]


def test_node2_conventional_littles_law():

    simulation = create_blocking_network()

    simulation.run_observation(
        warmup_time=0.0,
        observation_time=40.0
    )

    result = simulation.verify_littles_law(2)

    assert result["observed_L"] == pytest.approx(0.825)

    assert result["conventional_L"] == pytest.approx(0.825)

    assert result["conventional_Lq"] == pytest.approx(0.025)


def test_node2_boundary_corrected_littles_law():

    simulation = create_blocking_network()

    simulation.run_observation(
        warmup_time=5.0,
        observation_time=10.0
    )

    result = simulation.verify_littles_law(2)

    assert result["conventional_L"] is None

    assert result["observed_L"] == pytest.approx(1.7)
    assert result["corrected_L"] == pytest.approx(1.7)

    assert result["corrected_L_passed"]
    assert result["corrected_Lq_passed"]


def test_corrected_littles_law_without_drain():

    simulation = create_boundary_network()

    simulation.run_observation(
        warmup_time=5.0,
        observation_time=10.0,
        drain=False
    )

    results = simulation.verify_all_littles_law()

    for result in results.values():

        assert result["corrected_L_passed"]
        assert result["corrected_Lq_passed"]
