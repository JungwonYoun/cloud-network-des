"""
Verification tests for time-weighted statistics.
"""

import pytest

from src.metrics import TimeWeightedStatistics


# ==================================================
# 1. INITIAL STATE
# ==================================================

def test_initial_state():

    metrics = TimeWeightedStatistics()

    assert metrics.start_time == 0.0
    assert metrics.last_time == 0.0

    assert metrics.queue_area == 0.0
    assert metrics.system_area == 0.0
    assert metrics.busy_area == 0.0
    assert metrics.blocked_area == 0.0


# ==================================================
# 2. SINGLE INTERVAL
# ==================================================

def test_single_interval():

    metrics = TimeWeightedStatistics()

    metrics.update(
        current_time=5.0,
        queue_length=2,
        number_in_system=3,
        busy_servers=1
    )

    assert metrics.queue_area == 10.0
    assert metrics.system_area == 15.0
    assert metrics.busy_area == 5.0


# ==================================================
# 3. TIME-WEIGHTED QUEUE LENGTH
# ==================================================

def test_time_weighted_queue_length():

    metrics = TimeWeightedStatistics()

    metrics.update(2.0, 1, 2, 1)

    metrics.update(8.0, 3, 4, 1)

    metrics.update(10.0, 2, 3, 1)

    stats = metrics.get_statistics(
        num_servers=1
    )

    assert metrics.queue_area == 24.0

    assert stats["average_queue_length"] == (
        pytest.approx(2.4)
    )

    assert stats["average_number_in_system"] == (
        pytest.approx(3.4)
    )


# ==================================================
# 4. SERVER UTILIZATION
# ==================================================

def test_server_utilization():

    metrics = TimeWeightedStatistics()

    metrics.update(2.0, 0, 1, 1)

    metrics.update(3.0, 0, 0, 0)

    metrics.update(7.0, 0, 1, 1)

    metrics.update(8.0, 0, 0, 0)

    metrics.update(10.0, 0, 1, 1)

    stats = metrics.get_statistics(
        num_servers=1
    )

    assert metrics.busy_area == 8.0

    assert stats["utilization"] == (
        pytest.approx(0.8)
    )


# ==================================================
# 5. MULTIPLE SERVERS
# ==================================================

def test_multiple_server_utilization():

    metrics = TimeWeightedStatistics()

    metrics.update(4.0, 0, 3, 3)

    metrics.update(10.0, 0, 1, 1)

    stats = metrics.get_statistics(
        num_servers=3
    )

    assert metrics.busy_area == 18.0

    assert stats["utilization"] == (
        pytest.approx(0.6)
    )


# ==================================================
# 6. BLOCKING FRACTION AND OCCUPANCY
# ==================================================

def test_blocking_and_occupancy():

    metrics = TimeWeightedStatistics()

    metrics.update(
        current_time=6.0,
        queue_length=0,
        number_in_system=1,
        busy_servers=1,
        blocked_servers=0
    )

    metrics.update(
        current_time=8.0,
        queue_length=0,
        number_in_system=1,
        busy_servers=0,
        blocked_servers=1
    )

    metrics.update(
        current_time=10.0,
        queue_length=0,
        number_in_system=0,
        busy_servers=0,
        blocked_servers=0
    )

    stats = metrics.get_statistics(
        num_servers=1
    )

    assert stats["utilization"] == (
        pytest.approx(0.6)
    )

    assert stats["blocking_fraction"] == (
        pytest.approx(0.2)
    )

    assert stats["server_occupancy"] == (
        pytest.approx(0.8)
    )


# ==================================================
# 7. RESET AFTER WARM-UP
# ==================================================

def test_reset_statistics():

    metrics = TimeWeightedStatistics()

    metrics.update(10.0, 5, 6, 1)

    metrics.reset(10.0)

    assert metrics.start_time == 10.0
    assert metrics.last_time == 10.0

    assert metrics.queue_area == 0.0
    assert metrics.system_area == 0.0
    assert metrics.busy_area == 0.0
    assert metrics.blocked_area == 0.0

    metrics.update(20.0, 2, 3, 1)

    stats = metrics.get_statistics(
        num_servers=1
    )

    assert stats["observation_time"] == 10.0

    assert stats["average_queue_length"] == 2.0


# ==================================================
# 8. SIMULTANEOUS EVENTS
# ==================================================

def test_zero_duration_update():

    metrics = TimeWeightedStatistics()

    metrics.update(5.0, 2, 3, 1)

    metrics.update(5.0, 10, 11, 1)

    assert metrics.queue_area == 10.0
    assert metrics.system_area == 15.0
    assert metrics.busy_area == 5.0


# ==================================================
# 9. INVALID TIME
# ==================================================

def test_backward_time():

    metrics = TimeWeightedStatistics()

    metrics.update(5.0, 1, 2, 1)

    with pytest.raises(ValueError):

        metrics.update(4.0, 1, 2, 1)


# ==================================================
# 10. ZERO OBSERVATION TIME
# ==================================================

def test_zero_observation_time():

    metrics = TimeWeightedStatistics()

    stats = metrics.get_statistics(
        num_servers=1
    )

    assert stats["observation_time"] == 0.0
    assert stats["average_queue_length"] is None
    assert stats["utilization"] is None


# ==================================================
# 11. INVALID NUMBER OF SERVERS
# ==================================================

def test_invalid_server_count():

    metrics = TimeWeightedStatistics()

    with pytest.raises(ValueError):

        metrics.get_statistics(
            num_servers=0
        )


# ==================================================
# 12. INVALID RESET TIME
# ==================================================

def test_backward_reset():

    metrics = TimeWeightedStatistics()

    metrics.update(5.0, 1, 2, 1)

    with pytest.raises(ValueError):

        metrics.reset(4.0)
