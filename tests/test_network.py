"""
Unit tests for the multi-node simulation architecture.
"""

import pytest

from src.events import EventType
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


# ==================================================
# NETWORK ROUTING TESTS
# ==================================================

from copy import deepcopy

from src.config import ROUTING


def create_deterministic_network(
    path="cpu",
    service_time=1.0,
    single_server=False
):

    routing = deepcopy(ROUTING)
    node_config = deepcopy(NODE_CONFIG)

    if path == "cpu":

        routing[2] = {3: 1.0}
        routing[3] = {4: 1.0}

    elif path == "gpu":

        routing[2] = {3: 1.0}
        routing[3] = {5: 1.0}

    elif path == "quarantine":

        routing[2] = {6: 1.0}

    else:

        raise ValueError("Unknown test path.")

    if single_server:

        for node_id in range(1, 8):

            node_config[node_id]["servers"] = 1

    return NetworkSimulation(
        node_config=node_config,
        routing=routing,
        service_time_sampler=lambda node_id: service_time
    )


@pytest.mark.parametrize(
    "path, expected_route, expected_latency",
    [
        ("cpu", [1, 2, 3, 4, 7], 5.0),
        ("gpu", [1, 2, 3, 5, 7], 5.0),
        ("quarantine", [1, 2, 6, 7], 4.0)
    ]
)
def test_deterministic_routing(
    path,
    expected_route,
    expected_latency
):

    simulation = create_deterministic_network(path)

    simulation.schedule_arrival(0.0)

    simulation.run()

    packet = simulation.completed_packets[0]

    actual_route = [
        visit.node_id
        for visit in packet.visits
    ]

    assert actual_route == expected_route

    assert packet.latency == pytest.approx(
        expected_latency
    )

    assert simulation.arrival_count == 1

    assert len(simulation.completed_packets) == 1

    assert simulation.number_in_system == 0

# ode Visit Timestamp Test
def test_node_visit_timestamps():

    simulation = create_deterministic_network("cpu")

    simulation.schedule_arrival(0.0)

    simulation.run()

    packet = simulation.completed_packets[0]

    for index, visit in enumerate(packet.visits):

        assert visit.arrival_time == pytest.approx(
            float(index)
        )

        assert visit.service_start_time == pytest.approx(
            float(index)
        )

        assert visit.service_completion_time == pytest.approx(
            float(index + 1)
        )

        assert visit.departure_time == pytest.approx(
            float(index + 1)
        )

        assert visit.waiting_time == 0.0

        assert visit.service_time == 1.0

        assert visit.blocking_time == 0.0

        assert visit.residence_time == 1.0

    assert packet.latency == pytest.approx(
        sum(
            visit.residence_time
            for visit in packet.visits
        )
    )

# Multiple Packets & FIFO Test
def test_multiple_packets_and_fifo():

    simulation = create_deterministic_network(
        path="cpu",
        single_server=True
    )

    for _ in range(3):

        simulation.schedule_arrival(0.0)

    simulation.run(until=0.0)

    assert simulation.nodes[1].busy_servers == 1

    assert simulation.nodes[1].queue_length == 2

    assert [
        packet.packet_id
        for packet in simulation.nodes[1].queue
    ] == [2, 3]

    # Different nodes should process packets
    # simultaneously.
    simulation.run(until=1.0)

    assert simulation.nodes[1].busy_servers == 1
    assert simulation.nodes[2].busy_servers == 1

    simulation.run()

    assert [
        packet.packet_id
        for packet in simulation.completed_packets
    ] == [1, 2, 3]

    assert [
        packet.latency
        for packet in simulation.completed_packets
    ] == pytest.approx([5.0, 6.0, 7.0])

    assert [
        packet.visits[0].waiting_time
        for packet in simulation.completed_packets
    ] == pytest.approx([0.0, 1.0, 2.0])

    assert simulation.number_in_system == 0

# Packet Conservation Test
def test_network_packet_conservation():

    simulation = NetworkSimulation(seed=42)

    for i in range(100):

        simulation.schedule_arrival(float(i))

    for time in [10.0, 30.0, 60.0, 99.0]:

        simulation.run(until=time)

        assert simulation.arrival_count == (
            len(simulation.completed_packets)
            + simulation.number_in_system
        )

    simulation.run()

    assert simulation.arrival_count == 100

    assert len(simulation.completed_packets) == 100

    assert simulation.number_in_system == 0

    completed_ids = {
        packet.packet_id
        for packet in simulation.completed_packets
    }

    assert len(completed_ids) == 100

    assert completed_ids == set(
        simulation.packets
    )

    assert simulation.engine.fel.is_empty()

