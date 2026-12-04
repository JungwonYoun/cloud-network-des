"""
Verification tests for the single-node queueing model.
"""

import pytest

from src.config import NODE_CONFIG
from src.queueing import SingleNodeSimulation


# ==================================================
# 1. TEST CONFIGURATION
# ==================================================

def create_simulation(
    num_servers=1,
    service_time=4.0
):

    node_config = {
        "servers": num_servers,
        "distribution": "exponential",
        "parameters": {
            "rate": 0.5
        }
    }

    return SingleNodeSimulation(
        node_id=1,
        node_config=node_config,
        seed=42,
        service_time_sampler=lambda: service_time
    )


# ==================================================
# 2. INITIAL STATE
# ==================================================

def test_initial_state():

    simulation = create_simulation()

    assert simulation.engine.clock == 0.0
    assert simulation.arrival_count == 0
    assert simulation.node.queue_length == 0
    assert simulation.node.busy_servers == 0
    assert simulation.node.idle_servers == 1
    assert len(simulation.completed_packets) == 0


# ==================================================
# 3. SINGLE PACKET
# ==================================================

def test_single_packet():

    simulation = create_simulation()

    packet_id = simulation.schedule_arrival(2.0)

    simulation.run()

    packet = simulation.packets[packet_id]

    visit = packet.current_visit

    assert visit.arrival_time == 2.0
    assert visit.service_start_time == 2.0
    assert visit.service_completion_time == 6.0
    assert visit.departure_time == 6.0

    assert visit.waiting_time == 0.0
    assert visit.service_time == 4.0
    assert visit.blocking_time == 0.0
    assert visit.residence_time == 4.0

    assert packet.latency == 4.0


# ==================================================
# 4. FIFO QUEUE
# ==================================================

def test_fifo_queue():

    simulation = create_simulation()

    simulation.schedule_arrival(0.0)
    simulation.schedule_arrival(1.0)
    simulation.schedule_arrival(2.0)

    simulation.run(until=2.0)

    assert simulation.node.busy_servers == 1
    assert simulation.node.queue_length == 2

    assert [
        packet.packet_id
        for packet in simulation.node.queue
    ] == [2, 3]

    simulation.run()

    assert [
        packet.packet_id
        for packet in simulation.completed_packets
    ] == [1, 2, 3]


# ==================================================
# 5. DETERMINISTIC EVENT TRACE
# ==================================================

def test_deterministic_event_trace():

    service_times = iter([4.0, 3.0, 2.0])

    simulation = SingleNodeSimulation(
        node_id=1,
        node_config={"servers": 1},
        seed=42,
        service_time_sampler=lambda: next(service_times)
    )

    simulation.schedule_arrival(0.0)
    simulation.schedule_arrival(1.0)
    simulation.schedule_arrival(5.0)

    simulation.run()

    expected_results = [
        (0.0, 0.0, 4.0, 0.0, 4.0),
        (1.0, 4.0, 7.0, 3.0, 6.0),
        (5.0, 7.0, 9.0, 2.0, 4.0)
    ]

    for packet, expected in zip(
        simulation.completed_packets,
        expected_results
    ):

        visit = packet.current_visit

        actual = (
            visit.arrival_time,
            visit.service_start_time,
            visit.departure_time,
            visit.waiting_time,
            visit.residence_time
        )

        assert actual == pytest.approx(expected)

    assert simulation.engine.clock == 9.0
    assert simulation.engine.processed_events == 6
    assert len(simulation.completed_packets) == 3


# ==================================================
# 6. MULTIPLE SERVERS
# ==================================================

def test_multiple_servers():

    simulation = create_simulation(
        num_servers=2,
        service_time=4.0
    )

    simulation.schedule_arrival(0.0)
    simulation.schedule_arrival(1.0)
    simulation.schedule_arrival(2.0)

    simulation.run(until=2.0)

    assert simulation.node.busy_servers == 2
    assert simulation.node.queue_length == 1

    simulation.run()

    assert simulation.packets[1].departure_time == 4.0
    assert simulation.packets[2].departure_time == 5.0
    assert simulation.packets[3].departure_time == 8.0

    assert (
        simulation.packets[3].current_visit.waiting_time
        == 2.0
    )


# ==================================================
# 7. SIMULTANEOUS EVENTS
# ==================================================

def test_simultaneous_arrival_and_completion():

    simulation = create_simulation()

    simulation.schedule_arrival(0.0)
    simulation.schedule_arrival(4.0)

    simulation.run(until=4.0)

    assert len(simulation.completed_packets) == 1
    assert simulation.node.busy_servers == 1
    assert simulation.node.queue_length == 0

    assert (
        simulation.packets[2].current_visit.waiting_time
        == 0.0
    )


# ==================================================
# 8. PACKET CONSERVATION
# ==================================================

