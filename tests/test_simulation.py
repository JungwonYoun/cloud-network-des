"""
Unit tests for the core simulation engine.
"""

import pytest

from src.events import EventType
from src.simulation import SimulationEngine


def test_initial_state():

    engine = SimulationEngine()

    assert engine.clock == 0.0
    assert engine.fel.is_empty()
    assert engine.processed_events == 0


def test_clock_advancement():

    engine = SimulationEngine()

    engine.register_handler(
        EventType.ARRIVAL,
        lambda event: None
    )

    engine.schedule_event(
        5.0, EventType.ARRIVAL, 1, 1
    )

    engine.process_next_event()

    assert engine.clock == 5.0
    assert engine.processed_events == 1


def test_chronological_processing():

    engine = SimulationEngine()
    processed_times = []

    engine.register_handler(
        EventType.ARRIVAL,
        lambda event: processed_times.append(event.time)
    )

    for time in [9.0, 2.0, 5.0]:

        engine.schedule_event(
            time, EventType.ARRIVAL, 1, 1
        )

    engine.run()

    assert processed_times == [2.0, 5.0, 9.0]
    assert engine.clock == 9.0
    assert engine.processed_events == 3


def test_schedule_event_in_past():

    engine = SimulationEngine()

    engine.run(until=10.0)

    with pytest.raises(ValueError):

        engine.schedule_event(
            5.0, EventType.ARRIVAL, 1, 1
        )


def test_schedule_event_at_current_time():

    engine = SimulationEngine()

    engine.run(until=10.0)

    engine.schedule_event(
        10.0, EventType.ARRIVAL, 1, 1
    )

    assert engine.fel.peek().time == 10.0


def test_run_until():

    engine = SimulationEngine()

    engine.register_handler(
        EventType.ARRIVAL,
        lambda event: None
    )

    for time in [5.0, 10.0, 15.0]:

        engine.schedule_event(
            time, EventType.ARRIVAL, 1, 1
        )

    engine.run(until=10.0)

    assert engine.clock == 10.0
    assert engine.processed_events == 2
    assert len(engine.fel) == 1
    assert engine.fel.peek().time == 15.0


def test_resume_simulation():

    engine = SimulationEngine()

    engine.register_handler(
        EventType.ARRIVAL,
        lambda event: None
    )

    engine.schedule_event(
        5.0, EventType.ARRIVAL, 1, 1
    )

    engine.schedule_event(
        15.0, EventType.ARRIVAL, 1, 2
    )

    engine.run(until=10.0)
    engine.run()

    assert engine.clock == 15.0
    assert engine.processed_events == 2
    assert engine.fel.is_empty()


def test_dynamic_event_scheduling():

    engine = SimulationEngine()
    processed_events = []

    def handle_arrival(event):

        processed_events.append(event.event_type)

        engine.schedule_event(
            time=engine.clock + 4.0,
            event_type=EventType.SERVICE_COMPLETION,
            node_id=event.node_id,
            packet_id=event.packet_id,
            server_id=0
        )

    def handle_completion(event):

        processed_events.append(event.event_type)

    engine.register_handler(
        EventType.ARRIVAL,
        handle_arrival
    )

    engine.register_handler(
        EventType.SERVICE_COMPLETION,
        handle_completion
    )

    engine.schedule_event(
        2.0, EventType.ARRIVAL, 1, 1
    )

    engine.run()

    assert engine.clock == 6.0

    assert processed_events == [
        EventType.ARRIVAL,
        EventType.SERVICE_COMPLETION
    ]

    assert engine.processed_events == 2
    assert engine.fel.is_empty()


def test_missing_event_handler():

    engine = SimulationEngine()

    engine.schedule_event(
        5.0, EventType.ARRIVAL, 1, 1
    )

    with pytest.raises(RuntimeError):
        engine.run()

    assert engine.clock == 0.0
    assert len(engine.fel) == 1


def test_invalid_end_time():

    engine = SimulationEngine()

    engine.run(until=10.0)

    for invalid_time in [5.0, float("inf"), float("nan")]:

        with pytest.raises(ValueError):
            engine.run(until=invalid_time)


def test_empty_simulation():

    engine = SimulationEngine()

    engine.run()

    assert engine.clock == 0.0
    assert engine.processed_events == 0
    assert engine.process_next_event() is None