"""
Unit tests for finite buffer configuration
and packet acceptance.
"""

from copy import deepcopy

import pytest

from src.config import NODE_CONFIG
from src.entities import Packet

from src.network import (
    NetworkSimulation,
    resolve_queue_capacity
)


# ==================================================
# 1. CAPACITY CONVERSION
# ==================================================

@pytest.mark.parametrize(
    "capacity, servers, mode, expected",
    [
        (15, 4, "total_system", 11),
        (15, 4, "waiting_buffer", 15),
        (15, 6, "total_system", 9),
        (15, 6, "waiting_buffer", 15),
        (4, 4, "total_system", 0),
        (0, 4, "waiting_buffer", 0),
        (None, 4, "total_system", None),
        (None, 4, "waiting_buffer", None)
    ]
)
def test_resolve_queue_capacity(
    capacity,
    servers,
    mode,
    expected
):

    result = resolve_queue_capacity(
        capacity=capacity,
        num_servers=servers,
        capacity_mode=mode
    )

    assert result == expected


# ==================================================
# 2. INPUT VALIDATION
# ==================================================

@pytest.mark.parametrize(
    "capacity, servers, mode",
    [
        (-1, 4, "total_system"),
        (3, 4, "total_system"),
        (15, 0, "total_system"),
        (15, -1, "waiting_buffer"),
        (15, 4, "invalid_mode"),
        (15.5, 4, "total_system")
    ]
)
def test_invalid_capacity_configuration(
    capacity,
    servers,
    mode
):

    with pytest.raises(ValueError):

        resolve_queue_capacity(
            capacity=capacity,
            num_servers=servers,
            capacity_mode=mode
        )


# ==================================================
# 3. NETWORK INITIALIZATION
# ==================================================

def test_finite_buffer_disabled():

    simulation = NetworkSimulation(
        enable_finite_buffer=False
    )

    assert all(
        node.queue_capacity is None
        for node in simulation.nodes.values()
    )


@pytest.mark.parametrize(
    "mode, expected_capacity",
    [
        ("total_system", 11),
        ("waiting_buffer", 15)
    ]
)
def test_node3_capacity_configuration(
    mode,
    expected_capacity
):

    simulation = NetworkSimulation(
        enable_finite_buffer=True,
        buffer_capacity_mode=mode
    )

    assert (
        simulation.nodes[3].queue_capacity
        == expected_capacity
    )

    for node_id, node in simulation.nodes.items():

        if node_id != 3:

            assert node.queue_capacity is None


# ==================================================
# 4. PACKET ACCEPTANCE
# ==================================================

def test_empty_node_accepts_packet():

    simulation = NetworkSimulation(
        enable_finite_buffer=True
    )

    assert simulation.can_accept_packet(3)


def test_sink_always_accepts_packet():

    simulation = NetworkSimulation(
        enable_finite_buffer=True
    )

    assert simulation.can_accept_packet(
        simulation.sink_node
    )


def test_invalid_destination():

    simulation = NetworkSimulation(
        enable_finite_buffer=True
    )

    with pytest.raises(ValueError):

        simulation.can_accept_packet(99)


@pytest.mark.parametrize(
    "mode, expected_total",
    [
        ("total_system", 15),
        ("waiting_buffer", 19)
    ]
)
def test_buffer_saturation(
    mode,
    expected_total
):

    simulation = NetworkSimulation(
        enable_finite_buffer=True,
        buffer_capacity_mode=mode
    )

    node = simulation.nodes[3]

    # Occupy every server.
    for i, server in enumerate(
        node.servers,
        start=1
    ):

        packet = Packet(
            packet_id=i,
            arrival_time=0.0
        )

        server.start_service(packet)

    assert simulation.can_accept_packet(3)

    # Fill every waiting space.
    for i in range(node.queue_capacity):

        packet = Packet(
            packet_id=node.num_servers + i + 1,
            arrival_time=0.0
        )

        node.enqueue(packet)

    assert node.number_in_system == expected_total

    assert not simulation.can_accept_packet(3)

    # Free one waiting space.
    node.dequeue()

    assert (
        node.number_in_system
        == expected_total - 1
    )

    assert simulation.can_accept_packet(3)


# ==================================================
# 5. CAPACITY OPTIMIZATION COMPATIBILITY
# ==================================================

@pytest.mark.parametrize(
    "mode, expected_queue, expected_total",
    [
        ("total_system", 9, 15),
        ("waiting_buffer", 15, 21)
    ]
)
def test_capacity_after_server_upgrade(
    mode,
    expected_queue,
    expected_total
):

    config = deepcopy(NODE_CONFIG)

    config[3]["servers"] = 6

    simulation = NetworkSimulation(
        node_config=config,
        enable_finite_buffer=True,
        buffer_capacity_mode=mode
    )

    node = simulation.nodes[3]

    assert node.num_servers == 6

    assert node.queue_capacity == expected_queue

    assert (
        node.num_servers + node.queue_capacity
        == expected_total
    )

    # Original configuration remains unchanged.
    assert NODE_CONFIG[3]["servers"] == 4
