"""
Unit tests for manufacturing blocking
and event-driven unblocking.
"""

from copy import deepcopy

import pytest

from src.config import NODE_CONFIG, ROUTING
from src.entities import ServerState
from src.network import NetworkSimulation


# ==================================================
# TEST NETWORK
# ==================================================

def create_blocking_network(
    capacity=1,
    num_packets=3,
    enable_finite_buffer=True
):

    config = deepcopy(NODE_CONFIG)
    routing = deepcopy(ROUTING)

    routing[2] = {3: 1.0}
    routing[3] = {4: 1.0}

    config[3]["servers"] = 1
    config[3]["capacity"] = capacity

    simulation = NetworkSimulation(
        node_config=config,
        routing=routing,
        seed=42,
        service_time_sampler=lambda node_id: (
            10.0 if node_id == 3 else 1.0
        ),
        enable_finite_buffer=enable_finite_buffer,
        buffer_capacity_mode="total_system"
    )

    for _ in range(num_packets):

        simulation.schedule_arrival(0.0)

    return simulation


def get_visit(packet, node_id):

    return next(
        visit
        for visit in packet.visits
        if visit.node_id == node_id
    )


# ==================================================
# 1. INITIAL STATE
# ==================================================

def test_initial_blocking_state():

    simulation = create_blocking_network()

    assert not simulation.blocked_transfers[3]

    assert simulation.transfer_attempts[3] == 0

    assert simulation.blocked_attempts[3] == 0

    assert simulation.get_blocking_probability(3) is None


# ==================================================
# 2. BLOCKING MECHANISM
# ==================================================

def test_server_becomes_blocked():

    simulation = create_blocking_network()

    simulation.run(until=2.0)

    node2 = simulation.nodes[2]

    assert node2.blocked_servers == 1
    assert node2.busy_servers == 1

    server = node2.servers[1]

    assert server.state == ServerState.BLOCKED

    assert server.packet.packet_id == 2

    assert server.blocked_destination == 3


def test_blocked_packet_remains_upstream():

    simulation = create_blocking_network()

    simulation.run(until=3.0)

    packet = simulation.packets[2]

    visit = get_visit(packet, 2)

    assert visit.service_completion_time == 2.0

    assert visit.departure_time is None

    assert packet.current_visit.node_id == 2

    assert simulation.nodes[2].blocked_servers == 2


def test_blocked_server_cannot_start_new_service():

    simulation = create_blocking_network(
        num_packets=4
    )

    simulation.run(until=3.0)

    node2 = simulation.nodes[2]

    assert node2.blocked_servers == 2

    assert node2.idle_servers == 0

    assert node2.queue_length == 1

    assert node2.queue[0].packet_id == 4


# ==================================================
# 3. FIFO UNBLOCKING
# ==================================================

def test_blocked_transfer_queue_order():

    simulation = create_blocking_network()

    simulation.run(until=3.0)

    assert list(
        simulation.blocked_transfers[3]
    ) == [
        (2, 1),
        (2, 0)
    ]


def test_fifo_unblocking():

    simulation = create_blocking_network()

    simulation.run(until=12.0)

    assert simulation.nodes[2].blocked_servers == 1

    assert list(
        simulation.blocked_transfers[3]
    ) == [(2, 0)]

    packet2 = simulation.packets[2]

    packet3 = simulation.packets[3]

    assert get_visit(
        packet2, 2
    ).departure_time == 12.0

    assert get_visit(
        packet3, 2
    ).departure_time is None

    assert packet2.current_visit.node_id == 3


def test_all_blocked_servers_released():

    simulation = create_blocking_network()

    simulation.run(until=22.0)

    assert simulation.nodes[2].blocked_servers == 0

    assert simulation.nodes[2].idle_servers == 2

    assert not simulation.blocked_transfers[3]


def test_unblocked_server_resumes_service():

    simulation = create_blocking_network(
        num_packets=4
    )

    simulation.run(until=12.0)

    node2 = simulation.nodes[2]

    assert node2.busy_servers == 1

    assert node2.blocked_servers == 1

    assert node2.queue_length == 0

    packet4 = simulation.packets[4]

    visit = get_visit(packet4, 2)

    assert visit.service_start_time == 12.0


