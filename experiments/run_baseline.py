"""Execute the full baseline network experiment."""

from time import perf_counter

from experiments.replication_runner import (
    run_experiment,
    save_experiment_results
)


def main():
    """Run and save the baseline simulation experiments."""

    start_time = perf_counter()

    # Run eight independent baseline replications
    results = run_experiment(
        scenario_name="baseline",
        allocation={}
    )

    # Save replication-level results
    save_experiment_results(
        results=results,
        prefix="baseline"
    )

    # Display preliminary network results
    network = results["network"]

    metrics = [
        "replication",
        "seed",
        "observation_arrivals",
        "throughput_packets_per_second",
        "mean_latency_ms",
        "p99_latency_ms",
        "blocking_probability_node3"
    ]

    print("\nBASELINE NETWORK RESULTS\n")

    print(
        network[metrics]
        .round(4)
        .to_string(index=False)
    )

    # Display preliminary averages
    summary_metrics = [
        "observation_arrivals",
        "throughput_packets_per_second",
        "mean_latency_ms",
        "p99_latency_ms",
        "blocking_probability_node3"
    ]

    print("\nPRELIMINARY REPLICATION AVERAGES\n")

    print(
        network[summary_metrics]
        .mean()
        .round(4)
        .to_string()
    )

    # Display verification results
    print("\nVERIFICATION SUMMARY\n")

    verification = results["verification"]

    print(
        verification[
            [
                "replication",
                "seed",
                "all_checks_passed"
            ]
        ].to_string(index=False)
    )

    elapsed_time = perf_counter() - start_time

    print(
        f"\nTotal execution time: "
        f"{elapsed_time:.2f} seconds"
    )

    print("\nBaseline experiment completed successfully.")


if __name__ == "__main__":
    main()

