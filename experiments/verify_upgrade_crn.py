"""Verify CRN synchronization across resource configurations."""

from pathlib import Path

import numpy as np
import pandas as pd

from src.config import (
    WARMUP_TIME,
    OBSERVATION_TIME,
    ARRIVAL_CONFIG,
    NUM_REPLICATIONS
)

from src.network import NetworkSimulation
from src.resources import create_resource_configuration

from experiments.replication_runner import EXPERIMENT_BASE_SEED
from experiments.run_upgrades import UPGRADE_CONFIGURATIONS


TABLE_DIR = Path("results/tables")

CONFIGURATIONS = {
    "baseline": {},
    **UPGRADE_CONFIGURATIONS
}


def verify_saved_results():
    """Verify replication pairing in the saved experiment tables."""

    baseline = pd.read_csv(
        TABLE_DIR / "baseline_network.csv"
    )

    upgrades = pd.read_csv(
        TABLE_DIR / "upgrades_network.csv"
    )

    data = pd.concat(
        [baseline, upgrades],
        ignore_index=True
    )

    assert len(data) == 5 * NUM_REPLICATIONS

    assert not data.duplicated(
        ["scenario", "seed"]
    ).any()

    assert data["crn_enabled"].all()

    assert set(data["scenario"]) == set(CONFIGURATIONS)

    expected_seeds = set(
        range(
            EXPERIMENT_BASE_SEED,
            EXPERIMENT_BASE_SEED + NUM_REPLICATIONS
        )
    )

    for scenario, group in data.groupby("scenario"):
        assert set(group["seed"]) == expected_seeds
        assert len(group) == NUM_REPLICATIONS

    assert (
        data["seed"]
        == EXPERIMENT_BASE_SEED + data["replication"] - 1
    ).all()

    for column in [
        "min_rate",
        "peak_rate",
        "warmup_time_ms",
        "observation_time_ms"
    ]:
        assert data[column].nunique() == 1

    arrivals = data.pivot(
        index="seed",
        columns="scenario",
        values="observation_arrivals"
    )

    assert not arrivals.isna().any().any()
    assert (arrivals.nunique(axis=1) == 1).all()

    print("\nSAVED EXPERIMENT PAIRING\n")
    print(arrivals.to_string())

    print("\nSeed pairing: PASS")
    print("Experiment settings: PASS")
    print("Observation arrival counts: PASS")

    return arrivals


def run_configuration(name, allocation, seed):
    """Run a configuration for packet-level verification."""

    simulation = NetworkSimulation(
        node_config=create_resource_configuration(allocation),
        seed=seed,
        use_crn=True,
        enable_finite_buffer=True
    )

    arrivals = simulation.schedule_nhpp_arrivals(
        min_rate=ARRIVAL_CONFIG["min_rate"],
        peak_rate=ARRIVAL_CONFIG["peak_rate"],
        warmup_time=WARMUP_TIME,
        observation_time=OBSERVATION_TIME
    )

    simulation.run_observation(
        warmup_time=WARMUP_TIME,
        observation_time=OBSERVATION_TIME,
        drain=True
    )

    assert simulation.number_in_system == 0

    assert len(simulation.completed_packets) == len(arrivals)

    print(
        f"{name}: {len(arrivals)} packets completed"
    )

    return simulation, np.asarray(arrivals)


def compare_packets(reference, candidate, scenario, seed):
    """Compare exogenous packet characteristics."""

    assert set(reference.packets) == set(candidate.packets)

    matched_packets = 0
    matched_paths = 0
    matched_service_times = 0
    different_latencies = 0

    max_service_difference = 0.0

    for packet_id, reference_packet in reference.packets.items():

        candidate_packet = candidate.packets[packet_id]

        assert (
            reference_packet.arrival_time
            == candidate_packet.arrival_time
        )

        reference_path = [
            visit.node_id
            for visit in reference_packet.visits
        ]

        candidate_path = [
            visit.node_id
            for visit in candidate_packet.visits
        ]

        assert reference_path == candidate_path

        matched_packets += 1
        matched_paths += 1

        for ref_visit, candidate_visit in zip(
            reference_packet.visits,
            candidate_packet.visits
        ):

            ref_service = ref_visit.service_time
            candidate_service = candidate_visit.service_time

            assert ref_service is not None
            assert candidate_service is not None

            difference = abs(
                ref_service - candidate_service
            )

            max_service_difference = max(
                max_service_difference,
                difference
            )

            assert np.isclose(
                ref_service,
                candidate_service,
                rtol=0,
                atol=1e-8
            )

            matched_service_times += 1

        if not np.isclose(
            reference_packet.latency,
            candidate_packet.latency,
            rtol=0,
            atol=1e-8
        ):
            different_latencies += 1

    assert different_latencies > 0

    return {
        "reference": "baseline",
        "scenario": scenario,
        "seed": seed,
        "matched_packets": matched_packets,
        "matched_paths": matched_paths,
        "matched_service_times": matched_service_times,
        "max_service_difference_ms": max_service_difference,
        "different_latencies": different_latencies,
        "crn_synchronization_passed": True
    }


def main():
    """Execute all CRN verification checks."""

    verify_saved_results()

    seed = EXPERIMENT_BASE_SEED

    print("\nPACKET-LEVEL CRN VERIFICATION\n")
    print(f"Verification seed: {seed}\n")

    reference, reference_arrivals = run_configuration(
        "baseline",
        {},
        seed
    )

    records = []

    for scenario, allocation in UPGRADE_CONFIGURATIONS.items():

        candidate, candidate_arrivals = run_configuration(
            scenario,
            allocation,
            seed
        )

        assert np.array_equal(
            reference_arrivals,
            candidate_arrivals
        )

        record = compare_packets(
            reference,
            candidate,
            scenario,
            seed
        )

        records.append(record)

        del candidate

    results = pd.DataFrame(records)

    assert len(results) == 4
    assert results["crn_synchronization_passed"].all()

    output = TABLE_DIR / "upgrade_crn_verification.csv"

    results.to_csv(output, index=False)

    print("\nCRN VERIFICATION RESULTS\n")
    print(results.to_string(index=False))

    print(f"\nSaved: {output}")

    print("\nAll CRN synchronization checks passed.")


if __name__ == "__main__":
    main()
