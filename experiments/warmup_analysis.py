"""Collect pilot simulation data for warm-up analysis."""

from pathlib import Path

import numpy as np
import pandas as pd

from src.network import NetworkSimulation
from src.resources import create_resource_configuration


# Pilot experiment settings
NUM_REPLICATIONS = 20
PILOT_DURATION = 20000.0
SAMPLING_INTERVAL = 100.0
ARRIVAL_RATE = 0.3
BASE_SEED = 1000

OUTPUT_DIR = Path("results/tables")


def collect_network_state(simulation, replication, seed, time):

    record = {
        "replication": replication,
        "seed": seed,
        "time_ms": time,
        "network_population": simulation.number_in_system
    }

    for node_id, node in simulation.nodes.items():

        prefix = f"node_{node_id}"

        record[f"{prefix}_population"] = (
            node.number_in_system
        )

        record[f"{prefix}_queue_length"] = (
            node.queue_length
        )

        record[f"{prefix}_busy_servers"] = (
            node.busy_servers
        )

        record[f"{prefix}_blocked_servers"] = (
            node.blocked_servers
        )

    return record


def run_pilot_replication(replication, seed):

    simulation = NetworkSimulation(
        node_config=create_resource_configuration(),
        seed=seed,
        use_crn=True,
        enable_finite_buffer=True
    )

    # Constant-rate arrivals throughout the pilot
    arrivals = simulation.schedule_nhpp_arrivals(
        min_rate=ARRIVAL_RATE,
        peak_rate=ARRIVAL_RATE,
        warmup_time=0.0,
        observation_time=PILOT_DURATION
    )

    sampling_times = np.arange(
        0.0,
        PILOT_DURATION + SAMPLING_INTERVAL,
        SAMPLING_INTERVAL
    )

    records = []

    for time in sampling_times:

        simulation.run(until=float(time))

        record = collect_network_state(
            simulation,
            replication,
            seed,
            float(time)
        )

        records.append(record)

    print(
        f"Replication {replication:02d} | "
        f"Seed: {seed} | "
        f"Arrivals: {len(arrivals)} | "
        f"Samples: {len(records)}"
    )

    return records


def main():

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    all_records = []

    print("WARM-UP PILOT EXPERIMENT\n")

    for replication in range(1, NUM_REPLICATIONS + 1):

        seed = BASE_SEED + replication - 1

        records = run_pilot_replication(
            replication,
            seed
        )

        all_records.extend(records)

    results = pd.DataFrame(all_records)

    expected_samples = (
        int(PILOT_DURATION / SAMPLING_INTERVAL) + 1
    )

    # Verify data collection
    assert len(results) == (
        NUM_REPLICATIONS * expected_samples
    )

    assert results["replication"].nunique() == (
        NUM_REPLICATIONS
    )

    assert not results.isna().any().any()

    initial_states = results[
        results["time_ms"] == 0
    ]

    assert (
        initial_states["network_population"] == 0
    ).all()

    population_columns = [
        f"node_{node_id}_population"
        for node_id in range(1, 8)
    ]

    assert (
        results[population_columns].sum(axis=1)
        == results["network_population"]
    ).all()

    metric_columns = [
        column for column in results.columns
        if column not in (
            "replication",
            "seed",
            "time_ms"
        )
    ]

    assert (results[metric_columns] >= 0).all().all()

    output_path = OUTPUT_DIR / "warmup_pilot_samples.csv"

    results.to_csv(output_path, index=False)

    print("\nDATA COLLECTION SUMMARY\n")

    print("Replications:", NUM_REPLICATIONS)
    print("Samples per replication:", expected_samples)
    print("Total samples:", len(results))
    print("Missing values:", results.isna().sum().sum())
    print("Output:", output_path)

    print("\nAll warm-up data collection checks passed.")


if __name__ == "__main__":
    main()
