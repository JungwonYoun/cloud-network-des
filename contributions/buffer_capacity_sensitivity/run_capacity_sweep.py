"""Run an isolated Node 3 finite-buffer capacity sweep.

Run from the repository root:
    python -m contributions.buffer_capacity_sensitivity.run_capacity_sweep
"""
from __future__ import annotations
import argparse
from copy import deepcopy
from pathlib import Path
import sys
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.config import NODE_CONFIG, WARMUP_TIME, OBSERVATION_TIME, NUM_REPLICATIONS, ARRIVAL_CONFIG
from src.network import NetworkSimulation

OUT = Path(__file__).resolve().parent / "results"
CAPACITY_LEVELS = (4, 6, 8, 11, 15, 20, 25)  # K counts service + waiting in this study
TRAFFIC = {
    "nominal": {"min_rate": ARRIVAL_CONFIG["min_rate"], "peak_rate": ARRIVAL_CONFIG["peak_rate"]},
    "stress": {"min_rate": 0.3, "peak_rate": 1.2},
}
BASE_SEED = 83000


def run_case(capacity_k: int, traffic_name: str, replication: int,
             seed: int, warmup: float, observation: float) -> dict:
    if capacity_k < NODE_CONFIG[3]["servers"]:
        raise ValueError("Total Node 3 capacity K cannot be smaller than its server count.")

    config = deepcopy(NODE_CONFIG)
    config[3]["capacity"] = capacity_k
    rates = TRAFFIC[traffic_name]

    sim = NetworkSimulation(
        node_config=config,
        seed=seed,
        use_crn=True,
        enable_finite_buffer=True,
        buffer_capacity_mode="total_system",
    )
    arrivals = sim.schedule_nhpp_arrivals(
        warmup_time=warmup,
        observation_time=observation,
        min_rate=rates["min_rate"],
        peak_rate=rates["peak_rate"],
    )
    snapshot = sim.run_observation(
        warmup_time=warmup,
        observation_time=observation,
        drain=True,
    )
    net = sim.get_network_performance_metrics()
    node = sim.get_all_node_performance_metrics()

    if not net["packet_conservation_passed"] or sim.number_in_system != 0:
        raise RuntimeError(f"Simulation verification failed: K={capacity_k}, {traffic_name}, rep={replication}")
    if net["incomplete_observation_packets"] != 0:
        raise RuntimeError("Observation latency cohort is incomplete.")

    return {
        "traffic_scenario": traffic_name,
        "capacity_mode": "total_system",
        "capacity_k": capacity_k,
        "node3_waiting_capacity": sim.nodes[3].queue_capacity,
        "replication": replication,
        "seed": seed,
        "min_rate": rates["min_rate"],
        "peak_rate": rates["peak_rate"],
        "observation_arrivals": net["observation_arrivals"],
        "throughput_packets_per_second": net["throughput_packets_per_second"],
        "mean_latency_ms": net["mean_latency_ms"],
        "p99_latency_ms": net["p99_latency_ms"],
        "node3_blocking_probability": net["blocking_probability_node3"],
        "node3_average_queue_length": node[3]["average_queue_length"],
        "node3_utilization": node[3]["utilization"],
        "node2_average_queue_length": node[2]["average_queue_length"],
        "node2_mean_blocking_time_ms": node[2]["mean_blocking_time_ms"],
        "packet_conservation_passed": net["packet_conservation_passed"],
        "drainage_passed": sim.number_in_system == 0,
        "observation_duration_ms": snapshot["duration"],
        "scheduled_arrivals": len(arrivals),
    }


def run_sweep(replications: int = NUM_REPLICATIONS,
              capacities: tuple[int, ...] = CAPACITY_LEVELS,
              warmup: float = WARMUP_TIME,
              observation: float = OBSERVATION_TIME) -> pd.DataFrame:
    if replications < 2:
        raise ValueError("At least two replications are required.")
    rows = []
    for traffic_name in TRAFFIC:
        for rep in range(1, replications + 1):
            seed = BASE_SEED + rep - 1
            for k in capacities:
                print(f"{traffic_name}: K={k}, replication {rep}/{replications}, seed={seed}")
                rows.append(run_case(k, traffic_name, rep, seed, warmup, observation))
    frame = pd.DataFrame(rows)
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "buffer_capacity_sweep_replications.csv"
    frame.to_csv(path, index=False)
    print(f"Saved: {path}")
    return frame


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--replications", type=int, default=NUM_REPLICATIONS)
    parser.add_argument("--warmup", type=float, default=WARMUP_TIME)
    parser.add_argument("--observation", type=float, default=OBSERVATION_TIME)
    parser.add_argument("--capacities", type=int, nargs="+", default=list(CAPACITY_LEVELS))
    args = parser.parse_args()
    run_sweep(args.replications, tuple(args.capacities), args.warmup, args.observation)
