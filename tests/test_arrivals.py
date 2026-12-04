"""
Unit tests for NHPP arrival generation.
"""

import numpy as np
import pytest

from src.arrivals import NHPPArrivalGenerator


def create_generator(seed=42, **kwargs):

    return NHPPArrivalGenerator(
        rng=np.random.default_rng(seed),
        **kwargs
    )


# ==================================================
# 1. ARRIVAL RATE FUNCTION
# ==================================================

@pytest.mark.parametrize(
    "time, expected_rate",
    [
        (0.0, 0.3),
        (12000.0, 0.6),
        (24000.0, 0.9),
        (36000.0, 0.6),
        (48000.0, 0.0)
    ]
)
def test_arrival_rate_function(time, expected_rate):

    generator = create_generator()

    assert generator.arrival_rate(time) == pytest.approx(
        expected_rate
    )


def test_constant_arrival_rate():

    generator = create_generator(
        min_rate=0.5,
        peak_rate=0.5
    )

    for time in [0, 1000, 12000, 24000, 47999]:

        assert generator.arrival_rate(time) == pytest.approx(
            0.5
        )


# ==================================================
# 2. WARM-UP PERIOD
# ==================================================

def test_warmup_arrival_rate():

    generator = create_generator(
        warmup_time=10000.0
    )

    for time in [0, 1000, 5000, 9999]:

        assert generator.arrival_rate(time) == pytest.approx(
            0.3
        )


def test_shifted_observation_period():

    generator = create_generator(
        warmup_time=10000.0
    )

    assert generator.arrival_rate(10000) == pytest.approx(
        0.3
    )

    assert generator.arrival_rate(22000) == pytest.approx(
        0.6
    )

    assert generator.arrival_rate(34000) == pytest.approx(
        0.9
    )

    assert generator.arrival_rate(46000) == pytest.approx(
        0.6
    )

    assert generator.arrival_rate(58000) == 0.0


# ==================================================
# 3. THEORETICAL EXPECTATIONS
# ==================================================

def test_expected_arrivals_without_warmup():

    generator = create_generator()

    assert generator.expected_arrivals() == pytest.approx(
        28800.0
    )


def test_expected_arrivals_with_warmup():

    generator = create_generator(
        warmup_time=10000.0
    )

    assert generator.expected_arrivals() == pytest.approx(
        31800.0
    )


# ==================================================
# 4. GENERATED ARRIVAL TIMES
# ==================================================

def test_arrival_time_bounds():

    generator = create_generator()

    arrivals = generator.generate_arrivals()

    assert len(arrivals) > 0

    assert all(
        0 <= time < generator.end_time
        for time in arrivals
    )


def test_arrival_times_are_ordered():

    generator = create_generator()

    arrivals = generator.generate_arrivals()

    assert all(
        earlier < later
        for earlier, later in zip(
            arrivals,
            arrivals[1:]
        )
    )


def test_arrivals_with_warmup():

    generator = create_generator(
        warmup_time=10000.0
    )

    arrivals = generator.generate_arrivals()

    warmup_arrivals = [
        time
        for time in arrivals
        if time < generator.warmup_time
    ]

    observation_arrivals = [
        time
        for time in arrivals
        if generator.warmup_time <= time < generator.end_time
    ]

    assert len(warmup_arrivals) > 0

    assert len(observation_arrivals) > 0

    assert len(arrivals) == (
        len(warmup_arrivals)
        + len(observation_arrivals)
    )


# ==================================================
# 5. RANDOM NUMBER REPRODUCIBILITY
# ==================================================

def test_same_seed_reproducibility():

    generator1 = create_generator(seed=42)

    generator2 = create_generator(seed=42)

    assert (
        generator1.generate_arrivals()
        == generator2.generate_arrivals()
    )


def test_different_seeds():

    generator1 = create_generator(seed=42)

    generator2 = create_generator(seed=43)

    assert (
        generator1.generate_arrivals()
        != generator2.generate_arrivals()
    )


# ==================================================
# 6. INPUT VALIDATION
# ==================================================

@pytest.mark.parametrize(
    "kwargs",
    [
        {"min_rate": -0.1},
        {"peak_rate": 0.0},
        {"min_rate": 1.0, "peak_rate": 0.5},
        {"observation_time": 0.0},
        {"observation_time": -100.0},
        {"warmup_time": -100.0},
        {"peak_rate": float("inf")},
        {"min_rate": float("nan")}
    ]
)
def test_invalid_parameters(kwargs):

    with pytest.raises(ValueError):

        create_generator(**kwargs)


@pytest.mark.parametrize(
    "time",
    [
        -1.0,
        float("inf"),
        float("nan")
    ]
)
def test_invalid_time(time):

    generator = create_generator()

    with pytest.raises(ValueError):

        generator.arrival_rate(time)
