from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt


ROOT_DIR = Path(__file__).resolve().parents[1]

TABLE_DIR = ROOT_DIR / "results" / "tables"
FIGURE_DIR = ROOT_DIR / "results" / "figures"

FIGURE_DIR.mkdir(parents=True, exist_ok=True)


def save_figure(fig, filename):
    """Save a figure in PNG and PDF formats."""

    fig.savefig(
        FIGURE_DIR / f"{filename}.png",
        dpi=300,
        bbox_inches="tight"
    )

    fig.savefig(
        FIGURE_DIR / f"{filename}.pdf",
        bbox_inches="tight"
    )

    plt.close(fig)


def plot_utilization(node_df):
    """Compare server utilization across nodes."""

    labels = [
        f"Node {i}"
        for i in node_df["node_id"]
    ]

    utilization = node_df["utilization"] * 100

    colors = [
        "firebrick" if node_id == 1 else "steelblue"
        for node_id in node_df["node_id"]
    ]

    fig, ax = plt.subplots(figsize=(9, 5))

    bars = ax.bar(
        labels,
        utilization,
        color=colors
    )

    ax.bar_label(
        bars,
        fmt="%.1f%%",
        padding=3
    )

    ax.set_ylim(0, 110)

    ax.set_ylabel("Server Utilization (%)")

    ax.set_title(
        "Server Utilization by Node\n"
        "Preliminary Baseline, Seed 42"
    )

    ax.grid(axis="y", alpha=0.25)

    fig.tight_layout()

    save_figure(
        fig,
        "network_node_utilization"
    )


def plot_queue_length(node_df):
    """Compare average queue lengths using a log scale."""

    labels = [
        f"Node {i}"
        for i in node_df["node_id"]
    ]

    queue_lengths = node_df["average_queue_length"]

    colors = [
        "firebrick" if node_id == 1 else "steelblue"
        for node_id in node_df["node_id"]
    ]

    fig, ax = plt.subplots(figsize=(9, 5))

    bars = ax.bar(
        labels,
        queue_lengths,
        color=colors
    )

    ax.set_yscale("log")

    ax.bar_label(
        bars,
        fmt="%.3f",
        padding=4
    )

    ax.set_ylabel(
        "Average Queue Length (packets, log scale)"
    )

    ax.set_title(
        "Average Queue Length by Node\n"
        "Preliminary Baseline, Seed 42"
    )

    ax.grid(
        axis="y",
        which="both",
        alpha=0.25
    )

    ax.margins(y=0.15)

    fig.tight_layout()

    save_figure(
        fig,
        "network_node_queue_length"
    )


def plot_latency_breakdown(node_df):
    """Compare waiting, service, and blocking times."""

    labels = [
        f"Node {i}"
        for i in node_df["node_id"]
    ]

    waiting = node_df[
        "mean_waiting_time_ms"
    ].to_numpy()

    service = node_df[
        "mean_service_time_ms"
    ].to_numpy()

    blocking = node_df[
        "mean_blocking_time_ms"
    ].to_numpy()

    fig, ax = plt.subplots(figsize=(10, 5))

    ax.bar(
        labels,
        waiting,
        label="Waiting",
        color="darkorange"
    )

    ax.bar(
        labels,
        service,
        bottom=waiting,
        label="Service",
        color="steelblue"
    )

    ax.bar(
        labels,
        blocking,
        bottom=waiting + service,
        label="Blocking",
        color="firebrick"
    )

    ax.set_ylabel("Mean Residence Time (ms)")

    ax.set_title(
        "Node-Level Residence Time Breakdown\n"
        "Preliminary Baseline, Seed 42"
    )

    ax.legend()

    ax.grid(axis="y", alpha=0.25)

    fig.tight_layout()

    save_figure(
        fig,
        "network_node_latency_breakdown"
    )


def plot_littles_law(little_df):
    """Compare observed and reconstructed populations."""

    fig, ax = plt.subplots(figsize=(7, 6))

    observed = little_df["observed_L"]

    conventional = little_df["conventional_L"]

    corrected = little_df["corrected_L"]

    ax.scatter(
        observed,
        conventional,
        label="Conventional",
        marker="o",
        s=90,
        facecolors="none",
        edgecolors="steelblue"
    )

    ax.scatter(
        observed,
        corrected,
        label="Boundary-corrected",
        marker="x",
        s=65,
        color="firebrick"
    )

    lower = min(observed.min(), corrected.min()) * 0.7

    upper = max(observed.max(), corrected.max()) * 1.5

    ax.plot(
        [lower, upper],
        [lower, upper],
        linestyle="--",
        color="gray",
        label="Perfect agreement"
    )

    for _, row in little_df.iterrows():

        ax.annotate(
            f"N{int(row['node_id'])}",
            (
                row["observed_L"],
                row["corrected_L"]
            ),
            xytext=(5, 5),
            textcoords="offset points",
            fontsize=9
        )

    ax.set_xscale("log")
    ax.set_yscale("log")

    ax.set_xlim(lower, upper)
    ax.set_ylim(lower, upper)

    ax.set_xlabel("Observed Average Population")

    ax.set_ylabel("Calculated Average Population")

    ax.set_title(
        "Little's Law Verification\n"
        "Preliminary Baseline, Seed 42"
    )

    ax.legend()

    ax.grid(
        which="both",
        alpha=0.2
    )

    fig.tight_layout()

    save_figure(
        fig,
        "network_littles_law_verification"
    )


def main():

    node_df = pd.read_csv(
        TABLE_DIR / "node_metrics_verification.csv"
    )

    little_df = pd.read_csv(
        TABLE_DIR / "littles_law_verification.csv"
    )

    node_df = node_df.sort_values("node_id")

    little_df = little_df.sort_values("node_id")

    plot_utilization(node_df)

    plot_queue_length(node_df)

    plot_latency_breakdown(node_df)

    plot_littles_law(little_df)

    print("\nAll verification figures generated.")

    print("Saved to:", FIGURE_DIR)


if __name__ == "__main__":
    main()
