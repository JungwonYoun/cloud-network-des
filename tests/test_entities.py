"""
Unit tests for simulation entities.
"""

import pytest

from src.entities import (
    NodeVisit,
    Packet,
    Server,
    ServerState,
    Node
)


# ==================================================
# 1. PACKET AND NODE VISIT TESTS
# ==================================================

def test_packet_latency():

    packet = Packet(101, 10.0)

    assert packet.latency is None

    packet.departure_time = 45.0

    assert packet.latency == 35.0


def test_packet_visit_history():

    packet = Packet(101, 0.0)

    assert packet.current_visit is None

    packet.add_visit(1, 0.0)
    packet.add_visit(2, 5.0)

    assert len(packet.visits) == 2
    assert packet.current_visit.node_id == 2

    assert [
        visit.node_id for visit in packet.visits
    ] == [1, 2]


def test_independent_packet_histories():

    packet1 = Packet(101, 0.0)
    packet2 = Packet(102, 1.0)

    packet1.add_visit(1, 0.0)

    assert len(packet1.visits) == 1
    assert len(packet2.visits) == 0


def test_node_visit_times():

    visit = NodeVisit(
        node_id=2,
        arrival_time=15.0,
        service_start_time=18.0,
        service_completion_time=20.0,
        departure_time=24.0
    )

    assert visit.waiting_time == 3.0
    assert visit.service_time == 2.0
    assert visit.blocking_time == 4.0
    assert visit.residence_time == 9.0

    assert visit.residence_time == (
        visit.waiting_time
        + visit.service_time
        + visit.blocking_time
    )


def test_incomplete_node_visit():

    visit = NodeVisit(
        node_id=1,
        arrival_time=0.0
    )

    assert visit.waiting_time is None
    assert visit.service_time is None
    assert visit.blocking_time is None
    assert visit.residence_time is None


# ==================================================
# 2. SERVER TESTS
# ==================================================

def test_server_initial_state():

    server = Server(0)

    assert server.state == ServerState.IDLE
    assert server.is_idle
    assert server.packet is None


def test_server_start_service():

    server = Server(0)
    packet = Packet(101, 0.0)

    server.start_service(packet)

    assert server.state == ServerState.BUSY
    assert server.packet is packet
    assert not server.is_idle


def test_server_release():

    server = Server(0)
    packet = Packet(101, 0.0)

    server.start_service(packet)

    released_packet = server.release()

    assert released_packet is packet
    assert server.is_idle
    assert server.packet is None


def test_server_blocking():

    server = Server(0)
    packet = Packet(101, 0.0)

    server.start_service(packet)
    server.block(destination=3)

    assert server.state == ServerState.BLOCKED
    assert server.packet is packet
    assert server.blocked_destination == 3
    assert not server.is_idle

    released_packet = server.release()

    assert released_packet is packet
    assert server.is_idle
    assert server.blocked_destination is None


def test_invalid_server_transitions():

    server = Server(0)
    packet = Packet(101, 0.0)

    with pytest.raises(RuntimeError):
        server.release()

    with pytest.raises(RuntimeError):
        server.block(destination=3)

    server.start_service(packet)

    with pytest.raises(RuntimeError):
        server.start_service(Packet(102, 1.0))

    server.block(destination=3)

    with pytest.raises(RuntimeError):
        server.start_service(Packet(103, 2.0))


# ==================================================
# 3. NODE TESTS
# ==================================================

def test_node_initial_state():

    node = Node(node_id=1, num_servers=3)

    assert node.num_servers == 3
    assert node.idle_servers == 3
    assert node.busy_servers == 0
    assert node.blocked_servers == 0
    assert node.queue_length == 0
    assert node.number_in_system == 0


def test_fifo_queue():

    node = Node(node_id=1, num_servers=1)

    packets = [
        Packet(101, 0.0),
        Packet(102, 1.0),
        Packet(103, 2.0)
    ]

    for packet in packets:
        node.enqueue(packet)

    assert node.queue_length == 3

    assert node.dequeue().packet_id == 101
    assert node.dequeue().packet_id == 102
    assert node.dequeue().packet_id == 103

    assert node.dequeue() is None


def test_idle_server_selection():

    node = Node(node_id=1, num_servers=2)

    server = node.get_idle_server()

    assert server.server_id == 0

    server.start_service(Packet(101, 0.0))

    server = node.get_idle_server()

    assert server.server_id == 1

    server.start_service(Packet(102, 0.0))

    assert node.get_idle_server() is None


def test_finite_queue_capacity():

    node = Node(
        node_id=3,
        num_servers=1,
        queue_capacity=2
    )

    node.servers[0].start_service(
        Packet(101, 0.0)
    )

    node.enqueue(Packet(102, 1.0))
    node.enqueue(Packet(103, 2.0))

    assert node.queue_length == 2
    assert not node.has_queue_space()
    assert not node.can_accept()

    with pytest.raises(RuntimeError):
        node.enqueue(Packet(104, 3.0))

    node.dequeue()

    assert node.has_queue_space()
    assert node.can_accept()


def test_unlimited_queue_capacity():

    node = Node(
        node_id=1,
        num_servers=1
    )

    for i in range(100):
        node.enqueue(Packet(i, 0.0))

    assert node.queue_length == 100
    assert node.has_queue_space()


def test_zero_queue_capacity():

    node = Node(
        node_id=1,
        num_servers=1,
        queue_capacity=0
    )

    assert node.can_accept()
    assert not node.has_queue_space()

    node.servers[0].start_service(
        Packet(101, 0.0)
    )

    assert not node.can_accept()


def test_number_in_system():

    node = Node(node_id=2, num_servers=2)

    node.servers[0].start_service(
        Packet(101, 0.0)
    )

    node.servers[1].start_service(
        Packet(102, 0.0)
    )

    node.servers[1].block(destination=3)

    node.enqueue(Packet(103, 1.0))
    node.enqueue(Packet(104, 2.0))

    assert node.busy_servers == 1
    assert node.blocked_servers == 1
    assert node.idle_servers == 0
    assert node.queue_length == 2

    assert node.number_in_system == 4


def test_invalid_node_configuration():

    with pytest.raises(ValueError):
        Node(node_id=1, num_servers=0)

    with pytest.raises(ValueError):
        Node(
            node_id=1,
            num_servers=1,
            queue_capacity=-1
        )
