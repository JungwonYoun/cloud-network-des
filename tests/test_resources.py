from copy import deepcopy

import pytest

from src.config import NODE_CONFIG
from src.resources import create_resource_configuration
from src.network import NetworkSimulation


def test_default_baseline_configuration():
    config = create_resource_configuration()

    assert config == NODE_CONFIG
    assert config is not NODE_CONFIG


def test_empty_allocation():
    config = create_resource_configuration({})

    assert config == NODE_CONFIG


def test_two_servers_at_one_node():
    config = create_resource_configuration({1: 2})

    assert config[1]["servers"] == 5


def test_split_resource_allocation():
    config = create_resource_configuration({1: 1, 6: 1})

    assert config[1]["servers"] == 4
    assert config[6]["servers"] == 2


def test_total_server_count():
    config = create_resource_configuration({1: 2})

    simulation = NetworkSimulation(node_config=config)

    assert simulation.total_servers == 24


def test_original_configuration_preserved():
    original = deepcopy(NODE_CONFIG)

    create_resource_configuration({1: 2})
    create_resource_configuration({3: 2})

    assert NODE_CONFIG == original


def test_non_resource_parameters_preserved():
    config = create_resource_configuration({1: 2})

    config[1]["servers"] -= 2

    assert config == NODE_CONFIG


@pytest.mark.parametrize(
    "allocation",
    [
        {1: 1},
        {1: 3},
        {8: 2},
        {9: 2},
        {0: 2},
        {1: -2},
        {1: 0},
        {1: 2.5},
        {1: "2"},
        {"1": 2},
        {1: True},
        [1, 2]
    ]
)
def test_invalid_allocations(allocation):
    with pytest.raises(ValueError):
        create_resource_configuration(allocation)


def test_node3_total_system_capacity():
    config = create_resource_configuration(
        {3: 2},
        buffer_capacity_mode="total_system"
    )

    simulation = NetworkSimulation(
        node_config=config,
        buffer_capacity_mode="total_system"
    )

    assert simulation.nodes[3].num_servers == 6
    assert simulation.nodes[3].queue_capacity == 9
    assert config[3]["capacity"] == 15


def test_node3_waiting_buffer_capacity():
    config = create_resource_configuration(
        {3: 2},
        buffer_capacity_mode="waiting_buffer"
    )

    simulation = NetworkSimulation(
        node_config=config,
        buffer_capacity_mode="waiting_buffer"
    )

    assert simulation.nodes[3].num_servers == 6
    assert simulation.nodes[3].queue_capacity == 15


def test_invalid_buffer_capacity_mode():
    with pytest.raises(ValueError):
        create_resource_configuration(
            {3: 2},
            buffer_capacity_mode="invalid"
        )
