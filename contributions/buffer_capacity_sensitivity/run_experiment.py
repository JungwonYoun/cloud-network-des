"""Compare the two supported interpretations of Node 3's K=15 capacity.

Run from the repository root:
    python -m contributions.buffer_capacity_sensitivity.run_experiment

The assignment's baseline is total_system. waiting_buffer is included as a
sensitivity scenario, not as a replacement for the specified baseline.
"""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

import pandas as pd

# Permit direct execution as well as `python -m ...` from repository root.
REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
if str(REPOSITORY_ROOT) not in sys.path:
    sys.path.insert(0, str(REPOSITORY_ROOT))

from src.config import (  # noqa: E402
    ARRIVAL_CONFIG,
    NUM_REPLICATIONS,
    OBSERVATION_TIME,
    WARMUP_TIME,
    CONFIDENCE_LEVEL,
)
from src.network import NetworkSimulation  # noqa: E402

OUTPUT_DIR = REPOSITORY_ROOT / "contributions" / "buffer_capacity_sensitivity" / "results"
SCENARIOS = ("total_system", "waiting_buffer")
BASE_SEED = 72000


def run_one(mode: str, replication: int, seed: int,
            warmup_time: float, observation_time: float) -> dict:
    """Run one replication and return network and Node 2/3 metrics."""
    simulation = NetworkSimulation(
        seed=seed,
        use_crn=True,
        enable_finite_buffer=True,
        buffer_capacity_mode=mode,
    )

    arrivals = simulation.schedule_nhpp_arrivals(
        warmup_time=warmup_time,
        observation_time=observation_time,
        min_rate=ARRIVAL_CONFIG["min_rate"],
        peak_rate=ARRIVAL_CONFIG["peak_rate"],
    )

    snapshot = simulation.run_observation(
        warmup_time=warmup_time,
        observation_time=observation_time,
        drain=True,
    )

    network = simulation.get_network_performance_metrics()
    nodes = simulation.get_all_node_performance_metrics()

    if not network["packet_conservation_passed"]:
        raise RuntimeError(f"Packet conservation failed: {mode}, replication {replication}")
    if simulation.number_in_system != 0:
        raise RuntimeError(f"Drainage failed: {mode}, replication {replication}")
    if network["incomplete_observation_packets"] != 0:
        raise RuntimeError(f"Incomplete latency cohort: {mode}, replication {replication}")
    if snapshot["duration"] != observation_time:
        raise RuntimeError("Observation duration does not match requested duration")

    node2 = nodes[2]
    node3 = nodes[3]
    return {
        "scenario": mode,
        "replication": replication,
        "seed": seed,
        "node3_servers": simulation.nodes[3].num_servers,
        "node3_waiting_capacity": simulation.nodes[3].queue_capacity,
        "node3_total_capacity": (
            simulation.nodes[3].num_servers + simulation.nodes[3].queue_capacity
        ),
        "scheduled_arrivals": len(arrivals),
        "observation_arrivals": network["observation_arrivals"],
        "throughput_packets_per_second": network["throughput_packets_per_second"],
        "mean_latency_ms": network["mean_latency_ms"],
        "p99_latency_ms": network["p99_latency_ms"],
        "node3_blocking_probability": network["blocking_probability_node3"],
        "node2_mean_blocking_time_ms": node2["mean_blocking_time_ms"],
        "node2_average_queue_length": node2["average_queue_length"],
        "node3_average_queue_length": node3["average_queue_length"],
        "node3_utilization": node3["utilization"],
        "packet_conservation_passed": network["packet_conservation_passed"],
        "complete_drainage_passed": simulation.number_in_system == 0,
    }


def run_study(replications: int, warmup_time: float,
              observation_time: float, output_dir: Path = OUTPUT_DIR) -> pd.DataFrame:
    """Run paired replications with the same seed in each scenario."""
    if replications < 2:
        raise ValueError("Use at least two replications for statistical comparison.")

    records = []
    for replication in range(1, replications + 1):
        seed = BASE_SEED + replication - 1
        for mode in SCENARIOS:
            print(f"Running {mode}, replication {replication}/{replications}, seed={seed}")
            records.append(run_one(mode, replication, seed, warmup_time, observation_time))

    results = pd.DataFrame(records)
    output_dir.mkdir(parents=True, exist_ok=True)
    path = output_dir / "buffer_capacity_replications.csv"
    results.to_csv(path, index=False)
    print(f"\nSaved replication results: {path}")
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--replications", type=int, default=NUM_REPLICATIONS)
    parser.add_argument("--warmup", type=float, default=WARMUP_TIME)
    parser.add_argument("--observation", type=float, default=OBSERVATION_TIME)
    args = parser.parse_args()
    run_study(args.replications, args.warmup, args.observation)


if __name__ == "__main__":
    main()
