"""
Unit and statistical sanity tests for random variate generation.
"""

import math

import numpy as np
import pytest

from src.distributions import (
    lognormal_parameters,
    RandomStreams,
    sample_distribution,
    sample_service_time
)


# ==================================================
# 1. PARAMETER CONVERSION TESTS
# ==================================================

def test_lognormal_parameter_conversion():

    mu, sigma = lognormal_parameters(4.0, 1.2)

    reconstructed_mean = math.exp(
        mu + sigma ** 2 / 2
    )

    reconstructed_variance = (
        math.exp(sigma ** 2) - 1
    ) * math.exp(
        2 * mu + sigma ** 2
    )

    assert reconstructed_mean == pytest.approx(4.0)

    assert reconstructed_variance == pytest.approx(
        1.2 ** 2
    )


def test_invalid_lognormal_parameters():

    with pytest.raises(ValueError):
        lognormal_parameters(0, 1.2)

    with pytest.raises(ValueError):
        lognormal_parameters(4.0, -1.2)


# ==================================================
# 2. RANDOM STREAM TESTS
# ==================================================

def test_same_seed_reproducibility():

    streams1 = RandomStreams(42)
    streams2 = RandomStreams(42)

    assert np.array_equal(
        streams1.arrival.random(100),
        streams2.arrival.random(100)
    )

    for node_id in [2, 3]:

        assert np.array_equal(
            streams1.routing[node_id].random(100),
            streams2.routing[node_id].random(100)
        )

    for node_id in range(1, 8):

        assert np.array_equal(
            streams1.service[node_id].random(100),
            streams2.service[node_id].random(100)
        )


def test_different_seeds():

    streams1 = RandomStreams(42)
    streams2 = RandomStreams(43)

    assert not np.array_equal(
        streams1.service[1].random(100),
        streams2.service[1].random(100)
    )


def test_separate_service_streams():

    streams = RandomStreams(42)

    assert not np.array_equal(
        streams.service[1].random(100),
        streams.service[2].random(100)
    )


def test_stream_isolation():

    streams1 = RandomStreams(42)
    streams2 = RandomStreams(42)

    # Consume random numbers from other streams.
    streams1.arrival.random(1000)
    streams1.routing[2].random(500)
    streams1.service[1].random(2000)

    # Node 2's service stream should remain unchanged.
    assert np.array_equal(
        streams1.service[2].random(100),
        streams2.service[2].random(100)
    )


# ==================================================
# 3. DISTRIBUTION MOMENT TESTS
# ==================================================

DISTRIBUTION_CASES = [
    (
        "lognormal",
        {"mean": 4.0, "std": 1.2},
        4.0,
        1.2 ** 2
    ),
    (
        "exponential",
        {"rate": 0.5},
        2.0,
        4.0
    ),
    (
        "triangular",
        {"min": 1, "mode": 2, "max": 4},
        7 / 3,
        7 / 18
    ),
    (
        "weibull",
        {"shape": 1.5, "scale": 6},
        6 * math.gamma(1 + 1 / 1.5),
        6 ** 2 * (
            math.gamma(1 + 2 / 1.5)
            - math.gamma(1 + 1 / 1.5) ** 2
        )
    ),
    (
        "erlang",
        {"shape": 3, "mean": 8},
        8.0,
        64 / 3
    ),
    (
        "gamma",
        {"shape": 2, "scale": 5},
        10.0,
        50.0
    ),
    (
        "uniform",
        {"min": 2, "max": 5},
        3.5,
        0.75
    )
]


@pytest.mark.parametrize(
    "distribution,parameters,expected_mean,expected_variance",
    DISTRIBUTION_CASES
)
def test_distribution_moments(
    distribution,
    parameters,
    expected_mean,
    expected_variance
):

    rng = np.random.default_rng(42)

    samples = sample_distribution(
        rng=rng,
        distribution=distribution,
        parameters=parameters,
        size=100000
    )

    assert len(samples) == 100000

    assert np.all(np.isfinite(samples))
    assert np.all(samples >= 0)

    assert np.mean(samples) == pytest.approx(
        expected_mean,
        rel=0.03
    )

    assert np.var(samples, ddof=1) == pytest.approx(
        expected_variance,
        rel=0.08
    )


# ==================================================
# 4. DISTRIBUTION SUPPORT TESTS
# ==================================================

def test_triangular_bounds():

    rng = np.random.default_rng(42)

    samples = sample_distribution(
        rng,
        "triangular",
        {"min": 1, "mode": 2, "max": 4},
        size=10000
    )

    assert np.all(samples >= 1)
    assert np.all(samples <= 4)


def test_uniform_bounds():

    rng = np.random.default_rng(42)

    samples = sample_distribution(
        rng,
        "uniform",
        {"min": 2, "max": 5},
        size=10000
    )

    assert np.all(samples >= 2)
    assert np.all(samples <= 5)


# ==================================================
# 5. SERVICE TIME SAMPLING TESTS
# ==================================================

def test_single_service_time():

    streams = RandomStreams(42)

    node_config = {
        "distribution": "lognormal",
        "parameters": {
            "mean": 4.0,
            "std": 1.2
        }
    }

    service_time = sample_service_time(
        node_id=1,
        node_config=node_config,
        random_streams=streams
    )

    assert isinstance(service_time, float)
    assert service_time > 0


def test_unsupported_distribution():

    rng = np.random.default_rng(42)

    with pytest.raises(ValueError):

        sample_distribution(
            rng,
            "unknown",
            {}
        )


def test_invalid_exponential_rate():

    rng = np.random.default_rng(42)

    with pytest.raises(ValueError):

        sample_distribution(
            rng,
            "exponential",
            {"rate": 0}
        )


def test_invalid_erlang_shape():

    rng = np.random.default_rng(42)

    with pytest.raises(ValueError):

        sample_distribution(
            rng,
            "erlang",
            {"shape": 2.5, "mean": 8}
        )
