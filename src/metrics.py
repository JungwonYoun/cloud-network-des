"""
Time-weighted statistics for discrete-event simulation.

All time values are expressed in milliseconds.
"""


class TimeWeightedStatistics:

    def __init__(self, start_time=0.0):

        self.start_time = float(start_time)

        self.last_time = float(start_time)

        self.queue_area = 0.0

        self.system_area = 0.0

        self.busy_area = 0.0

        self.blocked_area = 0.0


    # ==================================================
    # 1. UPDATE TIME-WEIGHTED AREAS
    # ==================================================

    def update(
        self,
        current_time,
        queue_length,
        number_in_system,
        busy_servers,
        blocked_servers=0
    ):
        """Accumulate areas using the previous state."""

        if current_time < self.last_time:

            raise ValueError(
                "Simulation time cannot move backward."
            )

        duration = current_time - self.last_time

        self.queue_area += (
            queue_length * duration
        )

        self.system_area += (
            number_in_system * duration
        )

        self.busy_area += (
            busy_servers * duration
        )

        self.blocked_area += (
            blocked_servers * duration
        )

        self.last_time = current_time


    # ==================================================
    # 2. RESET STATISTICS
    # ==================================================

    def reset(self, current_time):
        """Reset accumulated statistics at a given time."""

        if current_time < self.last_time:

            raise ValueError(
                "Reset time cannot move backward."
            )

        self.start_time = current_time

        self.last_time = current_time

        self.queue_area = 0.0

        self.system_area = 0.0

        self.busy_area = 0.0

        self.blocked_area = 0.0


    # ==================================================
    # 3. CALCULATE PERFORMANCE METRICS
    # ==================================================

    def get_statistics(self, num_servers):
        """Calculate time-weighted performance metrics."""

        if num_servers <= 0:

            raise ValueError(
                "Number of servers must be positive."
            )

        duration = self.last_time - self.start_time

        if duration <= 0:

            return {
                "observation_time": duration,
                "average_queue_length": None,
                "average_number_in_system": None,
                "utilization": None,
                "blocking_fraction": None,
                "server_occupancy": None
            }

        total_server_time = (
            num_servers * duration
        )

        return {
            "observation_time": duration,

            "average_queue_length":
                self.queue_area / duration,

            "average_number_in_system":
                self.system_area / duration,

            "utilization":
                self.busy_area / total_server_time,

            "blocking_fraction":
                self.blocked_area / total_server_time,

            "server_occupancy":
                (self.busy_area + self.blocked_area)
                / total_server_time
        }
