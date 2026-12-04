"""
Core entities for the cloud network simulation.

Defines packets, node visit records, servers,
server states, and processing nodes.

All time values are expressed in milliseconds.
"""

from collections import deque
from dataclasses import dataclass, field
from enum import Enum


# ==================================================
# 1. NODE VISIT RECORD
# ==================================================

@dataclass
class NodeVisit:

    node_id: int
    arrival_time: float

    service_start_time: float | None = None
    service_completion_time: float | None = None
    departure_time: float | None = None

    @property
    def waiting_time(self):

        if self.service_start_time is None:
            return None

        return self.service_start_time - self.arrival_time

    @property
    def service_time(self):

        if (
            self.service_start_time is None
            or self.service_completion_time is None
        ):
            return None

        return (
            self.service_completion_time
            - self.service_start_time
        )

    @property
    def blocking_time(self):

        if (
            self.service_completion_time is None
            or self.departure_time is None
        ):
            return None

        return (
            self.departure_time
            - self.service_completion_time
        )

    @property
    def residence_time(self):

        if self.departure_time is None:
            return None

        return self.departure_time - self.arrival_time


# ==================================================
# 2. PACKET
# ==================================================

@dataclass
class Packet:

    packet_id: int
    arrival_time: float

    departure_time: float | None = None

    visits: list[NodeVisit] = field(
        default_factory=list
    )

    def add_visit(self, node_id, arrival_time):
        """Create a record for a new node visit."""

        visit = NodeVisit(
            node_id=node_id,
            arrival_time=arrival_time
        )

        self.visits.append(visit)

        return visit

    @property
    def current_visit(self):
        """Return the most recent node visit."""

        if not self.visits:
            return None

        return self.visits[-1]

    @property
    def latency(self):
        """Return completed end-to-end latency."""

        if self.departure_time is None:
            return None

        return self.departure_time - self.arrival_time


# ==================================================
# 3. SERVER STATES
# ==================================================

class ServerState(Enum):

    IDLE = "idle"
    BUSY = "busy"
    BLOCKED = "blocked"


# ==================================================
# 4. SERVER
# ==================================================

@dataclass
class Server:

    server_id: int

    state: ServerState = ServerState.IDLE

    packet: Packet | None = None

    blocked_destination: int | None = None

    @property
    def is_idle(self):

        return self.state == ServerState.IDLE

    def start_service(self, packet):
        """Assign a packet to an idle server."""

        if not self.is_idle:
            raise RuntimeError(
                "Server is not available."
            )

        self.packet = packet
        self.state = ServerState.BUSY

    def block(self, destination):
        """Hold a completed packet on the server."""

        if self.state != ServerState.BUSY:
            raise RuntimeError(
                "Only a busy server can become blocked."
            )

        self.state = ServerState.BLOCKED
        self.blocked_destination = destination

    def release(self):
        """Release the current packet and reset the server."""

        if self.is_idle or self.packet is None:
            raise RuntimeError(
                "Cannot release an idle server."
            )

        packet = self.packet

        self.packet = None
        self.blocked_destination = None
        self.state = ServerState.IDLE

        return packet


# ==================================================
# 5. PROCESSING NODE
# ==================================================

class Node:

    def __init__(
        self,
        node_id,
        num_servers,
        queue_capacity=None
    ):

        if num_servers <= 0:
            raise ValueError(
                "A processing node must have at least one server."
            )

        if queue_capacity is not None and queue_capacity < 0:
            raise ValueError(
                "Queue capacity cannot be negative."
            )

        self.node_id = node_id
        self.queue_capacity = queue_capacity

        self.servers = [
            Server(server_id=i)
            for i in range(num_servers)
        ]

        self.queue = deque()

    @property
    def num_servers(self):

        return len(self.servers)

    @property
    def queue_length(self):

        return len(self.queue)

    @property
    def busy_servers(self):

        return sum(
            server.state == ServerState.BUSY
            for server in self.servers
        )

    @property
    def blocked_servers(self):

        return sum(
            server.state == ServerState.BLOCKED
            for server in self.servers
        )

    @property
    def idle_servers(self):

        return sum(
            server.state == ServerState.IDLE
            for server in self.servers
        )

    @property
    def number_in_system(self):

        return (
            self.queue_length
            + self.busy_servers
            + self.blocked_servers
        )

    def get_idle_server(self):
        """Return the first available server."""

        for server in self.servers:

            if server.is_idle:
                return server

        return None

    def has_queue_space(self):
        """Check whether the waiting queue has space."""

        if self.queue_capacity is None:
            return True

        return self.queue_length < self.queue_capacity

    def can_accept(self):
        """Check whether the node can accept a packet."""

        return (
            self.get_idle_server() is not None
            or self.has_queue_space()
        )

    def enqueue(self, packet):
        """Add a packet to the waiting queue."""

        if not self.has_queue_space():
            raise RuntimeError(
                "The waiting queue is full."
            )

        self.queue.append(packet)

    def dequeue(self):
        """Remove the first waiting packet."""

        if not self.queue:
            return None

        return self.queue.popleft()
