"""Resource allocation utilities for network experiments."""

from copy import deepcopy

from src.config import (
    NODE_CONFIG,
    ADDITIONAL_RESOURCES,
    SINK_NODE,
    BUFFER_CAPACITY_MODE
)


def create_resource_configuration(
    allocation=None,
    buffer_capacity_mode=BUFFER_CAPACITY_MODE
):
    """Create a baseline or upgraded network configuration."""

    config = deepcopy(NODE_CONFIG)

    if buffer_capacity_mode not in (
        "total_system",
        "waiting_buffer"
    ):
        raise ValueError("Invalid buffer capacity mode.")

    if allocation is None:
        allocation = {}

    if not isinstance(allocation, dict):
        raise ValueError("Allocation must be a dictionary.")

    # Baseline configuration
    if not allocation:
        return config

    # Validate resource allocation
    for node_id, additional_servers in allocation.items():

        if (
            type(node_id) is not int
            or node_id not in config
            or node_id == SINK_NODE
        ):
            raise ValueError(
                f"Invalid processing node: {node_id}"
            )

        if (
            type(additional_servers) is not int
            or additional_servers <= 0
        ):
            raise ValueError(
                "Additional servers must be positive integers."
            )

    if sum(allocation.values()) != ADDITIONAL_RESOURCES:
        raise ValueError(
            f"Exactly {ADDITIONAL_RESOURCES} "
            "additional servers are required."
        )

    # Apply resource allocation
    for node_id, additional_servers in allocation.items():

        config[node_id]["servers"] += additional_servers

        capacity = config[node_id]["capacity"]

        if (
            buffer_capacity_mode == "total_system"
            and capacity is not None
            and config[node_id]["servers"] > capacity
        ):
            raise ValueError(
                f"Server count exceeds capacity at Node {node_id}."
            )

    return config
