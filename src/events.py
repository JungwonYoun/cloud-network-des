"""
Event definitions and Future Event List (FEL)
for the discrete-event simulation.
"""

import heapq
import math

from dataclasses import dataclass, field
from enum import Enum
from itertools import count


# ==================================================
# 1. EVENT TYPES
# ==================================================

class EventType(Enum):
    ARRIVAL = "arrival"
    SERVICE_COMPLETION = "service_completion"


# ==================================================
# 2. EVENT PRIORITIES
# ==================================================

EVENT_PRIORITY = {
    EventType.SERVICE_COMPLETION: 0,
    EventType.ARRIVAL: 1
}


# ==================================================
# 3. EVENT OBJECT
# ==================================================

@dataclass(order=True, frozen=True)
class Event:

    time: float
    priority: int
    sequence: int

    event_type: EventType = field(compare=False)
    node_id: int = field(compare=False)
    packet_id: int = field(compare=False)
    server_id: int | None = field(
        default=None,
        compare=False
    )


# ==================================================
# 4. FUTURE EVENT LIST
# ==================================================

class FutureEventList:

    def __init__(self):
        self._heap = []
        self._sequence = count()

    def schedule(
        self,
        time,
        event_type,
        node_id,
        packet_id,
        server_id=None
    ):
        """Create and schedule a new event."""

        if not math.isfinite(time) or time < 0:
            raise ValueError(
                "Event time must be finite and non-negative."
            )

        event = Event(
            time=time,
            priority=EVENT_PRIORITY[event_type],
            sequence=next(self._sequence),
            event_type=event_type,
            node_id=node_id,
            packet_id=packet_id,
            server_id=server_id
        )

        heapq.heappush(self._heap, event)

        return event

    def pop(self):
        """Remove and return the earliest event."""

        return heapq.heappop(self._heap)

    def peek(self):
        """Return the earliest event without removing it."""

        if self.is_empty():
            return None

        return self._heap[0]

    def is_empty(self):
        """Check whether the event list is empty."""

        return len(self._heap) == 0

    def __len__(self):
        """Return the number of scheduled events."""

        return len(self._heap)