# ==================================================
# 4. BLOCKING TIME AND PROBABILITY
# ==================================================

@pytest.mark.parametrize(
    "packet_id, expected_blocking",
    [
        (1, 0.0),
        (2, 10.0),
        (3, 19.0)
    ]
)
def test_packet_blocking_time(
    packet_id,
    expected_blocking
):

    simulation = create_blocking_network()

    simulation.run()

    packet = simulation.packets[packet_id]

    visit = get_visit(packet, 2)

    assert visit.blocking_time == pytest.approx(
        expected_blocking
    )


def test_blocking_probability():

    simulation = create_blocking_network()

    simulation.run()

    assert simulation.transfer_attempts[3] == 3

    assert simulation.blocked_attempts[3] == 2

    assert simulation.get_blocking_probability(
        3
    ) == pytest.approx(2 / 3)


def test_unblocking_does_not_count_as_new_attempt():

    simulation = create_blocking_network()

    simulation.run(until=3.0)

    assert simulation.transfer_attempts[3] == 3

    assert simulation.blocked_attempts[3] == 2

    simulation.run()

    assert simulation.transfer_attempts[3] == 3

    assert simulation.blocked_attempts[3] == 2


# ==================================================
# 5. CAPACITY AND PACKET CONSERVATION
# ==================================================

@pytest.mark.parametrize(
    "capacity",
    [1, 2, 3]
)
def test_capacity_never_exceeded(capacity):

    simulation = create_blocking_network(
        capacity=capacity,
        num_packets=10
    )

    while not simulation.engine.fel.is_empty():

        simulation.engine.process_next_event()

        assert (
            simulation.nodes[3].number_in_system
            <= capacity
        )

        assert simulation.arrival_count == (
            len(simulation.completed_packets)
            + simulation.number_in_system
        )

    assert len(simulation.completed_packets) == 10

    assert simulation.number_in_system == 0

    assert not simulation.blocked_transfers[3]


def test_packet_conservation_after_draining():

    simulation = create_blocking_network()

    simulation.run()

    assert simulation.arrival_count == 3

    assert len(simulation.completed_packets) == 3

    assert simulation.number_in_system == 0

    assert simulation.engine.fel.is_empty()

    assert not simulation.blocked_transfers[3]

    completed_ids = [
        packet.packet_id
        for packet in simulation.completed_packets
    ]

    assert len(set(completed_ids)) == 3

    assert set(completed_ids) == set(
        simulation.packets
    )


# ==================================================
# 6. NO-BLOCKING SCENARIOS
# ==================================================

def test_no_blocking_with_sufficient_capacity():

    simulation = create_blocking_network(
        capacity=15
    )

    simulation.run()

    assert simulation.blocked_attempts[3] == 0

    assert simulation.get_blocking_probability(3) == 0.0

    assert len(simulation.completed_packets) == 3


def test_no_blocking_when_buffer_disabled():

    simulation = create_blocking_network(
        enable_finite_buffer=False
    )

    simulation.run()

    assert simulation.blocked_attempts[3] == 0

    assert simulation.get_blocking_probability(3) == 0.0

    assert len(simulation.completed_packets) == 3


# ==================================================
# 7. TIMESTAMP CONSISTENCY
# ==================================================

def test_residence_time_includes_blocking():

    simulation = create_blocking_network()

    simulation.run()

    for packet in simulation.completed_packets:

        for visit in packet.visits:

            assert visit.residence_time == pytest.approx(
                visit.waiting_time
                + visit.service_time
                + visit.blocking_time
            )


def test_end_to_end_latency_consistency():

    simulation = create_blocking_network()

    simulation.run()

    for packet in simulation.completed_packets:

        total_residence_time = sum(
            visit.residence_time
            for visit in packet.visits
        )

        assert packet.latency == pytest.approx(
            total_residence_time
        )


def test_final_simulation_clock():

    simulation = create_blocking_network()

    simulation.run()

    assert simulation.engine.clock == pytest.approx(
        34.0
    )
