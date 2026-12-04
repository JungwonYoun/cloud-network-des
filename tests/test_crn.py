from copy import deepcopy
import math

import numpy as np

from src.config import NODE_CONFIG
from src.distributions import RandomStreams
from src.network import NetworkSimulation


def test_same_seed_reproducibility():
    streams_a = RandomStreams(42)
    streams_b = RandomStreams(42)

    values_a = streams_a.packet_rng(
        1, 2, "service"
    ).random(10)

    values_b = streams_b.packet_rng(
        1, 2, "service"
    ).random(10)

    assert np.array_equal(values_a, values_b)


def test_different_seeds():
    streams_a = RandomStreams(42)
    streams_b = RandomStreams(43)

    values_a = streams_a.packet_rng(
        1, 2, "service"
    ).random(10)

    values_b = streams_b.packet_rng(
        1, 2, "service"
    ).random(10)

    assert not np.array_equal(values_a, values_b)


def test_different_packet_ids():
    streams = RandomStreams(42)

    values_a = streams.packet_rng(
        1, 2, "service"
    ).random(10)

    values_b = streams.packet_rng(
        2, 2, "service"
    ).random(10)

    assert not np.array_equal(values_a, values_b)


def test_different_node_ids():
    streams = RandomStreams(42)

    values_a = streams.packet_rng(
        1, 2, "service"
    ).random(10)

    values_b = streams.packet_rng(
        1, 3, "service"
    ).random(10)

    assert not np.array_equal(values_a, values_b)


def test_different_random_purposes():
    streams = RandomStreams(42)

    values_a = streams.packet_rng(
        1, 2, "service"
    ).random(10)

    values_b = streams.packet_rng(
        1, 2, "routing"
    ).random(10)

    assert not np.array_equal(values_a, values_b)


def test_call_order_independence():
    streams = RandomStreams(42)

    first = streams.packet_rng(
        1, 2, "service"
    ).random(10)

    streams.packet_rng(
        2, 3, "routing"
    ).random(100)

    second = streams.packet_rng(
        1, 2, "service"
    ).random(10)

    assert np.array_equal(first, second)


def test_crn_disabled_by_default():
    simulation = NetworkSimulation()

    assert simulation.use_crn is False


def test_crn_across_server_configurations():
    baseline_config = deepcopy(NODE_CONFIG)

    upgrade_config = deepcopy(NODE_CONFIG)
    upgrade_config[1]["servers"] += 2

    baseline = NetworkSimulation(
        node_config=baseline_config,
        seed=42,
        use_crn=True
    )

    upgrade = NetworkSimulation(
        node_config=upgrade_config,
        seed=42,
        use_crn=True
    )

    arrivals_a = baseline.schedule_nhpp_arrivals(
        observation_time=1000.0
    )

    arrivals_b = upgrade.schedule_nhpp_arrivals(
        observation_time=1000.0
    )

    assert np.array_equal(arrivals_a, arrivals_b)
    assert len(arrivals_a) > 0

    baseline.run()
    upgrade.run()

    assert baseline.packets.keys() == upgrade.packets.keys()

    assert baseline.total_servers == 22
    assert upgrade.total_servers == 24

    for packet_id in baseline.packets:

        packet_a = baseline.packets[packet_id]
        packet_b = upgrade.packets[packet_id]

        assert packet_a.arrival_time == packet_b.arrival_time

        path_a = [
            visit.node_id
            for visit in packet_a.visits
        ]

        path_b = [
            visit.node_id
            for visit in packet_b.visits
        ]

        assert path_a == path_b

        for visit_a, visit_b in zip(
            packet_a.visits,
            packet_b.visits
        ):
            assert math.isclose(
                visit_a.service_time,
                visit_b.service_time,
                rel_tol=1e-9,
                abs_tol=1e-9
            )

    assert baseline.number_in_system == 0
    assert upgrade.number_in_system == 0

    assert len(baseline.completed_packets) == len(arrivals_a)
    assert len(upgrade.completed_packets) == len(arrivals_b)

