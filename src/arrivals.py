"""
External packet arrival generation.

A non-homogeneous Poisson process (NHPP) is
generated using the thinning algorithm.

All time values are expressed in milliseconds.
"""

import math

from src.config import (
    ARRIVAL_CONFIG,
    OBSERVATION_TIME
)


class NHPPArrivalGenerator:

    def __init__(
        self,
        rng,
        min_rate=ARRIVAL_CONFIG["min_rate"],
        peak_rate=ARRIVAL_CONFIG["peak_rate"],
        observation_time=OBSERVATION_TIME,
        warmup_time=0.0
    ):

        if (
            not math.isfinite(min_rate)
            or not math.isfinite(peak_rate)
            or min_rate < 0
            or peak_rate <= 0
            or peak_rate < min_rate
        ):
            raise ValueError("Invalid arrival rates.")

        if (
            not math.isfinite(observation_time)
            or observation_time <= 0
        ):
            raise ValueError("Invalid observation time.")

        if (
            not math.isfinite(warmup_time)
            or warmup_time < 0
        ):
            raise ValueError("Invalid warm-up time.")

        self.rng = rng

        self.min_rate = float(min_rate)
        self.peak_rate = float(peak_rate)

        self.observation_time = float(
            observation_time
        )

        self.warmup_time = float(warmup_time)

        self.end_time = (
            self.warmup_time
            + self.observation_time
        )


    # ==================================================
    # 1. ARRIVAL RATE FUNCTION
    # ==================================================

    def arrival_rate(self, time):
        """Return the arrival intensity at simulation time."""

        if not math.isfinite(time) or time < 0:
            raise ValueError("Invalid simulation time.")

        # No external arrivals after observation.
        if time >= self.end_time:
            return 0.0

        # Constant modest traffic during warm-up.
        if time < self.warmup_time:
            return self.min_rate

        # Time relative to the observation period.
        relative_time = time - self.warmup_time

        return (
            self.min_rate
            + (self.peak_rate - self.min_rate)
            * math.sin(
                math.pi
                * relative_time
                / self.observation_time
            ) ** 2
        )


    # ==================================================
    # 2. NHPP GENERATION
    # ==================================================

    def generate_arrivals(self):
        """Generate arrival times using thinning."""

        arrival_times = []

        current_time = 0.0

        while True:

            # Generate a candidate arrival from
            # a homogeneous Poisson process.
            interarrival_time = self.rng.exponential(
                scale=1.0 / self.peak_rate
            )

            current_time += interarrival_time

            if current_time >= self.end_time:
                break

            # Calculate acceptance probability.
            acceptance_probability = (
                self.arrival_rate(current_time)
                / self.peak_rate
            )

            # Accept or reject the candidate.
            if self.rng.random() < acceptance_probability:

                arrival_times.append(current_time)

        return arrival_times


    # ==================================================
    # 3. THEORETICAL EXPECTATIONS
    # ==================================================

    def expected_arrivals(self):
        """Return the theoretical expected arrival count."""

        warmup_arrivals = (
            self.min_rate
            * self.warmup_time
        )

        average_rate = (
            self.min_rate
            + self.peak_rate
        ) / 2.0

        observation_arrivals = (
            average_rate
            * self.observation_time
        )

        return (
            warmup_arrivals
            + observation_arrivals
        )