def test_packet_conservation():

    simulation = create_simulation()

    for arrival_time in range(10):

        simulation.schedule_arrival(
            float(arrival_time)
        )

    simulation.run(until=9.0)

    assert simulation.arrival_count == 10

    assert simulation.arrival_count == (
        len(simulation.completed_packets)
        + simulation.node.number_in_system
    )

    simulation.run()

    assert len(simulation.completed_packets) == 10
    assert simulation.node.number_in_system == 0
    assert simulation.node.idle_servers == 1


# ==================================================
# 9. BASIC STATISTICS
# ==================================================

def test_basic_statistics():

    service_times = iter([4.0, 3.0, 2.0])

    simulation = SingleNodeSimulation(
        node_id=1,
        node_config={"servers": 1},
        service_time_sampler=lambda: next(service_times)
    )

    simulation.schedule_arrival(0.0)
    simulation.schedule_arrival(1.0)
    simulation.schedule_arrival(5.0)

    simulation.run()

    stats = simulation.get_statistics()

    assert stats["arrivals"] == 3
    assert stats["departures"] == 3

    assert stats["mean_waiting_time"] == pytest.approx(
        5 / 3
    )

    assert stats["mean_service_time"] == pytest.approx(
        3.0
    )

    assert stats["mean_residence_time"] == pytest.approx(
        14 / 3
    )


# ==================================================
# 10. EMPTY SYSTEM
# ==================================================

def test_empty_system_statistics():

    simulation = create_simulation()

    simulation.run()

    stats = simulation.get_statistics()

    assert stats["arrivals"] == 0
    assert stats["departures"] == 0
    assert stats["mean_waiting_time"] is None
    assert stats["mean_service_time"] is None
    assert stats["mean_residence_time"] is None


# ==================================================
# 11. RANDOM SERVICE TIME INTEGRATION
# ==================================================

def test_random_service_time_integration():

    simulation = SingleNodeSimulation(
        node_id=1,
        node_config=NODE_CONFIG[1],
        seed=42
    )

    for arrival_time in range(20):

        simulation.schedule_arrival(
            float(arrival_time)
        )

    simulation.run()

    assert simulation.arrival_count == 20
    assert len(simulation.completed_packets) == 20

    assert simulation.node.number_in_system == 0

    for packet in simulation.completed_packets:

        visit = packet.current_visit

        assert visit.service_time > 0
        assert visit.waiting_time >= 0
        assert visit.blocking_time == 0

        assert visit.residence_time == pytest.approx(
            visit.waiting_time + visit.service_time
        )
# ==================================================
# TIME-WEIGHTED STATISTICS INTEGRATION
# ==================================================

def test_time_weighted_statistics_integration():

    service_times = iter([4.0, 3.0, 2.0])

    simulation = SingleNodeSimulation(
        node_id=1,
        node_config={"servers": 1},
        seed=42,
        service_time_sampler=lambda: next(service_times)
    )

    simulation.schedule_arrival(0.0)
    simulation.schedule_arrival(1.0)
    simulation.schedule_arrival(5.0)

    simulation.run()

    stats = simulation.get_time_weighted_statistics()

    assert stats["observation_time"] == 9.0

    assert stats["average_queue_length"] == (
        pytest.approx(5 / 9)
    )

    assert stats["average_number_in_system"] == (
        pytest.approx(14 / 9)
    )

    assert stats["utilization"] == (
        pytest.approx(1.0)
    )


def test_statistics_at_fixed_end_time():

    simulation = create_simulation(
        num_servers=1,
        service_time=4.0
    )

    simulation.schedule_arrival(0.0)

    simulation.run(until=10.0)

    stats = simulation.get_time_weighted_statistics()

    assert simulation.engine.clock == 10.0

    assert stats["observation_time"] == 10.0

    assert stats["average_queue_length"] == 0.0

    assert stats["average_number_in_system"] == (
        pytest.approx(0.4)
    )

    assert stats["utilization"] == (
        pytest.approx(0.4)
    )


def test_statistics_reset_preserves_system():

    simulation = create_simulation(
        num_servers=1,
        service_time=4.0
    )

    simulation.schedule_arrival(0.0)
    simulation.schedule_arrival(1.0)

    simulation.run(until=2.0)

    simulation.reset_statistics()

    assert simulation.node.queue_length == 1
    assert simulation.node.busy_servers == 1

    assert simulation.metrics.start_time == 2.0
    assert simulation.metrics.queue_area == 0.0
    assert simulation.metrics.busy_area == 0.0

    simulation.run(until=8.0)

    stats = simulation.get_time_weighted_statistics()

    assert stats["observation_time"] == 6.0

    assert stats["average_queue_length"] == (
        pytest.approx(2 / 6)
    )

    assert stats["average_number_in_system"] == (
        pytest.approx(8 / 6)
    )

    assert stats["utilization"] == (
        pytest.approx(1.0)
    )


def test_empty_system_fixed_observation():

    simulation = create_simulation()

    simulation.run(until=10.0)

    stats = simulation.get_time_weighted_statistics()

    assert simulation.engine.clock == 10.0
    assert stats["observation_time"] == 10.0
    assert stats["average_queue_length"] == 0.0
    assert stats["average_number_in_system"] == 0.0
    assert stats["utilization"] == 0.0
