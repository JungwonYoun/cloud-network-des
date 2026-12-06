"""Validate warm-up periods for traffic sensitivity experiments."""

from pathlib import Path
from time import perf_counter

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from src.network import NetworkSimulation
from src.resources import create_resource_configuration
from src.config import WARMUP_TIME


# ============================================================
# Experimental settings
# ============================================================

CONFIGURATIONS = {
    "baseline": {},
    "upgrade_A": {1: 2},
    "upgrade_B": {1: 1, 6: 1},
    "upgrade_C": {1: 1, 5: 1},
    "upgrade_D": {1: 1, 2: 1}
}

INITIAL_RATES = [0.3, 0.45]

NUM_PILOT_REPLICATIONS = 20
PILOT_BASE_SEED = 1000

PILOT_DURATION = 20000.0
SAMPLING_INTERVAL = 100.0
SMOOTHING_WINDOW = 11

REFERENCE_START = 10000.0
REFERENCE_END = 20000.0

NETWORK_THRESHOLD = 2.0
MEAN_NODE_THRESHOLD = 5.0
MAX_NODE_THRESHOLD = 10.0

TABLE_DIR = Path("results/tables")
FIGURE_DIR = Path("results/figures")

POPULATION_COLUMNS = [
    "network_population",
    *[
        f"node_{node_id}_population"
        for node_id in range(1, 8)
    ]
]

NODE_COLUMNS = POPULATION_COLUMNS[1:]


# ============================================================
# Pilot simulation
# ============================================================

