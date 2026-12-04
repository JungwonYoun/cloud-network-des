"""
Unit tests for the multi-node simulation architecture.
"""

import pytest

from src.config import NODE_CONFIG
from src.network import NetworkSimulation


def test_initial_engine_state():

    simulation = NetworkSimulation()

    assert simulation.engine.clock == 0.0
    assert simulation.engine.fel.is_empty()
    assert simulation.engine.processed_events == 0


def test_processing_node_initialization():

    simulation = NetworkSimulation()

    assert len(simulation.nodes) == 7

    assert set(simulation.nodes) == set(
        range(1, 8)
    )


def test_sink_excluded():

    simulation = NetworkSimulation()

    assert simulation.sink_node == 8
    assert 8 not in simulation.nodes
    assert 8 not in simulation.metrics


def test_server_configuration():

    simulation = NetworkSimulation()

    expected_servers = {
        1: 3,
        2: 2,
        3: 4,
        4: 5,
        5: 3,
        6: 1,
        7: 4
    }

    for node_id, expected in expected_servers.items():

        node = simulation.nodes[node_id]

        assert node.num_servers == expected
        assert node.idle_servers == expected
        assert node.busy_servers == 0
        assert node.blocked_servers == 0
        assert node.queue_length == 0

    assert simulation.total_servers == 22


def test_metrics_initialization():

    simulation = NetworkSimulation()

    assert len(simulation.metrics) == 7

    assert set(simulation.metrics) == set(
        simulation.nodes
    )

    for metrics in simulation.metrics.values():

        assert metrics.start_time == 0.0
        assert metrics.last_time == 0.0
        assert metrics.queue_area == 0.0
        assert metrics.system_area == 0.0
        assert metrics.busy_area == 0.0
        assert metrics.blocked_area == 0.0

    assert len({
        id(metrics)
        for metrics in simulation.metrics.values()
    }) == 7


def test_initial_packet_state():

    simulation = NetworkSimulation()

    assert simulation.packets == {}
    assert simulation.completed_packets == []
    assert simulation.arrival_count == 0
    assert simulation.next_packet_id == 1
    assert simulation.number_in_system == 0


def test_configuration_isolation():

    baseline = NetworkSimulation()
    alternative = NetworkSimulation()

    alternative.node_config[1]["servers"] = 5
    alternative.node_config[1]["parameters"]["mean"] = 6

    assert baseline.node_config[1]["servers"] == 3
    assert baseline.node_config[1]["parameters"]["mean"] == 4

    assert NODE_CONFIG[1]["servers"] == 3
    assert NODE_CONFIG[1]["parameters"]["mean"] == 4


def test_custom_server_configuration():

    from copy import deepcopy

    custom_config = deepcopy(NODE_CONFIG)

    custom_config[1]["servers"] = 5

    simulation = NetworkSimulation(
        node_config=custom_config
    )

    assert simulation.nodes[1].num_servers == 5
    assert simulation.total_servers == 24


def test_service_time_generation():

    simulation = NetworkSimulation(seed=42)

    for node_id in range(1, 8):

        service_time = simulation.generate_service_time(
            node_id
        )

        assert service_time > 0

    with pytest.raises(ValueError):

        simulation.generate_service_time(8)


def test_deterministic_service_time():

    simulation = NetworkSimulation(
        service_time_sampler=lambda node_id: float(node_id)
    )

    for node_id in range(1, 8):

        assert simulation.generate_service_time(
            node_id
        ) == float(node_id)
