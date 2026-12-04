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
    sample_service_time,
    sample_distribution
)
from src.metrics import TimeWeightedStatistics
from src.arrivals import NHPPArrivalGenerator
from src.config import ARRIVAL_CONFIG, OBSERVATION_TIME
from src.config import BUFFER_CAPACITY_MODE
from collections import defaultdict, deque
import numpy as np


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
        enable_finite_buffer=True,
        use_crn=False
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

        # Observation period information.
        self.observation_start = None
        self.observation_end = None

        # Saved observation-period statistics.
        self.observation_snapshot = None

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

        self.random_streams = RandomStreams(seed)
        self.use_crn = use_crn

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

    def generate_service_time(self, node_id, packet_id=None):
        """Generate a service time for a processing node."""

        if node_id not in self.nodes:
            raise ValueError(
                f"Invalid processing node: {node_id}"
            )

        if self.service_time_sampler is not None:

            service_time = self.service_time_sampler(
                node_id
            )

        elif self.use_crn:

            if packet_id is None:
                raise ValueError("CRN requires a packet ID.")

            rng = self.random_streams.packet_rng(
                packet_id=packet_id,
                node_id=node_id,
                purpose="service"
            )

            config = self.node_config[node_id]

            service_time = sample_distribution(
                rng=rng,
                distribution=config["distribution"],
                parameters=config["parameters"]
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

    def select_next_node(self, node_id, packet_id=None):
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
        if self.use_crn:

            if packet_id is None:
                raise ValueError("CRN requires a packet ID.")

            rng = self.random_streams.packet_rng(
                packet_id=packet_id,
                node_id=node_id,
                purpose="routing"
            )

        else:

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

        self.update_time_weighted_statistics(
            current_time
        )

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
            node_id,
            packet_id=packet.packet_id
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

        self.update_time_weighted_statistics(
            current_time
        )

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

        destination = self.select_next_node(
            node_id,
            packet_id=packet.packet_id
        )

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

        self.update_time_weighted_statistics()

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

    def update_time_weighted_statistics(
        self,
        current_time=None
    ):
        """Update time-weighted statistics for all nodes."""

        if current_time is None:

            current_time = self.engine.clock

        for node_id, node in self.nodes.items():

            self.metrics[node_id].update(
                current_time=current_time,
                queue_length=node.queue_length,
                number_in_system=node.number_in_system,
                busy_servers=node.busy_servers,
                blocked_servers=node.blocked_servers
            )

    def get_node_time_weighted_statistics(
        self,
        node_id
    ):
        """Return time-weighted statistics for one node."""

        if node_id not in self.nodes:

            raise ValueError(
                f"Invalid processing node: {node_id}"
            )

        self.update_time_weighted_statistics()

        return self.metrics[node_id].get_statistics(
            num_servers=self.nodes[node_id].num_servers
        )

    def get_all_node_time_weighted_statistics(self):
        """Return time-weighted statistics for all nodes."""

        self.update_time_weighted_statistics()

        return {
            node_id: self.metrics[node_id].get_statistics(
                num_servers=node.num_servers
            )
            for node_id, node in self.nodes.items()
        }

    def reset_statistics(self):
        """Reset statistics without changing network state."""

        current_time = self.engine.clock

        self.update_time_weighted_statistics(
            current_time
        )

        for metrics in self.metrics.values():

            metrics.reset(current_time)

        self.transfer_attempts.clear()

        self.blocked_attempts.clear()

    def run_observation(
        self,
        warmup_time,
        observation_time,
        drain=True
    ):
        """Run warm-up, observation, and optional draining."""

        if (
            not math.isfinite(warmup_time)
            or warmup_time < 0
        ):

            raise ValueError("Invalid warm-up time.")

        if (
            not math.isfinite(observation_time)
            or observation_time <= 0
        ):

            raise ValueError("Invalid observation time.")

        if (
            self.engine.clock != 0.0
            or self.arrival_count != 0
            or self.observation_snapshot is not None
        ):

            raise RuntimeError(
                "Observation requires a fresh simulation."
            )

        self.observation_start = float(warmup_time)

        self.observation_end = (
            self.observation_start
            + float(observation_time)
        )

        # Phase 1: Warm-up.
        # Process only events strictly before the
        # observation start.
        while not self.engine.fel.is_empty():

            event = self.engine.fel.peek()

            if event.time >= self.observation_start:
                break

            self.engine.process_next_event()

        self.update_time_weighted_statistics(
            self.observation_start
        )

        self.engine.clock = self.observation_start

        self.reset_statistics()

        initial_arrivals = self.arrival_count

        initial_departures = len(
            self.completed_packets
        )

        initial_population = self.number_in_system

        # Phase 2: Observation.
        # Use the half-open interval [start, end).
        while not self.engine.fel.is_empty():

            event = self.engine.fel.peek()

            if event.time >= self.observation_end:
                break

            self.engine.process_next_event()

        self.update_time_weighted_statistics(
            self.observation_end
        )

        self.engine.clock = self.observation_end

        # Save statistics before draining.
        self.observation_snapshot = {
            "start_time": self.observation_start,
            "end_time": self.observation_end,
            "duration": float(observation_time),

            "arrivals": (
                self.arrival_count
                - initial_arrivals
            ),

            "departures": (
                len(self.completed_packets)
                - initial_departures
            ),

            "initial_population": initial_population,

            "final_population": self.number_in_system,

            "node_statistics": (
                self.get_all_node_time_weighted_statistics()
            ),

            "transfer_attempts": dict(
                self.transfer_attempts
            ),

            "blocked_attempts": dict(
                self.blocked_attempts
            )
        }

        # Phase 3: Drain.
        if drain:

            self.run()

        return deepcopy(self.observation_snapshot)

    # Observation 중 도착한 Packet 추출
    def get_observation_packets(self):
        """Return packets arriving during the observation period."""

        if self.observation_snapshot is None:

            raise RuntimeError(
                "Observation has not been completed."
            )

        return [
            packet
            for packet in self.packets.values()
            if (
                self.observation_start
                <= packet.arrival_time
                < self.observation_end
            )
        ]

    # Observation Blocking Probability 계산
    def get_observation_blocking_probability(
        self,
        destination=3
    ):
        """Return blocking probability during observation."""

        if self.observation_snapshot is None:

            raise RuntimeError(
                "Observation has not been completed."
            )

        attempts = self.observation_snapshot[
            "transfer_attempts"
        ].get(destination, 0)

        blocked = self.observation_snapshot[
            "blocked_attempts"
        ].get(destination, 0)

        if attempts == 0:

            return None

        return blocked / attempts

    # Network Performance Metrics 계산
    def get_network_performance_metrics(self):
        """Calculate observation-period network metrics."""

        if self.observation_snapshot is None:

            raise RuntimeError(
                "Observation has not been completed."
            )

        snapshot = self.observation_snapshot

        duration = snapshot["duration"]

        observation_packets = (
            self.get_observation_packets()
        )

        completed_observation_packets = [
            packet
            for packet in observation_packets
            if packet.departure_time is not None
        ]

        incomplete_packets = (
            len(observation_packets)
            - len(completed_observation_packets)
        )

        # Avoid biased latency estimates caused
        # by unfinished observation packets.
        if incomplete_packets > 0:

            mean_latency = None
            p99_latency = None

        elif completed_observation_packets:

            latencies = [
                packet.latency
                for packet in completed_observation_packets
            ]

            mean_latency = float(
                np.mean(latencies)
            )

            p99_latency = float(
                np.percentile(latencies, 99)
            )

        else:

            mean_latency = None
            p99_latency = None

        throughput = (
            snapshot["departures"]
            / duration
            * 1000.0
        )

        arrival_rate = (
            snapshot["arrivals"]
            / duration
            * 1000.0
        )

        conservation_passed = (
            snapshot["initial_population"]
            + snapshot["arrivals"]
            == snapshot["departures"]
            + snapshot["final_population"]
        )

        return {
            "observation_time_ms": duration,

            "observation_arrivals": (
                snapshot["arrivals"]
            ),

            "observation_departures": (
                snapshot["departures"]
            ),

            "initial_population": (
                snapshot["initial_population"]
            ),

            "final_population": (
                snapshot["final_population"]
            ),

            "arrival_rate_packets_per_second": (
                arrival_rate
            ),

            "throughput_packets_per_second": (
                throughput
            ),

            "mean_latency_ms": mean_latency,

            "p99_latency_ms": p99_latency,

            "latency_sample_size": len(
                completed_observation_packets
            ),

            "incomplete_observation_packets": (
                incomplete_packets
            ),

            "blocking_probability_node3": (
                self.get_observation_blocking_probability(3)
            ),

            "packet_conservation_passed": (
                conservation_passed
            )
        }

    def get_node_visits(self, node_id):
        """Return all recorded visits to a processing node."""

        if node_id not in self.nodes:

            raise ValueError(
                f"Invalid processing node: {node_id}"
            )

        return [
            visit
            for packet in self.packets.values()
            for visit in packet.visits
            if visit.node_id == node_id
        ]

    def get_node_performance_metrics(self, node_id):
        """Calculate observation-period metrics for one node."""

        if self.observation_snapshot is None:

            raise RuntimeError(
                "Observation has not been completed."
            )

        if node_id not in self.nodes:

            raise ValueError(
                f"Invalid processing node: {node_id}"
            )

        start = self.observation_start
        end = self.observation_end

        duration = self.observation_snapshot["duration"]

        visits = self.get_node_visits(node_id)

        # Visits arriving during observation.
        observation_arrivals = [
            visit
            for visit in visits
            if start <= visit.arrival_time < end
        ]

        # Visits departing during observation.
        observation_departures = [
            visit
            for visit in visits
            if (
                visit.departure_time is not None
                and start <= visit.departure_time < end
            )
        ]

        # Completed visits from the arrival cohort.
        completed_visits = [
            visit
            for visit in observation_arrivals
            if visit.departure_time is not None
        ]

        incomplete_visits = (
            len(observation_arrivals)
            - len(completed_visits)
        )

        mean_waiting_time = None
        mean_service_time = None
        mean_blocking_time = None
        mean_residence_time = None

        # Calculate duration metrics only when
        # the entire arrival cohort is completed.
        if completed_visits and incomplete_visits == 0:

            mean_waiting_time = float(
                np.mean([
                    visit.waiting_time
                    for visit in completed_visits
                ])
            )

            mean_service_time = float(
                np.mean([
                    visit.service_time
                    for visit in completed_visits
                ])
            )

            mean_blocking_time = float(
                np.mean([
                    visit.blocking_time
                    for visit in completed_visits
                ])
            )

            mean_residence_time = float(
                np.mean([
                    visit.residence_time
                    for visit in completed_visits
                ])
            )

        time_weighted = self.observation_snapshot[
            "node_statistics"
        ][node_id]

        return {
            "node_id": node_id,

            "node_name": self.node_config[node_id]["name"],

            "num_servers": self.nodes[node_id].num_servers,

            "observation_time_ms": duration,

            "arrivals": len(observation_arrivals),

            "departures": len(observation_departures),

            "arrival_rate_packets_per_second": (
                len(observation_arrivals)
                / duration
                * 1000.0
            ),

            "throughput_packets_per_second": (
                len(observation_departures)
                / duration
                * 1000.0
            ),

            "mean_waiting_time_ms": mean_waiting_time,

            "mean_service_time_ms": mean_service_time,

            "mean_blocking_time_ms": mean_blocking_time,

            "mean_residence_time_ms": mean_residence_time,

            "visit_sample_size": len(completed_visits),

            "incomplete_visits": incomplete_visits,

            "average_queue_length": (
                time_weighted["average_queue_length"]
            ),

            "average_number_in_system": (
                time_weighted["average_number_in_system"]
            ),

            "utilization": (
                time_weighted["utilization"]
            ),

            "blocking_fraction": (
                time_weighted["blocking_fraction"]
            ),

            "server_occupancy": (
                time_weighted["server_occupancy"]
            )
        }

    def get_all_node_performance_metrics(self):
        """Return performance metrics for all processing nodes."""

        return {
            node_id: self.get_node_performance_metrics(
                node_id
            )
            for node_id in self.nodes
        }

    def calculate_observed_duration(
        self,
        start_time,
        end_time
    ):
        """Calculate the overlap with the observation window."""

        if self.observation_snapshot is None:

            raise RuntimeError(
                "Observation has not been completed."
            )

        if start_time is None:

            return 0.0

        if end_time is None:

            end_time = self.observation_end

        overlap_start = max(
            start_time,
            self.observation_start
        )

        overlap_end = min(
            end_time,
            self.observation_end
        )

        return max(
            0.0,
            overlap_end - overlap_start
        )

    def verify_littles_law(self, node_id):
        """Verify conventional and finite-window Little's Law."""

        stats = self.get_node_performance_metrics(
            node_id
        )

        duration = stats["observation_time_ms"]

        # Convert packets/s to packets/ms.
        arrival_rate = (
            stats["arrival_rate_packets_per_second"]
            / 1000.0
        )

        observed_l = stats["average_number_in_system"]

        observed_lq = stats["average_queue_length"]

        mean_w = stats["mean_residence_time_ms"]

        mean_wq = stats["mean_waiting_time_ms"]

        # Conventional Little's Law.
        conventional_l = (
            arrival_rate * mean_w
            if mean_w is not None
            else None
        )

        conventional_lq = (
            arrival_rate * mean_wq
            if mean_wq is not None
            else None
        )

        visits = self.get_node_visits(node_id)

        # Exact finite-window residence and waiting areas.
        residence_area = sum(
            self.calculate_observed_duration(
                visit.arrival_time,
                visit.departure_time
            )
            for visit in visits
        )

        waiting_area = sum(
            self.calculate_observed_duration(
                visit.arrival_time,
                visit.service_start_time
            )
            for visit in visits
        )

        corrected_l = residence_area / duration

        corrected_lq = waiting_area / duration

        def relative_error(actual, predicted):

            if predicted is None:

                return None

            if actual == 0:

                return (
                    0.0 if predicted == 0 else None
                )

            return (
                abs(actual - predicted)
                / abs(actual)
                * 100.0
            )

        return {
            "node_id": node_id,

            "node_name": stats["node_name"],

            "arrival_rate_packets_per_ms": arrival_rate,

            "observed_L": observed_l,

            "conventional_L": conventional_l,

            "conventional_L_error_pct": relative_error(
                observed_l,
                conventional_l
            ),

            "corrected_L": corrected_l,

            "corrected_L_error_pct": relative_error(
                observed_l,
                corrected_l
            ),

            "corrected_L_passed": math.isclose(
                observed_l,
                corrected_l,
                rel_tol=1e-9,
                abs_tol=1e-9
            ),

            "observed_Lq": observed_lq,

            "conventional_Lq": conventional_lq,

            "conventional_Lq_error_pct": relative_error(
                observed_lq,
                conventional_lq
            ),

            "corrected_Lq": corrected_lq,

            "corrected_Lq_error_pct": relative_error(
                observed_lq,
                corrected_lq
            ),

            "corrected_Lq_passed": math.isclose(
                observed_lq,
                corrected_lq,
                rel_tol=1e-9,
                abs_tol=1e-9
            )
        }

    def verify_all_littles_law(self):
        """Verify Little's Law for all processing nodes."""

        return {
            node_id: self.verify_littles_law(node_id)
            for node_id in self.nodes
        }
