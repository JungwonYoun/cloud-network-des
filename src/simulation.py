"""
Core discrete-event simulation engine.

Manages the simulation clock, event scheduling,
event processing, and execution boundaries.

All time values are expressed in milliseconds.
"""

import math

from src.events import EventType, FutureEventList


class SimulationEngine:

    def __init__(self):
        """Initialize the simulation engine."""

        self.clock = 0.0
        self.fel = FutureEventList()

        self.processed_events = 0
        self.event_handlers = {}


    # ==================================================
    # 1. EVENT HANDLER REGISTRATION
    # ==================================================

    def register_handler(self, event_type, handler):
        """Register a function for an event type."""

        if not isinstance(event_type, EventType):
            raise ValueError("Invalid event type.")

        if not callable(handler):
            raise TypeError("Handler must be callable.")

        self.event_handlers[event_type] = handler


    # ==================================================
    # 2. EVENT SCHEDULING
    # ==================================================

    def schedule_event(
        self,
        time,
        event_type,
        node_id,
        packet_id,
        server_id=None
    ):
        """Schedule an event at an absolute simulation time."""

        if time < self.clock:
            raise ValueError(
                "Cannot schedule an event in the past."
            )

        return self.fel.schedule(
            time=time,
            event_type=event_type,
            node_id=node_id,
            packet_id=packet_id,
            server_id=server_id
        )


    # ==================================================
    # 3. EVENT PROCESSING
    # ==================================================

    def process_next_event(self):
        """Process the earliest scheduled event."""

        event = self.fel.peek()

        if event is None:
            return None

        if event.time < self.clock:
            raise RuntimeError(
                "Simulation clock cannot move backward."
            )

        handler = self.event_handlers.get(
            event.event_type
        )

        if handler is None:
            raise RuntimeError(
                f"No handler registered for {event.event_type}"
            )

        # Remove the event from the FEL.
        self.fel.pop()

        # Advance the simulation clock.
        self.clock = event.time

        # Execute the corresponding event handler.
        handler(event)

        self.processed_events += 1

        return event


    # ==================================================
    # 4. SIMULATION LOOP
    # ==================================================

    def run(self, until=None):
        """
        Run the simulation until the specified time
        or until the Future Event List becomes empty.

        Events occurring exactly at 'until' are included.
        Events occurring after 'until' remain in the FEL.
        """

        if until is not None:

            if not math.isfinite(until):
                raise ValueError(
                    "End time must be finite."
                )

            if until < self.clock:
                raise ValueError(
                    "End time cannot precede the current clock."
                )

        while not self.fel.is_empty():

            next_event = self.fel.peek()

            if until is not None and next_event.time > until:
                break

            self.process_next_event()

        if until is not None:
            self.clock = until
