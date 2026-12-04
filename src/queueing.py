"""
Single-node queueing simulation.

Integrates the simulation engine, packet entities,
server management, and service time generation.

This module provides a simplified queueing system
for incremental verification of the DES model.

All time values are expressed in milliseconds.
"""

import math

from src.events import EventType
from src.simulation import SimulationEngine
from src.entities import Packet, Node, ServerState
from src.distributions import (
    RandomStreams,
    sample_service_time
)
from src.metrics import TimeWeightedStatistics


class SingleNodeSimulation:

    def __init__(
        self,
        node_id,
        node_config,
        seed=42,
        service_time_sampler=None
    ):

        self.engine = SimulationEngine()
        self.metrics = TimeWeightedStatistics(
            start_time=self.engine.clock
            )

        self.node_config = node_config

        self.node = Node(
            node_id=node_id,
            num_servers=node_config["servers"],
            queue_capacity=None
        )

        self.random_streams = RandomStreams(seed)

        self.service_time_sampler = service_time_sampler

        self.packets = {}

        self.completed_packets = []

        self.arrival_count = 0

        self.next_packet_id = 1

        # Register event handlers.
        self.engine.register_handler(
            EventType.ARRIVAL,
            self.handle_arrival
        )

        self.engine.register_handler(
            EventType.SERVICE_COMPLETION,
            self.handle_service_completion
        )

    def update_time_weighted_statistics(
        self,
        current_time=None
    ):
        """Accumulate statistics before state changes."""

        if current_time is None:
            current_time = self.engine.clock
        
        self.metrics.update(
            current_time=current_time,
            queue_length=self.node.queue_length,
            number_in_system=self.node.number_in_system,
            busy_servers=self.node.busy_servers,
            blocked_servers=0
        )

    # ==================================================
    # 1. ARRIVAL SCHEDULING
    # ==================================================

    def schedule_arrival(self, arrival_time):
        """Schedule an external packet arrival."""

        packet_id = self.next_packet_id

        self.engine.schedule_event(
            time=arrival_time,
            event_type=EventType.ARRIVAL,
            node_id=self.node.node_id,
            packet_id=packet_id
        )

        self.next_packet_id += 1

        return packet_id


    # ==================================================
    # 2. ARRIVAL EVENT HANDLER
    # ==================================================

    def handle_arrival(self, event):
        """Process an arriving packet."""

        self.update_time_weighted_statistics()

        current_time = self.engine.clock

        packet = Packet(
            packet_id=event.packet_id,
            arrival_time=current_time
        )

        packet.add_visit(
            node_id=self.node.node_id,
            arrival_time=current_time
        )

        self.packets[packet.packet_id] = packet

        self.arrival_count += 1

        # Find an available server.
        server = self.node.get_idle_server()

        if server is not None:

            self.start_service(packet, server)

        else:

            self.node.enqueue(packet)


    # ==================================================
    # 3. SERVICE TIME GENERATION
    # ==================================================

    def generate_service_time(self):
        """Generate a random or predefined service time."""

        if self.service_time_sampler is not None:

            service_time = self.service_time_sampler()

        else:

            service_time = sample_service_time(
                node_id=self.node.node_id,
                node_config=self.node_config,
                random_streams=self.random_streams
            )

        if (
            not math.isfinite(service_time)
            or service_time < 0
        ):
            raise ValueError("Invalid service time.")

        return float(service_time)


    # ==================================================
    # 4. SERVICE START
    # ==================================================

    def start_service(self, packet, server):
        """Start service and schedule its completion."""

        current_time = self.engine.clock

        service_time = self.generate_service_time()

        packet.current_visit.service_start_time = (
            current_time
        )

        server.start_service(packet)

        completion_time = current_time + service_time

        self.engine.schedule_event(
            time=completion_time,
            event_type=EventType.SERVICE_COMPLETION,
            node_id=self.node.node_id,
            packet_id=packet.packet_id,
            server_id=server.server_id
        )


    # ==================================================
    # 5. SERVICE COMPLETION EVENT HANDLER
    # ==================================================

    def handle_service_completion(self, event):
        """Complete service and release the packet."""

        self.update_time_weighted_statistics()

        current_time = self.engine.clock

        server = self.node.servers[event.server_id]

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

        # No downstream blocking in the single-node model.
        visit.departure_time = current_time

        packet.departure_time = current_time

        server.release()

        self.completed_packets.append(packet)

        self.start_next_service()


    # ==================================================
    # 6. QUEUE MANAGEMENT
    # ==================================================

    def start_next_service(self):
        """Assign waiting packets to available servers."""

        while self.node.queue_length > 0:

            server = self.node.get_idle_server()

            if server is None:
                break

            packet = self.node.dequeue()

            self.start_service(packet, server)


    # ==================================================
    # 7. SIMULATION EXECUTION
    # ==================================================

    def run(self, until=None):
        """Run the simulation and finalize statistics."""
        
        self.engine.run(until=until)
        
        end_time = (
            self.engine.clock
            if until is None
            else until
        )
        
        self.update_time_weighted_statistics(
            current_time=end_time
        )


    # ==================================================
    # 8. BASIC STATISTICS
    # ==================================================

    def get_statistics(self):
        """Return basic packet-level statistics."""

        completed_count = len(self.completed_packets)

        if completed_count == 0:

            mean_waiting_time = None
            mean_service_time = None
            mean_residence_time = None

        else:

            mean_waiting_time = sum(
                p.current_visit.waiting_time
                for p in self.completed_packets
            ) / completed_count

            mean_service_time = sum(
                p.current_visit.service_time
                for p in self.completed_packets
            ) / completed_count

            mean_residence_time = sum(
                p.current_visit.residence_time
                for p in self.completed_packets
            ) / completed_count

        return {
            "clock": self.engine.clock,
            "arrivals": self.arrival_count,
            "departures": completed_count,
            "queue_length": self.node.queue_length,
            "busy_servers": self.node.busy_servers,
            "number_in_system": self.node.number_in_system,
            "mean_waiting_time": mean_waiting_time,
            "mean_service_time": mean_service_time,
            "mean_residence_time": mean_residence_time
        }

    def reset_statistics(self):
        """Reset time-weighted statistics after warm-up."""
        
        self.update_time_weighted_statistics()
        self.metrics.reset(
            current_time=self.engine.clock
        )
        
    def get_time_weighted_statistics(self):
        """Return time-weighted performance metrics."""
        
        return self.metrics.get_statistics(
            num_servers=self.node_config["servers"]
        )
