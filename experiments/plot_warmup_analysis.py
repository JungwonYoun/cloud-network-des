"""Welch's method visualization for warm-up analysis."""

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

from src.config import NODE_CONFIG


INPUT_PATH = Path(
    "results/tables/warmup_pilot_samples.csv"
)

TABLE_DIR = Path("results/tables")
FIGURE_DIR = Path("results/figures")

MOVING_AVERAGE_WINDOW = 11


def calculate_welch_statistics(data):

    data = data.copy()

    # Calculate server occupancy for each node
    for node_id in range(1, 8):

        num_servers = NODE_CONFIG[node_id]["servers"]

        data[f"node_{node_id}_occupancy"] = (
            data[f"node_{node_id}_busy_servers"]
            + data[f"node_{node_id}_blocked_servers"]
        ) / num_servers

    metric_columns = [
        column for column in data.columns
        if column not in (
            "replication",
            "seed",
            "time_ms"
        )
    ]

    # Across-replication averages
    averages = (
        data.groupby("time_ms")[metric_columns]
        .mean()
        .reset_index()
    )

    # Centered moving averages
    smoothed = averages.copy()

    smoothed[metric_columns] = (
        averages[metric_columns]
        .rolling(
            window=MOVING_AVERAGE_WINDOW,
            center=True,
            min_periods=1
        )
        .mean()
    )

    return averages, smoothed


def save_figure(fig, filename):

    for extension in ("png", "pdf"):

        output_path = (
            FIGURE_DIR / f"{filename}.{extension}"
        )

        fig.savefig(
            output_path,
            dpi=300,
            bbox_inches="tight"
        )

        print("Saved:", output_path)

    plt.close(fig)


def plot_network_population(data, averages, smoothed):

    fig, ax = plt.subplots(figsize=(12, 5))

    # Individual replication trajectories
    for replication, group in data.groupby("replication"):

        ax.plot(
            group["time_ms"] / 1000,
            group["network_population"],
            color="gray",
            alpha=0.12,
            linewidth=0.8,
            label=(
                "Individual replications"
                if replication == 1 else None
            )
        )

    # Across-replication mean
    ax.plot(
        averages["time_ms"] / 1000,
        averages["network_population"],
        color="steelblue",
        alpha=0.7,
        linewidth=1.2,
        label="Across-replication mean"
    )

    # Welch smoothed mean
    ax.plot(
        smoothed["time_ms"] / 1000,
        smoothed["network_population"],
        color="darkorange",
        linewidth=2.5,
        label="Welch moving average"
    )

    ax.set_title(
        "Warm-up Analysis: Total Network Population"
    )

    ax.set_xlabel("Simulation time (seconds)")
    ax.set_ylabel("Number of packets")

    ax.set_xlim(0, 20)
    ax.set_ylim(bottom=0)

    ax.grid(alpha=0.25)
    ax.legend()

    fig.tight_layout()

    save_figure(
        fig,
        "warmup_network_population"
    )


def plot_node_metrics(
    averages,
    smoothed,
    metric,
    ylabel,
    title,
    filename
):

    fig, axes = plt.subplots(
        4,
        2,
        figsize=(13, 12),
        sharex=True
    )

    axes = axes.flatten()

    for node_id in range(1, 8):

        ax = axes[node_id - 1]

        column = f"node_{node_id}_{metric}"

        ax.plot(
            averages["time_ms"] / 1000,
            averages[column],
            color="steelblue",
            alpha=0.6,
            linewidth=1.0,
            label="Replication mean"
        )

        ax.plot(
            smoothed["time_ms"] / 1000,
            smoothed[column],
            color="darkorange",
            linewidth=2.0,
            label="Welch moving average"
        )

        ax.set_title(
            f"Node {node_id}: "
            f"{NODE_CONFIG[node_id]['name']}"
        )

        ax.set_ylabel(ylabel)
        ax.set_xlim(0, 20)
        ax.set_ylim(bottom=0)

        if metric == "occupancy":
            ax.set_ylim(0, 1)

        ax.grid(alpha=0.25)
        ax.legend(fontsize=8)

        ax.set_xlabel("Time (seconds)")

    # Hide unused subplot
    axes[7].set_visible(False)

    fig.suptitle(title, fontsize=15)

    fig.tight_layout(
        rect=[0, 0, 1, 0.97]
    )

    save_figure(fig, filename)


def main():

    TABLE_DIR.mkdir(parents=True, exist_ok=True)
    FIGURE_DIR.mkdir(parents=True, exist_ok=True)

    data = pd.read_csv(INPUT_PATH)

    averages, smoothed = calculate_welch_statistics(data)

    # Verify processed data
    assert len(averages) == 201
    assert len(smoothed) == 201

    assert not averages.isna().any().any()
    assert not smoothed.isna().any().any()

    averages.to_csv(
        TABLE_DIR / "warmup_replication_means.csv",
        index=False
    )

    smoothed.to_csv(
        TABLE_DIR / "warmup_welch_smoothed.csv",
        index=False
    )

    plot_network_population(
        data,
        averages,
        smoothed
    )

    plot_node_metrics(
        averages,
        smoothed,
        metric="population",
        ylabel="Number of packets",
        title="Warm-up Analysis: Node Population",
        filename="warmup_node_population"
    )

    plot_node_metrics(
        averages,
        smoothed,
        metric="queue_length",
        ylabel="Queue length",
        title="Warm-up Analysis: Node Queue Length",
        filename="warmup_node_queue_length"
    )

    plot_node_metrics(
        averages,
        smoothed,
        metric="occupancy",
        ylabel="Server occupancy",
        title="Warm-up Analysis: Server Occupancy",
        filename="warmup_node_occupancy"
    )

    print("\nWELCH ANALYSIS SUMMARY\n")

    print(
        "Replications:",
        data["replication"].nunique()
    )

    print("Time points:", len(averages))

    print(
        "Moving average window:",
        MOVING_AVERAGE_WINDOW
    )

    print("Missing values: 0")
    print("Figures generated: 4")

    print("\nWelch visualization completed successfully.")


if __name__ == "__main__":
    main()
