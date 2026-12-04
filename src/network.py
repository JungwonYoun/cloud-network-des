"""
Multi-node discrete-event simulation for the
distributed cloud edge-to-core network.

All time values are expressed in milliseconds.
"""

import math

from copy import deepcopy

from src.config import (
    NODE_CONFIG,
    ROUTING,
    INITIAL_NODE,
    SINK_NODE,
    BASE_SEED
)

from src.simulation import SimulationEngine
from src.entities import Node, Packet, ServerState
from src.events import EventType
from src.distributions import (
    RandomStreams,
    sample_service_time
)
from src.metrics import TimeWeightedStatistics
from src.arrivals import NHPPArrivalGenerator
from src.config import ARRIVAL_CONFIG, OBSERVATION_TIME
from src.config import BUFFER_CAPACITY_MODE
from collections import defaultdict, deque

def resolve_queue_capacity(
    capacity,
    num_servers,
    capacity_mode
):
    """Convert configured capacity into waiting queue capacity."""

    if capacity_mode not in (
        "total_system",
        "waiting_buffer"
    ):
        raise ValueError("Invalid buffer capacity mode.")

    # Unlimited queue.
    if capacity is None:
        return None

    if (
        not isinstance(capacity, int)
        or capacity < 0
    ):
        raise ValueError("Invalid buffer capacity.")

    if (
        not isinstance(num_servers, int)
        or num_servers <= 0
    ):
        raise ValueError("Invalid number of servers.")

    # K represents the total number of packets
    # in service and in the waiting queue.
    if capacity_mode == "total_system":

        if capacity < num_servers:
            raise ValueError(
                "Total capacity cannot be smaller "
                "than the number of servers."
            )

        return capacity - num_servers

    # K represents waiting queue capacity only.
    return capacity