# Partial Simulation Test
def test_partial_network_simulation():

    simulation = create_deterministic_network("cpu")

    simulation.schedule_arrival(0.0)

    simulation.run(until=2.5)

    assert simulation.engine.clock == 2.5

    assert simulation.nodes[3].busy_servers == 1

    assert len(simulation.completed_packets) == 0

    assert simulation.number_in_system == 1

    simulation.run()

    assert simulation.engine.clock == 5.0

    assert len(simulation.completed_packets) == 1

    assert simulation.number_in_system == 0

# Random Service Time Integration Test
def test_random_service_time_integration():

    simulation = NetworkSimulation(seed=42)

    valid_routes = {
        (1, 2, 3, 4, 7),
        (1, 2, 3, 5, 7),
        (1, 2, 6, 7)
    }

    for i in range(100):

        simulation.schedule_arrival(float(i))

    simulation.run()

    assert len(simulation.completed_packets) == 100

    for packet in simulation.completed_packets:

        route = tuple(
            visit.node_id
            for visit in packet.visits
        )

        assert route in valid_routes

        assert packet.latency > 0

        for visit in packet.visits:

            assert visit.service_time > 0

            assert visit.waiting_time >= 0

            assert visit.blocking_time == 0

        assert packet.latency == pytest.approx(
            sum(
                visit.residence_time
                for visit in packet.visits
            )
        )

# ==================================================
# NHPP ARRIVAL INTEGRATION TESTS
# ==================================================

def test_nhpp_arrival_scheduling():

    simulation = NetworkSimulation(seed=42)

    arrivals = simulation.schedule_nhpp_arrivals(
        observation_time=100.0
    )

    assert len(arrivals) > 0

    assert len(simulation.engine.fel) == len(arrivals)

    assert simulation.arrival_count == 0

    assert simulation.next_packet_id == len(arrivals) + 1

    assert simulation.engine.clock == 0.0


def test_nhpp_arrival_reproducibility():

    simulation1 = NetworkSimulation(seed=42)

    simulation2 = NetworkSimulation(seed=42)

    arrivals1 = simulation1.schedule_nhpp_arrivals(
        observation_time=100.0
    )

    arrivals2 = simulation2.schedule_nhpp_arrivals(
        observation_time=100.0
    )

    assert arrivals1 == arrivals2


def test_nhpp_arrival_event_contents():

    simulation = NetworkSimulation(seed=42)

    arrivals = simulation.schedule_nhpp_arrivals(
        observation_time=100.0
    )

    for packet_id, arrival_time in enumerate(
        arrivals,
        start=1
    ):

        event = simulation.engine.fel.pop()

        assert event.packet_id == packet_id

        assert event.node_id == simulation.initial_node

        assert event.time == pytest.approx(arrival_time)

        assert event.event_type == EventType.ARRIVAL

    assert simulation.engine.fel.is_empty()


def test_nhpp_packet_conservation():

    simulation = NetworkSimulation(seed=42)

    arrivals = simulation.schedule_nhpp_arrivals(
        observation_time=1000.0
    )

    simulation.run(until=1000.0)

    assert simulation.arrival_count == len(arrivals)

    assert simulation.arrival_count == (
        len(simulation.completed_packets)
        + simulation.number_in_system
    )

    simulation.run()

    assert len(simulation.completed_packets) == len(arrivals)

    assert simulation.number_in_system == 0

    assert simulation.engine.fel.is_empty()


def test_nhpp_warmup_integration():

    simulation = NetworkSimulation(seed=42)

    arrivals = simulation.schedule_nhpp_arrivals(
        warmup_time=100.0,
        observation_time=200.0
    )

    expected_warmup_count = sum(
        time < 100.0
        for time in arrivals
    )

    simulation.run(until=100.0)

    assert simulation.arrival_count == expected_warmup_count

    simulation.run(until=300.0)

    assert simulation.arrival_count == len(arrivals)

    simulation.run()

    assert len(simulation.completed_packets) == len(arrivals)

    assert simulation.number_in_system == 0


def test_duplicate_nhpp_scheduling():

    simulation = NetworkSimulation(seed=42)

    simulation.schedule_nhpp_arrivals(
        observation_time=100.0
    )

    with pytest.raises(RuntimeError):

        simulation.schedule_nhpp_arrivals(
            observation_time=100.0
        )


def test_nhpp_scheduling_after_manual_arrival():

    simulation = NetworkSimulation(seed=42)

    simulation.schedule_arrival(1.0)

    with pytest.raises(RuntimeError):

        simulation.schedule_nhpp_arrivals()


def test_nhpp_scheduling_after_simulation_started():

    simulation = NetworkSimulation(seed=42)

    simulation.run(until=10.0)

    with pytest.raises(RuntimeError):

        simulation.schedule_nhpp_arrivals()
