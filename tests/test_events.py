"""
Unit tests for Event and Future Event List.
"""

import pytest

from src.events import EventType, FutureEventList


def test_empty_fel():
    fel = FutureEventList()

    assert fel.is_empty()
    assert len(fel) == 0
    assert fel.peek() is None


def test_chronological_order():
    fel = FutureEventList()

    fel.schedule(9.0, EventType.ARRIVAL, 1, 1)
    fel.schedule(4.5, EventType.SERVICE_COMPLETION, 2, 2, 0)
    fel.schedule(7.0, EventType.ARRIVAL, 1, 3)

    assert fel.pop().time == 4.5
    assert fel.pop().time == 7.0
    assert fel.pop().time == 9.0
    assert fel.is_empty()


def test_event_priority():
    fel = FutureEventList()

    fel.schedule(10.0, EventType.ARRIVAL, 1, 1)

    fel.schedule(
        10.0,
        EventType.SERVICE_COMPLETION,
        1,
        2,
        0
    )

    assert (
        fel.pop().event_type
        == EventType.SERVICE_COMPLETION
    )

    assert fel.pop().event_type == EventType.ARRIVAL


def test_sequence_order():
    fel = FutureEventList()

    fel.schedule(5.0, EventType.ARRIVAL, 1, 101)
    fel.schedule(5.0, EventType.ARRIVAL, 1, 102)
    fel.schedule(5.0, EventType.ARRIVAL, 1, 103)

    assert fel.pop().packet_id == 101
    assert fel.pop().packet_id == 102
    assert fel.pop().packet_id == 103


def test_peek():
    fel = FutureEventList()

    fel.schedule(5.0, EventType.ARRIVAL, 1, 1)

    assert fel.peek().time == 5.0
    assert len(fel) == 1


def test_invalid_event_time():
    fel = FutureEventList()

    for invalid_time in [-1.0, float("inf"), float("nan")]:
        with pytest.raises(ValueError):
            fel.schedule(
                invalid_time,
                EventType.ARRIVAL,
                1,
                1
            )


def test_pop_empty_fel():
    fel = FutureEventList()

    with pytest.raises(IndexError):
        fel.pop()