class NetworkSimulation:

    def __init__(
        self,
        node_config=None,
        routing=None,
        seed=BASE_SEED,
        service_time_sampler=None,
        buffer_capacity_mode=BUFFER_CAPACITY_MODE,
        enable_finite_buffer=True
    ):
        # Global simulation engine.
        self.engine = SimulationEngine()

        # Copy configuration to avoid modifying
        # the original global settings.
        self.node_config = deepcopy(
            NODE_CONFIG if node_config is None
            else node_config
        )

        self.routing = deepcopy(
            ROUTING if routing is None
            else routing
        )

        self.initial_node = INITIAL_NODE
        self.sink_node = SINK_NODE

        # Random number streams.
        self.random_streams = RandomStreams(seed)

        self.service_time_sampler = (
            service_time_sampler
        )

        # Processing nodes and statistics.
        self.nodes = {}
        self.metrics = {}

        self.buffer_capacity_mode = buffer_capacity_mode
        self.enable_finite_buffer = enable_finite_buffer    

        self.initialize_nodes()

        # Blocked upstream transfers by destination.
        self.blocked_transfers = defaultdict(deque)

        # Initial transfer attempts by destination.
        self.transfer_attempts = defaultdict(int)

        # Initially blocked transfer attempts.
        self.blocked_attempts = defaultdict(int)

        # Packet management.
        self.packets = {}
        self.completed_packets = []

        self.arrival_count = 0
        self.next_packet_id = 1
        # Register network event handlers.
        self.engine.register_handler(
            EventType.ARRIVAL,
            self.handle_arrival
        )

        self.engine.register_handler(
            EventType.SERVICE_COMPLETION,
            self.handle_service_completion
        )


    # ==================================================
    # 1. NODE INITIALIZATION
    # ==================================================

    def initialize_nodes(self):

        for node_id, config in self.node_config.items():

            if node_id == self.sink_node:
                continue

            if self.enable_finite_buffer:

                queue_capacity = resolve_queue_capacity(
                    capacity=config["capacity"],
                    num_servers=config["servers"],
                    capacity_mode=self.buffer_capacity_mode
                )

            else:

                queue_capacity = None

            self.nodes[node_id] = Node(
                node_id=node_id,
                num_servers=config["servers"],
                queue_capacity=queue_capacity
            )

            self.metrics[node_id] = TimeWeightedStatistics(
                start_time=self.engine.clock
            )

    # ==================================================
    # 2. SERVICE TIME GENERATION
    # ==================================================

    def generate_service_time(self, node_id):
        """Generate a service time for a processing node."""

        if node_id not in self.nodes:
            raise ValueError(
                f"Invalid processing node: {node_id}"
            )

        if self.service_time_sampler is not None:

            service_time = self.service_time_sampler(
                node_id
            )

        else:

            service_time = sample_service_time(
                node_id=node_id,
                node_config=self.node_config[node_id],
                random_streams=self.random_streams
            )

        if (
            not math.isfinite(service_time)
            or service_time < 0
        ):
            raise ValueError("Invalid service time.")

        return float(service_time)


    # ==================================================
    # 3. NETWORK STATE
    # ==================================================

    @property
    def total_servers(self):
        """Return the total number of processing servers."""

        return sum(
            node.num_servers
            for node in self.nodes.values()
        )


    @property
    def number_in_system(self):
        """Return the number of packets in processing nodes."""

        return sum(
            node.number_in_system
            for node in self.nodes.values()
        )


    def get_network_state(self):
        """Return a snapshot of the current network state."""

        return {
            node_id: {
                "servers": node.num_servers,
                "idle_servers": node.idle_servers,
                "busy_servers": node.busy_servers,
                "blocked_servers": node.blocked_servers,
                "queue_length": node.queue_length,
                "number_in_system": node.number_in_system
            }
            for node_id, node in self.nodes.items()
        }
    # ==================================================
    # 4. NETWORK ROUTING
    # ==================================================

    def select_next_node(self, node_id):
        """Select the next node using routing probabilities."""

        destinations = self.routing.get(node_id)

        if not destinations:
            raise ValueError(
                f"No routing destination for Node {node_id}"
            )

        # Deterministic routing.
        if len(destinations) == 1:
            return next(iter(destinations))

        # Probabilistic routing.
        rng = self.random_streams.routing[node_id]

        u = rng.random()

        cumulative_probability = 0.0

        for destination, probability in destinations.items():

            cumulative_probability += probability

            if u < cumulative_probability:
                return destination

        raise RuntimeError(
            f"Invalid routing probabilities for Node {node_id}"
        )
    # ==================================================
    # 5. EXTERNAL ARRIVALS
    # ==================================================

    def schedule_arrival(self, arrival_time):
        """Schedule an external packet arrival."""

        packet_id = self.next_packet_id

        self.engine.schedule_event(
            time=arrival_time,
            event_type=EventType.ARRIVAL,
            node_id=self.initial_node,
            packet_id=packet_id
        )

        self.next_packet_id += 1

        return packet_id


    def handle_arrival(self, event):
        """Process an external arrival event."""

        current_time = self.engine.clock

        packet = Packet(
            packet_id=event.packet_id,
            arrival_time=current_time
        )

        self.packets[packet.packet_id] = packet

        self.arrival_count += 1

        self.enter_node(
            packet,
            self.initial_node
        )
    # ==================================================
    # 6. NODE ENTRY
    # ==================================================

    def enter_node(self, packet, node_id):
        """Transfer a packet into a processing node or sink."""

        current_time = self.engine.clock

        # Arrival at the sink completes the packet.
        if node_id == self.sink_node:

            packet.departure_time = current_time

            self.completed_packets.append(packet)

            return

        node = self.nodes[node_id]

        # Record a new node visit.
        packet.add_visit(
            node_id=node_id,
            arrival_time=current_time
        )

        server = node.get_idle_server()

        if server is not None:

            self.start_service(
                node_id,
                packet,
                server
            )

        else:

            node.enqueue(packet)
    # ==================================================
    # 7. SERVICE START
    # ==================================================

    def start_service(self, node_id, packet, server):
        """Start processing a packet at a node."""

        current_time = self.engine.clock

        service_time = self.generate_service_time(
            node_id
        )

        packet.current_visit.service_start_time = (
            current_time
        )

        server.start_service(packet)

        completion_time = (
            current_time + service_time
        )

        self.engine.schedule_event(
            time=completion_time,
            event_type=EventType.SERVICE_COMPLETION,
            node_id=node_id,
            packet_id=packet.packet_id,
            server_id=server.server_id
        )
    # ==================================================
    # 8. SERVICE COMPLETION
    # ==================================================

    def handle_service_completion(self, event):
        current_time = self.engine.clock

        node_id = event.node_id

        node = self.nodes[node_id]

        server = node.servers[event.server_id]

        if (
            server.state != ServerState.BUSY
            or server.packet is None
            or server.packet.packet_id != event.packet_id
        ):

            raise RuntimeError(
                "Invalid service completion event."
            )

        packet = server.packet

        visit = packet.current_visit

        visit.service_completion_time = current_time

        destination = self.select_next_node(node_id)

        self.transfer_attempts[destination] += 1

        if self.can_accept_packet(destination):

            self.transfer_packet(
                node_id=node_id,
                server=server,
                destination=destination
            )

        else:

            self.block_transfer(
                node_id=node_id,
                server=server,
                destination=destination
            )



    def start_next_service(self, node_id):
        """Start service for waiting packets."""

        node = self.nodes[node_id]

        while node.queue_length > 0:

            server = node.get_idle_server()

            if server is None:
                break

            packet = node.dequeue()

            self.start_service(
                node_id,
                packet,
                server
            )


    # ==================================================
    # 9. SIMULATION EXECUTION
    # ==================================================

    def run(self, until=None):
        """Run the network simulation."""

        self.engine.run(until=until)

    # NHPP Generator
    def schedule_nhpp_arrivals(
        self,
        warmup_time=0.0,
        observation_time=OBSERVATION_TIME,
        min_rate=ARRIVAL_CONFIG["min_rate"],
        peak_rate=ARRIVAL_CONFIG["peak_rate"]
    ):
        """Generate and schedule external NHPP arrivals."""

        if (
            self.engine.clock != 0.0
            or not self.engine.fel.is_empty()
            or self.arrival_count != 0
            or self.next_packet_id != 1
        ):
            raise RuntimeError(
                "NHPP arrivals must be scheduled "
                "on a fresh simulation."
            )

        generator = NHPPArrivalGenerator(
            rng=self.random_streams.arrival,
            min_rate=min_rate,
            peak_rate=peak_rate,
            observation_time=observation_time,
            warmup_time=warmup_time
        )

        arrival_times = generator.generate_arrivals()

        for arrival_time in arrival_times:

            self.schedule_arrival(arrival_time)

        return arrival_times

    def can_accept_packet(self, node_id):
        """Check whether a destination can accept a packet."""

        if node_id == self.sink_node:
            return True

        if node_id not in self.nodes:
            raise ValueError(
                f"Invalid destination node: {node_id}"
            )

        return self.nodes[node_id].can_accept()

    def block_transfer(
        self,
        node_id,
        server,
        destination
    ):
        """Keep a completed packet at its upstream server."""

        server.block(destination)

        self.blocked_transfers[destination].append(
            (node_id, server.server_id)
        )

        self.blocked_attempts[destination] += 1

    def transfer_packet(
        self,
        node_id,
        server,
        destination
    ):
        """Transfer a packet and release its upstream server."""

        if not self.can_accept_packet(destination):

            raise RuntimeError(
                "Destination cannot accept the packet."
            )

        packet = server.packet

        if packet is None:

            raise RuntimeError(
                "No packet available for transfer."
            )

        packet.current_visit.departure_time = (
            self.engine.clock
        )

        server.release()

        self.enter_node(
            packet,
            destination
        )

        self.start_next_service(node_id)

        # A departure may create space for a
        # previously blocked upstream packet.
        self.try_unblock(node_id)

    def try_unblock(self, destination):
        """Release blocked transfers in FIFO order."""

        blocked_queue = self.blocked_transfers.get(
            destination
        )

        if not blocked_queue:
            return

        while (
            blocked_queue
            and self.can_accept_packet(destination)
        ):

            node_id, server_id = blocked_queue.popleft()

            server = self.nodes[node_id].servers[
                server_id
            ]

            if (
                server.state != ServerState.BLOCKED
                or server.blocked_destination != destination
                or server.packet is None
            ):

                raise RuntimeError(
                    "Invalid blocked transfer."
                )

            self.transfer_packet(
                node_id=node_id,
                server=server,
                destination=destination
            )

    def get_blocking_probability(self, destination=3):
        """Return the fraction of initially blocked transfers."""

        attempts = self.transfer_attempts[destination]

        if attempts == 0:
            return None

        return (
            self.blocked_attempts[destination]
            / attempts
        )
