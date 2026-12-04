"""
Statistical verification of the DES model
using an M/M/1 queueing system.

Compares simulation estimates with theoretical
steady-state performance measures.

All time values are expressed in milliseconds.
"""

from pathlib import Path

import numpy as np
import pandas as pd

from scipy.stats import t

from src.queueing import SingleNodeSimulation


# ==================================================
# 1. EXPERIMENTAL CONFIGURATION
# ==================================================

ARRIVAL_RATE = 0.4
SERVICE_RATE = 0.5

WARMUP_TIME = 10000.0
OBSERVATION_TIME = 200000.0

NUM_REPLICATIONS = 8
BASE_SEED = 42

CONFIDENCE_LEVEL = 0.95

NODE_CONFIG = {
    "servers": 1,
    "distribution": "exponential",
    "parameters": {
        "rate": SERVICE_RATE
    }
}

OUTPUT_DIR = (
    Path(__file__).resolve().parents[1]
    / "results"
    / "tables"
)


# ==================================================
# 2. THEORETICAL M/M/1 RESULTS
# ==================================================

def theoretical_mm1(arrival_rate, service_rate):
    """Calculate steady-state M/M/1 performance."""

    if not 0 < arrival_rate < service_rate:
        raise ValueError(
            "M/M/1 requires 0 < lambda < mu."
        )

    rho = arrival_rate / service_rate

    return {
        "utilization": rho,

        "throughput": arrival_rate * 1000,

        "average_queue_length":
            rho ** 2 / (1 - rho),

        "average_number_in_system":
            rho / (1 - rho),

        "mean_waiting_time":
            rho / (service_rate - arrival_rate),

        "mean_service_time":
            1 / service_rate,

        "mean_residence_time":
            1 / (service_rate - arrival_rate)
    }


# ==================================================
# 3. POISSON ARRIVAL GENERATION
# ==================================================

def schedule_poisson_arrivals(
    simulation,
    arrival_rate,
    end_time
):
    """Schedule arrivals from a homogeneous
    Poisson process.
    """

    rng = simulation.random_streams.arrival

    arrival_time = 0.0

    while True:

        interarrival_time = rng.exponential(
            scale=1 / arrival_rate
        )

        arrival_time += interarrival_time

        if arrival_time > end_time:
            break

        simulation.schedule_arrival(
            arrival_time
        )


# ==================================================
# 4. SINGLE REPLICATION
# ==================================================

def run_replication(seed):
    """Execute one independent M/M/1 replication."""

    simulation = SingleNodeSimulation(
        node_id=1,
        node_config=NODE_CONFIG,
        seed=seed
    )

    end_time = (
        WARMUP_TIME + OBSERVATION_TIME
    )

    # Schedule all external arrivals.
    schedule_poisson_arrivals(
        simulation=simulation,
        arrival_rate=ARRIVAL_RATE,
        end_time=end_time
    )

    # Warm-up period.
    simulation.run(until=WARMUP_TIME)

    warmup_arrivals = simulation.arrival_count

    warmup_departures = len(
        simulation.completed_packets
    )

    initial_number = (
        simulation.node.number_in_system
    )

    # Reset time-weighted statistics.
    simulation.reset_statistics()

    # Observation period.
    simulation.run(until=end_time)

    time_stats = (
        simulation.get_time_weighted_statistics()
    )

    observed_packets = [
        packet
        for packet in simulation.completed_packets
        if WARMUP_TIME < packet.departure_time <= end_time
    ]

    arrival_count = (
        simulation.arrival_count
        - warmup_arrivals
    )

    departure_count = (
        len(simulation.completed_packets)
        - warmup_departures
    )

    final_number = (
        simulation.node.number_in_system
    )

    # Verify packet conservation.
    if (
        initial_number + arrival_count
        != departure_count + final_number
    ):
        raise RuntimeError(
            "Packet conservation failed."
        )

    if len(observed_packets) != departure_count:
        raise RuntimeError(
            "Departure count mismatch."
        )

    if not observed_packets:
        raise RuntimeError(
            "No departures during observation."
        )

    # Packet-level performance metrics.
    mean_waiting_time = np.mean([
        packet.current_visit.waiting_time
        for packet in observed_packets
    ])

    mean_service_time = np.mean([
        packet.current_visit.service_time
        for packet in observed_packets
    ])

    mean_residence_time = np.mean([
        packet.current_visit.residence_time
        for packet in observed_packets
    ])

    # Throughput in packets per second.
    throughput = (
        departure_count
        / OBSERVATION_TIME
        * 1000
    )

    # Little's Law verification.
    effective_rate = (
        departure_count / OBSERVATION_TIME
    )

    little_law_l = (
        effective_rate * mean_residence_time
    )

    little_law_lq = (
        effective_rate * mean_waiting_time
    )

    return {
        "seed": seed,

        "arrivals": arrival_count,

        "departures": departure_count,

        "initial_number": initial_number,

        "final_number": final_number,

        "utilization":
            time_stats["utilization"],

        "throughput": throughput,

        "average_queue_length":
            time_stats["average_queue_length"],

        "average_number_in_system":
            time_stats["average_number_in_system"],

        "mean_waiting_time":
            mean_waiting_time,

        "mean_service_time":
            mean_service_time,

        "mean_residence_time":
            mean_residence_time,

        "little_law_l": little_law_l,

        "little_law_lq": little_law_lq
    }


