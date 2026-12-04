"""Reusable replication framework for network experiments."""

import json
from pathlib import Path

import pandas as pd

from src.config import (
    WARMUP_TIME,
    OBSERVATION_TIME,
    NUM_REPLICATIONS,
    ARRIVAL_CONFIG,
    DRAIN_AFTER_OBSERVATION
)

from src.network import NetworkSimulation
from src.resources import create_resource_configuration


EXPERIMENT_BASE_SEED = 2000
OUTPUT_DIR = Path("results/tables")


def run_replication(
    scenario_name,
    replication,
    seed,
    allocation=None,
    min_rate=ARRIVAL_CONFIG["min_rate"],
    peak_rate=ARRIVAL_CONFIG["peak_rate"],
    warmup_time=WARMUP_TIME,
    observation_time=OBSERVATION_TIME
):
    """Run one independent simulation replication."""

    allocation = {} if allocation is None else allocation

    config = create_resource_configuration(allocation)

    simulation = NetworkSimulation(
        node_config=config,
        seed=seed,
        use_crn=True,
        enable_finite_buffer=True
    )

    # Generate arrival times
    arrivals = simulation.schedule_nhpp_arrivals(
        min_rate=min_rate,
        peak_rate=peak_rate,
        warmup_time=warmup_time,
        observation_time=observation_time
    )

    # Run warm-up, observation, and drainage
    snapshot = simulation.run_observation(
        warmup_time=warmup_time,
        observation_time=observation_time,
        drain=DRAIN_AFTER_OBSERVATION
    )

    # Common experiment metadata
    metadata = {
        "scenario": scenario_name,
        "replication": replication,
        "seed": seed,
        "allocation": json.dumps(
            allocation,
            sort_keys=True
        ),
        "total_servers": simulation.total_servers,
        "min_rate": min_rate,
        "peak_rate": peak_rate,
        "warmup_time_ms": warmup_time,
        "observation_time_ms": observation_time,
        "crn_enabled": True
    }

    # Network-level performance metrics
    network_metrics = (
        simulation.get_network_performance_metrics()
    )

    network_record = {
        **metadata,
        **network_metrics
    }

    # Node-level performance metrics
    node_metrics = (
        simulation.get_all_node_performance_metrics()
    )

    node_records = []

    for node_id, metrics in node_metrics.items():

        node_records.append({
            **metadata,
            **metrics,
            "node_id": node_id,
            "node_name": config[node_id]["name"],
            "num_servers": config[node_id]["servers"]
        })

    # Little's Law verification
    little_results = (
        simulation.verify_all_littles_law()
    )

    little_records = []

    for node_id, metrics in little_results.items():

        little_records.append({
            **metadata,
            **metrics,
            "node_id": node_id
        })

    # Replication verification
    verification_record = {
        **metadata,
        "scheduled_arrivals": len(arrivals),
        "completed_packets": len(
            simulation.completed_packets
        ),
        "remaining_packets": simulation.number_in_system,
        "final_clock_ms": simulation.engine.clock,
        "processed_events": simulation.engine.processed_events,
        "packet_conservation_passed": (
            network_metrics["packet_conservation_passed"]
        ),
        "complete_drainage_passed": (
            simulation.number_in_system == 0
            and len(simulation.completed_packets)
            == len(arrivals)
        ),
        "complete_latency_samples_passed": (
            network_metrics[
                "incomplete_observation_packets"
            ] == 0
            and network_metrics["latency_sample_size"]
            == network_metrics["observation_arrivals"]
        ),
        "observation_boundary_passed": (
            snapshot["start_time"] == warmup_time
            and snapshot["end_time"]
            == warmup_time + observation_time
            and snapshot["duration"] == observation_time
        ),
        "corrected_L_passed": all(
            result["corrected_L_passed"]
            for result in little_results.values()
        ),
        "corrected_Lq_passed": all(
            result["corrected_Lq_passed"]
            for result in little_results.values()
        )
    }

    verification_checks = [
        "packet_conservation_passed",
        "complete_drainage_passed",
        "complete_latency_samples_passed",
        "observation_boundary_passed",
        "corrected_L_passed",
        "corrected_Lq_passed"
    ]

    verification_record["all_checks_passed"] = all(
        verification_record[check]
        for check in verification_checks
    )

    if not verification_record["all_checks_passed"]:
        raise RuntimeError(
            f"Verification failed: "
            f"{scenario_name}, replication {replication}"
        )

    return {
        "network": network_record,
        "nodes": node_records,
        "littles_law": little_records,
        "verification": verification_record
    }


def run_experiment(
    scenario_name,
    allocation=None,
    num_replications=NUM_REPLICATIONS,
    base_seed=EXPERIMENT_BASE_SEED,
    min_rate=ARRIVAL_CONFIG["min_rate"],
    peak_rate=ARRIVAL_CONFIG["peak_rate"],
    warmup_time=WARMUP_TIME,
    observation_time=OBSERVATION_TIME
):
    """Run multiple independent replications."""

    if type(num_replications) is not int or num_replications < 1:
        raise ValueError(
            "Number of replications must be a positive integer."
        )

    network_records = []
    node_records = []
    little_records = []
    verification_records = []

    print(f"\nEXPERIMENT: {scenario_name}\n")

    for replication in range(1, num_replications + 1):

        seed = base_seed + replication - 1

        result = run_replication(
            scenario_name=scenario_name,
            replication=replication,
            seed=seed,
            allocation=allocation,
            min_rate=min_rate,
            peak_rate=peak_rate,
            warmup_time=warmup_time,
            observation_time=observation_time
        )

        network_records.append(result["network"])
        node_records.extend(result["nodes"])
        little_records.extend(result["littles_law"])
        verification_records.append(
            result["verification"]
        )

        print(
            f"Replication {replication:02d} | "
            f"Seed: {seed} | "
            f"Arrivals: "
            f"{result['network']['observation_arrivals']} | "
            f"Mean latency: "
            f"{result['network']['mean_latency_ms']:.3f} ms | "
            f"P99: "
            f"{result['network']['p99_latency_ms']:.3f} ms | "
            f"PASS"
        )

    results = {
        "network": pd.DataFrame(network_records),
        "nodes": pd.DataFrame(node_records),
        "littles_law": pd.DataFrame(little_records),
        "verification": pd.DataFrame(verification_records)
    }

    # Verify expected result dimensions
    assert len(results["network"]) == num_replications

    assert len(results["nodes"]) == (
        num_replications * 7
    )

    assert len(results["littles_law"]) == (
        num_replications * 7
    )

    assert len(results["verification"]) == num_replications

    assert results["network"]["seed"].nunique() == (
        num_replications
    )

    assert results["verification"][
        "all_checks_passed"
    ].all()

    return results


def save_experiment_results(
    results,
    prefix,
    output_dir=OUTPUT_DIR
):
    """Save replication-level results to CSV files."""

    output_dir = Path(output_dir)

    output_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    for category, table in results.items():

        output_path = (
            output_dir / f"{prefix}_{category}.csv"
        )

        table.to_csv(
            output_path,
            index=False
        )

        print(
            f"Saved: {output_path} "
            f"({len(table)} rows)"
        )