def run_pilot(
    scenario,
    allocation,
    initial_rate,
    replication,
    seed
):

    config = create_resource_configuration(
        allocation
    )

    simulation = NetworkSimulation(
        node_config=config,
        seed=seed,
        use_crn=True,
        enable_finite_buffer=True
    )

    simulation.schedule_nhpp_arrivals(
        min_rate=initial_rate,
        peak_rate=initial_rate,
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

        simulation.run(
            until=float(time)
        )

        record = {
            "scenario": scenario,
            "initial_rate": initial_rate,
            "replication": replication,
            "seed": seed,
            "time_ms": float(time),
            "network_population":
                simulation.number_in_system
        }

        for node_id in range(1, 8):

            record[f"node_{node_id}_population"] = (
                simulation.nodes[node_id]
                .number_in_system
            )

        assert record["network_population"] == sum(
            record[column]
            for column in NODE_COLUMNS
        )

        records.append(record)

    return records


def run_all_pilots():

    records = []

    for initial_rate in INITIAL_RATES:

        for scenario, allocation in CONFIGURATIONS.items():

            print(
                f"\nScenario: {scenario} | "
                f"Initial rate: {initial_rate * 1000:.0f} "
                "packets/s"
            )

            start = perf_counter()

            for replication in range(
                1,
                NUM_PILOT_REPLICATIONS + 1
            ):

                seed = (
                    PILOT_BASE_SEED
                    + replication - 1
                )

                records.extend(
                    run_pilot(
                        scenario=scenario,
                        allocation=allocation,
                        initial_rate=initial_rate,
                        replication=replication,
                        seed=seed
                    )
                )

                print(
                    f"Replication {replication:02d} | "
                    f"Seed {seed} | PASS"
                )

            print(
                f"Completed in "
                f"{perf_counter() - start:.2f} seconds."
            )

    return pd.DataFrame(records)


# ============================================================
# Pilot data verification
# ============================================================

def verify_pilot_data(samples):

    expected_samples = int(
        PILOT_DURATION / SAMPLING_INTERVAL
    ) + 1

    expected_rows = (
        len(CONFIGURATIONS)
        * len(INITIAL_RATES)
        * NUM_PILOT_REPLICATIONS
        * expected_samples
    )

    assert len(samples) == expected_rows

    assert not samples.isna().any().any()

    assert not samples.duplicated(
        [
            "scenario",
            "initial_rate",
            "replication",
            "time_ms"
        ]
    ).any()

    assert (
        samples[POPULATION_COLUMNS] >= 0
    ).all().all()

    assert (
        samples["network_population"]
        == samples[NODE_COLUMNS].sum(axis=1)
    ).all()

    initial_samples = samples.loc[
        samples["time_ms"] == 0
    ]

    assert (
        initial_samples[POPULATION_COLUMNS] == 0
    ).all().all()

    expected_seeds = set(
        range(
            PILOT_BASE_SEED,
            PILOT_BASE_SEED + NUM_PILOT_REPLICATIONS
        )
    )

    for _, group in samples.groupby(
        ["scenario", "initial_rate"]
    ):

        assert set(group["seed"]) == expected_seeds

        assert (
            group.groupby("replication").size()
            == expected_samples
        ).all()

    print("\nPILOT DATA VERIFICATION\n")
    print(f"Sample records: {len(samples)}")
    print("Replication completeness: PASS")
    print("Seed consistency: PASS")
    print("Initial empty state: PASS")
    print("Population consistency: PASS")
    print("Missing values: NONE")


# ============================================================
# Welch smoothing
# ============================================================

def calculate_welch_curves(samples):

    means = (
        samples.groupby(
            [
                "scenario",
                "initial_rate",
                "time_ms"
            ],
            as_index=False
        )[POPULATION_COLUMNS]
        .mean()
        .sort_values(
            [
                "scenario",
                "initial_rate",
                "time_ms"
            ]
        )
    )

    smoothed = means.copy()

    smoothed[POPULATION_COLUMNS] = (
        means.groupby(
            ["scenario", "initial_rate"]
        )[POPULATION_COLUMNS]
        .transform(
            lambda values: values.rolling(
                window=SMOOTHING_WINDOW,
                center=True,
                min_periods=1
            ).mean()
        )
    )

    return means, smoothed


# ============================================================
# Warm-up evaluation
# ============================================================

def evaluate_interval(
    group,
    start_time,
    end_time,
    reference
):

    interval = group.loc[
        (group["time_ms"] >= start_time)
        & (group["time_ms"] < end_time)
    ]

    interval_means = interval[
        POPULATION_COLUMNS
    ].mean()

    assert (reference > 0).all()

    relative_differences = (
        (interval_means - reference).abs()
        / reference
        * 100
    )

    network_difference = float(
        relative_differences[
            "network_population"
        ]
    )

    node_differences = relative_differences[
        NODE_COLUMNS
    ]

    mean_node_difference = float(
        node_differences.mean()
    )

    max_node_difference = float(
        node_differences.max()
    )

    passed = (
        network_difference <= NETWORK_THRESHOLD
        and mean_node_difference <= MEAN_NODE_THRESHOLD
        and max_node_difference <= MAX_NODE_THRESHOLD
    )

    return {
        "interval_start_ms": start_time,
        "interval_end_ms": end_time,
        "network_population":
            interval_means["network_population"],
        "reference_network_population":
            reference["network_population"],
        "network_difference_pct":
            network_difference,
        "mean_node_difference_pct":
            mean_node_difference,
        "max_node_difference_pct":
            max_node_difference,
        "worst_node":
            node_differences.idxmax(),
        "criteria_passed": passed
    }


def evaluate_warmup(means):

    records = []

    intervals = [
        (WARMUP_TIME, 5000.0),
        (5000.0, REFERENCE_START)
    ]

    for (scenario, initial_rate), group in means.groupby(
        ["scenario", "initial_rate"]
    ):

        reference = group.loc[
            (group["time_ms"] >= REFERENCE_START)
            & (group["time_ms"] < REFERENCE_END),
            POPULATION_COLUMNS
        ].mean()

        for start_time, end_time in intervals:

            result = evaluate_interval(
                group=group,
                start_time=start_time,
                end_time=end_time,
                reference=reference
            )

            records.append({
                "scenario": scenario,
                "initial_rate": initial_rate,
                "candidate_warmup_ms": WARMUP_TIME,
                **result
            })

    evaluation = pd.DataFrame(records)

    summary = (
        evaluation.groupby(
            ["scenario", "initial_rate"],
            as_index=False
        )
        .agg(
            max_network_difference_pct=(
                "network_difference_pct",
                "max"
            ),
            max_mean_node_difference_pct=(
                "mean_node_difference_pct",
                "max"
            ),
            max_node_difference_pct=(
                "max_node_difference_pct",
                "max"
            ),
            all_criteria_passed=(
                "criteria_passed",
                "all"
            )
        )
    )

    assert len(evaluation) == 20
    assert len(summary) == 10

    return evaluation, summary


# ============================================================
# Visualization
# ============================================================

def save_figure(fig, filename):

    for extension in ["png", "pdf"]:

        output = FIGURE_DIR / (
            f"{filename}.{extension}"
        )

        fig.savefig(
            output,
            dpi=300,
            bbox_inches="tight"
        )

        print(f"Saved: {output}")

    plt.close(fig)


def plot_network_population(means, smoothed):

    fig, axes = plt.subplots(
        2,
        5,
        figsize=(18, 7),
        sharex=True,
        sharey="row"
    )

    for row, initial_rate in enumerate(
        INITIAL_RATES
    ):

        for column, scenario in enumerate(
            CONFIGURATIONS
        ):

            ax = axes[row, column]

            raw = means.loc[
                (means["scenario"] == scenario)
                & (means["initial_rate"] == initial_rate)
            ]

            smooth = smoothed.loc[
                (smoothed["scenario"] == scenario)
                & (
                    smoothed["initial_rate"]
                    == initial_rate
                )
            ]

            reference = raw.loc[
                (raw["time_ms"] >= REFERENCE_START)
                & (raw["time_ms"] < REFERENCE_END),
                "network_population"
            ].mean()

            ax.plot(
                raw["time_ms"] / 1000,
                raw["network_population"],
                color="#4C72B0",
                alpha=0.35,
                linewidth=0.8,
                label="Replication mean"
            )

            ax.plot(
                smooth["time_ms"] / 1000,
                smooth["network_population"],
                color="#DD8452",
                linewidth=1.8,
                label="Welch smoothed"
            )

            ax.axvline(
                WARMUP_TIME / 1000,
                color="#C44E52",
                linestyle="--",
                label="Candidate warm-up"
            )

            ax.axhline(
                reference,
                color="#16856B",
                linestyle=":",
                label="Reference mean"
            )

            ax.axvspan(
                REFERENCE_START / 1000,
                REFERENCE_END / 1000,
                color="#16856B",
                alpha=0.06
            )

            ax.set_title(
                f"{scenario}\n"
                f"{initial_rate * 1000:.0f} packets/s"
            )

            ax.grid(alpha=0.2)
            ax.set_xlim(0, 20)
            ax.set_ylim(bottom=0)

            if column == 0:
                ax.set_ylabel("Network population")

            if row == 1:
                ax.set_xlabel("Time (s)")

    handles, labels = axes[0, 0].get_legend_handles_labels()

    fig.legend(
        handles,
        labels,
        loc="lower center",
        ncol=4,
        frameon=False
    )

    fig.suptitle(
        "Warm-up Validation Across Resource "
        "Configurations and Initial Traffic Rates",
        fontsize=15,
        fontweight="bold"
    )

    fig.tight_layout(
        rect=[0, 0.07, 1, 0.93]
    )

    save_figure(
        fig,
        "sensitivity_warmup_network_population"
    )


def plot_node_population(smoothed):

    for initial_rate in INITIAL_RATES:

        fig, axes = plt.subplots(
            7,
            5,
            figsize=(18, 16),
            sharex=True,
            sharey="row"
        )

        for row, node_id in enumerate(
            range(1, 8)
        ):

            for column, scenario in enumerate(
                CONFIGURATIONS
            ):

                ax = axes[row, column]

                group = smoothed.loc[
                    (smoothed["scenario"] == scenario)
                    & (
                        smoothed["initial_rate"]
                        == initial_rate
                    )
                ]

                ax.plot(
                    group["time_ms"] / 1000,
                    group[f"node_{node_id}_population"],
                    color="#4C72B0",
                    linewidth=1.3
                )

                ax.axvline(
                    WARMUP_TIME / 1000,
                    color="#C44E52",
                    linestyle="--",
                    linewidth=1
                )

                ax.axvspan(
                    REFERENCE_START / 1000,
                    REFERENCE_END / 1000,
                    color="#16856B",
                    alpha=0.06
                )

                ax.grid(alpha=0.2)
                ax.set_xlim(0, 20)
                ax.set_ylim(bottom=0)

                if row == 0:
                    ax.set_title(scenario)

                if column == 0:
                    ax.set_ylabel(
                        f"Node {node_id}"
                    )

                if row == 6:
                    ax.set_xlabel("Time (s)")

        rate_label = int(
            initial_rate * 1000
        )

        fig.suptitle(
            f"Node Population Warm-up Validation "
            f"at {rate_label} packets/s",
            fontsize=15,
            fontweight="bold"
        )

        fig.tight_layout(
            rect=[0, 0, 1, 0.96]
        )

        save_figure(
            fig,
            f"sensitivity_warmup_nodes_{rate_label}"
        )


# ============================================================
# Main execution
# ============================================================

def main():

    start = perf_counter()

    TABLE_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    FIGURE_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    samples = run_all_pilots()

    verify_pilot_data(samples)

    means, smoothed = calculate_welch_curves(
        samples
    )

    evaluation, summary = evaluate_warmup(
        means
    )

    outputs = {
        "sensitivity_warmup_samples": samples,
        "sensitivity_warmup_means": means,
        "sensitivity_warmup_smoothed": smoothed,
        "sensitivity_warmup_evaluation": evaluation,
        "sensitivity_warmup_summary": summary
    }

    for filename, table in outputs.items():

        output = TABLE_DIR / f"{filename}.csv"

        table.to_csv(
            output,
            index=False
        )

        print(
            f"Saved: {output} "
            f"({len(table)} rows)"
        )

    plot_network_population(
        means,
        smoothed
    )

    plot_node_population(
        smoothed
    )

    print("\nWARM-UP INTERVAL EVALUATION\n")

    print(
        evaluation.round(4).to_string(
            index=False
        )
    )

    print("\nWARM-UP VALIDATION SUMMARY\n")

    print(
        summary.round(4).to_string(
            index=False
        )
    )

    passed = int(
        summary["all_criteria_passed"].sum()
    )

    print(
        f"\nConfigurations satisfying all criteria: "
        f"{passed}/{len(summary)}"
    )

    if passed == len(summary):

        print(
            f"All descriptive criteria support "
            f"the existing {WARMUP_TIME:.0f} ms "
            "warm-up period."
        )

    else:

        print(
            "Some descriptive criteria were not met."
        )

        print(
            "Inspect the Welch curves and interval "
            "results before selecting the final "
            "warm-up period."
        )

    print(
        f"\nTotal execution time: "
        f"{perf_counter() - start:.2f} seconds"
    )

    print("\nWarm-up validation completed.")


if __name__ == "__main__":
    main()