# ==================================================
# 5. CONFIDENCE INTERVAL
# ==================================================

def confidence_interval(
    values,
    confidence=0.95
):
    """Calculate a Student's t confidence interval."""

    values = np.asarray(
        values,
        dtype=float
    )

    n = len(values)

    if n < 2:
        raise ValueError(
            "At least two replications are required."
        )

    mean = np.mean(values)

    std = np.std(
        values,
        ddof=1
    )

    standard_error = std / np.sqrt(n)

    alpha = 1 - confidence

    critical_value = t.ppf(
        1 - alpha / 2,
        df=n - 1
    )

    margin = (
        critical_value * standard_error
    )

    return (
        mean,
        std,
        mean - margin,
        mean + margin
    )


# ==================================================
# 6. THEORETICAL COMPARISON
# ==================================================

def compare_results(
    replication_results,
    theoretical_results
):
    """Compare simulation estimates with theory."""

    rows = []

    for metric, theory in theoretical_results.items():

        mean, std, lower, upper = (
            confidence_interval(
                replication_results[metric],
                confidence=CONFIDENCE_LEVEL
            )
        )

        relative_error = (
            abs(mean - theory)
            / abs(theory)
            * 100
        )

        rows.append({
            "metric": metric,
            "theoretical": theory,
            "simulation_mean": mean,
            "sample_std": std,
            "ci_lower": lower,
            "ci_upper": upper,
            "relative_error_pct": relative_error,
            "theory_in_ci": lower <= theory <= upper
        })

    return pd.DataFrame(rows)


# ==================================================
# 7. MAIN EXPERIMENT
# ==================================================

def main():

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    theoretical_results = theoretical_mm1(
        arrival_rate=ARRIVAL_RATE,
        service_rate=SERVICE_RATE
    )

    replication_results = []

    print("\nM/M/1 STATISTICAL VERIFICATION\n")

    for replication in range(NUM_REPLICATIONS):

        seed = BASE_SEED + replication

        print(
            f"Running replication "
            f"{replication + 1}/{NUM_REPLICATIONS} "
            f"(seed={seed})...",
            flush=True
        )

        result = run_replication(seed)

        result["replication"] = replication + 1

        replication_results.append(result)

    replication_df = pd.DataFrame(
        replication_results
    )

    comparison_df = compare_results(
        replication_results=replication_df,
        theoretical_results=theoretical_results
    )

    # Save individual replication results.
    replication_df.to_csv(
        OUTPUT_DIR / "mm1_replications.csv",
        index=False
    )

    # Save theoretical comparison.
    comparison_df.to_csv(
        OUTPUT_DIR / "mm1_verification.csv",
        index=False
    )

    print("\nTHEORETICAL COMPARISON\n")

    print(
        comparison_df.to_string(
            index=False,
            float_format=lambda x: f"{x:.4f}"
        )
    )

    # Little's Law comparison.
    observed_l = replication_df[
        "average_number_in_system"
    ].mean()

    estimated_l = replication_df[
        "little_law_l"
    ].mean()

    observed_lq = replication_df[
        "average_queue_length"
    ].mean()

    estimated_lq = replication_df[
        "little_law_lq"
    ].mean()

    print("\nLITTLE'S LAW VERIFICATION\n")

    print(f"Observed L: {observed_l:.6f}")
    print(f"Lambda * W: {estimated_l:.6f}")

    print(f"Observed Lq: {observed_lq:.6f}")
    print(f"Lambda * Wq: {estimated_lq:.6f}")

    print("\nResults saved to:")
    print(OUTPUT_DIR / "mm1_replications.csv")
    print(OUTPUT_DIR / "mm1_verification.csv")


if __name__ == "__main__":
    main()
