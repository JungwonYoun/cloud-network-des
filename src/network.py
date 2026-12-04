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
from src.entities import Node
from src.distributions import (
    RandomStreams,
    sample_service_time
)
from src.metrics import TimeWeightedStatistics


class NetworkSimulation:

    def __init__(
        self,
        node_config=None,
        routing=None,
        seed=BASE_SEED,
        service_time_sampler=None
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

        self.initialize_nodes()

        # Packet management.
        self.packets = {}
        self.completed_packets = []

        self.arrival_count = 0
        self.next_packet_id = 1


    # ==================================================
    # 1. NODE INITIALIZATION
    # ==================================================

    def initialize_nodes(self):
        """Create processing nodes and their metrics."""

        for node_id, config in self.node_config.items():

            # The sink does not perform service.
            if node_id == self.sink_node:
                continue

            self.nodes[node_id] = Node(
                node_id=node_id,
                num_servers=config["servers"],
                queue_capacity=None
            )

            self.metrics[node_id] = (
                TimeWeightedStatistics(
                    start_time=self.engine.clock
                )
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
