"""Publication-ready visualization of baseline results."""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from matplotlib.patches import Patch
from matplotlib.lines import Line2D


TABLE_DIR = Path("results/tables")
FIGURE_DIR = Path("results/figures")

DPI = 300

PRIMARY_COLOR = "#C44E52"
SECONDARY_COLOR = "#4C72B0"
WAITING_COLOR = "#DD8452"
SERVICE_COLOR = "#4C72B0"
BLOCKING_COLOR = "#8172B3"


# ============================================================
# General plotting utilities
# ============================================================

def configure_plot_style():
    """Configure consistent report-quality figures."""

    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "font.size": 10,
        "axes.titlesize": 12,
        "axes.labelsize": 11,
        "xtick.labelsize": 10,
        "ytick.labelsize": 10,
        "legend.fontsize": 9,
        "figure.titlesize": 14,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": False,
        "savefig.dpi": DPI,
        "savefig.bbox": "tight"
    })


def save_figure(fig, filename):
    """Save a figure in PNG and PDF formats."""

    FIGURE_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    for extension in ["png", "pdf"]:

        output_path = (
            FIGURE_DIR / f"{filename}.{extension}"
        )

        fig.savefig(
            output_path,
            dpi=DPI,
            bbox_inches="tight"
        )

        print(f"Saved: {output_path}")

    plt.close(fig)


def bottleneck_legend():
    """Return consistent node classification legend."""

    return [
        Patch(
            facecolor=PRIMARY_COLOR,
            label="Primary bottleneck"
        ),
        Patch(
            facecolor=SECONDARY_COLOR,
            label="Other processing nodes"
        )
    ]


# ============================================================
# Figure 1: Network performance
# ============================================================

def plot_network_performance(network, network_ci):
    """Plot replication observations and 95% CIs."""

    metrics = [
        (
            "throughput_packets_per_second",
            "Throughput",
            "Packets/s"
        ),
        (
            "mean_latency_ms",
            "Mean Latency",
            "Latency (ms)"
        ),
        (
            "p99_latency_ms",
            "P99 Latency",
            "Latency (ms)"
        )
    ]

    fig, axes = plt.subplots(
        1,
        3,
        figsize=(12, 4.5),
        constrained_layout=True
    )

    for ax, (metric, title, ylabel) in zip(
        axes, metrics
    ):

        row = network_ci.loc[
            network_ci["metric"] == metric
        ].iloc[0]

        values = network[metric].to_numpy()

        mean = row["mean"]
        lower = row["ci_lower"]
        upper = row["ci_upper"]

        x_positions = np.linspace(
            -0.15,
            0.15,
            len(values)
        )

        ax.scatter(
            x_positions,
            values,
            color=SECONDARY_COLOR,
            alpha=0.65,
            s=35,
            zorder=3
        )

        ax.errorbar(
            0.45,
            mean,
            yerr=[
                [mean - lower],
                [upper - mean]
            ],
            fmt="o",
            color=PRIMARY_COLOR,
            markersize=7,
            capsize=6,
            elinewidth=2,
            zorder=4
        )

        if metric == "throughput_packets_per_second":

            expected_rate = (
                network["min_rate"].iloc[0]
                + network["peak_rate"].iloc[0]
            ) / 2 * 1000

            reference = ax.axhline(
                expected_rate,
                color="gray",
                linestyle="--",
                linewidth=1,
                label="Expected arrival rate"
            )

            ax.legend(
                handles=[reference],
                loc="lower right",
                frameon=False,
                fontsize=8
            )

        ax.set_title(title)
        ax.set_ylabel(ylabel)

        ax.set_xticks([0, 0.45])

        ax.set_xticklabels([
            "Replications",
            "Mean & CI"
        ])

        ax.set_xlim(-0.35, 0.8)

        ax.grid(
            axis="y",
            linestyle="--",
            alpha=0.3
        )

        ax.set_axisbelow(True)

        ax.text(
            0.5,
            0.98,
            f"Mean: {mean:,.2f}\n"
            f"95% CI: [{lower:,.2f}, {upper:,.2f}]",
            transform=ax.transAxes,
            ha="center",
            va="top",
            fontsize=9,
            bbox={
                "facecolor": "white",
                "edgecolor": "none",
                "alpha": 0.9
            }
        )

        ymin, ymax = ax.get_ylim()

        ax.set_ylim(
            ymin,
            ymax + 0.35 * (ymax - ymin)
        )

    fig.suptitle(
        "Baseline Network Performance\n"
        "Eight Independent Replications",
        fontweight="bold"
    )

    save_figure(
        fig,
        "baseline_network_performance"
    )


# ============================================================
# Figure 2: Node utilization
# ============================================================

def plot_node_utilization(nodes_ci):
    """Plot node utilization with 95% confidence intervals."""

    data = (
        nodes_ci.loc[
            nodes_ci["metric"] == "utilization"
        ]
        .sort_values("node_id")
        .copy()
    )

    node_ids = data["node_id"].to_numpy()

    means = data["mean"].to_numpy() * 100
    lower = data["ci_lower"].to_numpy() * 100
    upper = data["ci_upper"].to_numpy() * 100

    errors = np.vstack([
        means - lower,
        upper - means
    ])

    colors = [
        PRIMARY_COLOR if node_id == 1
        else SECONDARY_COLOR
        for node_id in node_ids
    ]

    fig, ax = plt.subplots(
        figsize=(9, 5),
        constrained_layout=True
    )

    ax.bar(
        node_ids,
        means,
        color=colors,
        width=0.65,
        yerr=errors,
        capsize=5,
        error_kw={
            "elinewidth": 1.5,
            "capthick": 1.5
        },
        zorder=3
    )

    for node_id, mean, high in zip(
        node_ids, means, upper
    ):

        ax.text(
            node_id,
            high + 2,
            f"{mean:.1f}%",
            ha="center",
            va="bottom",
            fontsize=10
        )

    ax.set_xticks(node_ids)

    ax.set_xticklabels([
        f"Node {node_id}"
        for node_id in node_ids
    ])

    ax.set_xlabel("Processing Node")
    ax.set_ylabel("Utilization (%)")

    ax.set_ylim(0, 100)
    ax.set_yticks(np.arange(0, 101, 20))

    ax.set_title(
        "Baseline Node Utilization\n"
        "Mean and 95% Confidence Intervals",
        fontweight="bold"
    )

    ax.grid(
        axis="y",
        linestyle="--",
        alpha=0.3
    )

    ax.set_axisbelow(True)

    ax.legend(
        handles=bottleneck_legend(),
        loc="upper right",
        frameon=False
    )

    save_figure(
        fig,
        "baseline_node_utilization"
    )


# ============================================================
# Figures 3 and 4: Queue length and waiting time
# ============================================================

def plot_node_congestion(
    nodes_ci,
    metric,
    title,
    ylabel,
    filename
):
    """Plot congestion metrics on a logarithmic scale."""

    data = (
        nodes_ci.loc[
            nodes_ci["metric"] == metric
        ]
        .sort_values("node_id")
        .copy()
    )

    node_ids = data["node_id"].to_numpy()

    means = data["mean"].to_numpy()
    lower = data["ci_lower"].to_numpy()
    upper = data["ci_upper"].to_numpy()

    if np.any(lower <= 0):
        raise ValueError(
            f"Non-positive CI bound for {metric}"
        )

    fig, ax = plt.subplots(
        figsize=(9, 5),
        constrained_layout=True
    )

    for node_id, mean, low, high in zip(
        node_ids, means, lower, upper
    ):

        color = (
            PRIMARY_COLOR if node_id == 1
            else SECONDARY_COLOR
        )

        ax.errorbar(
            node_id,
            mean,
            yerr=[
                [mean - low],
                [high - mean]
            ],
            fmt="o",
            color=color,
            markersize=8,
            capsize=5,
            elinewidth=1.8,
            capthick=1.5,
            zorder=3
        )

        ax.annotate(
            f"{mean:,.4f}",
            xy=(node_id, high),
            xytext=(0, 9),
            textcoords="offset points",
            ha="center",
            va="bottom",
            fontsize=10
        )

    ax.set_yscale("log")

    ax.set_ylim(
        lower.min() / 2,
        upper.max() * 3
    )

    ax.set_xlim(0.5, 7.5)

    ax.set_xticks(node_ids)

    ax.set_xticklabels([
        f"Node {node_id}"
        for node_id in node_ids
    ])

    ax.set_xlabel("Processing Node")
    ax.set_ylabel(f"{ylabel} — Log Scale")

    ax.set_title(
        f"{title}\n"
        "Mean and 95% Confidence Intervals",
        fontweight="bold"
    )

    ax.grid(
        axis="y",
        which="major",
        linestyle="--",
        alpha=0.3
    )

    ax.grid(
        axis="y",
        which="minor",
        linestyle=":",
        alpha=0.1
    )

    ax.set_axisbelow(True)

    ax.legend(
        handles=[
            Line2D(
                [0], [0],
                marker="o",
                color=PRIMARY_COLOR,
                linestyle="none",
                label="Primary bottleneck"
            ),
            Line2D(
                [0], [0],
                marker="o",
                color=SECONDARY_COLOR,
                linestyle="none",
                label="Other processing nodes"
            )
        ],
        loc="upper right",
        frameon=False
    )

    save_figure(fig, filename)


# ============================================================
# Figure 5: Latency breakdown
# ============================================================

def plot_latency_breakdown(nodes_ci):
    """Compare waiting, service, and blocking delays."""

    components = [
        "mean_waiting_time_ms",
        "mean_service_time_ms",
        "mean_blocking_time_ms"
    ]

    data = (
        nodes_ci.loc[
            nodes_ci["metric"].isin(components)
        ]
        .pivot(
            index="node_id",
            columns="metric",
            values="mean"
        )
        .sort_index()
    )

    residence = (
        nodes_ci.loc[
            nodes_ci["metric"]
            == "mean_residence_time_ms"
        ]
        .set_index("node_id")["mean"]
        .sort_index()
    )

    assert np.allclose(
        data[components].sum(axis=1),
        residence
    )

    fig, axes = plt.subplots(
        1,
        2,
        figsize=(11, 5),
        gridspec_kw={
            "width_ratios": [1, 3]
        },
        constrained_layout=True
    )

    groups = [
        [1],
        [2, 3, 4, 5, 6, 7]
    ]

    titles = [
        "Primary Bottleneck",
        "Other Processing Nodes"
    ]

    for ax, node_ids, title in zip(
        axes, groups, titles
    ):

        selected = data.loc[node_ids]

        waiting = selected[
            "mean_waiting_time_ms"
        ].to_numpy()

        service = selected[
            "mean_service_time_ms"
        ].to_numpy()

        blocking = selected[
            "mean_blocking_time_ms"
        ].to_numpy()

        totals = waiting + service + blocking

        positions = np.arange(len(node_ids))

        ax.bar(
            positions,
            waiting,
            width=0.65,
            color=WAITING_COLOR,
            label="Waiting time",
            zorder=3
        )

        ax.bar(
            positions,
            service,
            bottom=waiting,
            width=0.65,
            color=SERVICE_COLOR,
            label="Service time",
            zorder=3
        )

        ax.bar(
            positions,
            blocking,
            bottom=waiting + service,
            width=0.65,
            color=BLOCKING_COLOR,
            label="Blocking time",
            zorder=3
        )

        for position, total in zip(
            positions, totals
        ):

            ax.annotate(
                f"{total:,.2f}",
                xy=(position, total),
                xytext=(0, 7),
                textcoords="offset points",
                ha="center",
                va="bottom",
                fontsize=10
            )

        ax.set_xticks(positions)

        ax.set_xticklabels([
            f"Node {node_id}"
            for node_id in node_ids
        ])

        ax.set_ylim(
            0,
            totals.max() * 1.25
        )

        ax.set_xlim(
            -0.65,
            len(node_ids) - 0.35
        )

        ax.set_title(title)
        ax.set_ylabel("Mean Residence Time (ms)")

        ax.grid(
            axis="y",
            linestyle="--",
            alpha=0.3
        )

        ax.set_axisbelow(True)

    node1_waiting = data.loc[
        1, "mean_waiting_time_ms"
    ]

    node1_total = residence.loc[1]

    waiting_share = (
        node1_waiting / node1_total * 100
    )

    axes[0].text(
        0,
        node1_waiting / 2,
        f"{waiting_share:.2f}%\nWaiting",
        ha="center",
        va="center",
        color="white",
        fontweight="bold"
    )

    axes[1].legend(
        loc="upper left",
        frameon=False
    )

    fig.suptitle(
        "Baseline Node Latency Breakdown\n"
        "Separate Y-Axis Scales",
        fontweight="bold"
    )

    save_figure(
        fig,
        "baseline_node_latency_breakdown"
    )


# ============================================================
# Figure 6: Little's Law verification
# ============================================================

def plot_littles_law(little):
    """Compare observed and Little's Law population estimates."""

    columns = [
        "observed_L",
        "conventional_L",
        "corrected_L",
        "observed_Lq",
        "conventional_Lq",
        "corrected_Lq"
    ]

    data = (
        little.groupby("node_id")[columns]
        .mean()
        .sort_index()
    )

    fig, axes = plt.subplots(
        1,
        2,
        figsize=(11, 5),
        constrained_layout=True
    )

    panels = [
        (
            "observed_L",
            "conventional_L",
            "corrected_L",
            "Number in System (L)",
            "L"
        ),
        (
            "observed_Lq",
            "conventional_Lq",
            "corrected_Lq",
            "Queue Length (Lq)",
            "Lq"
        )
    ]

    for ax, panel in zip(axes, panels):

        observed_col, conventional_col, \
            corrected_col, title, symbol = panel

        observed = data[
            observed_col
        ].to_numpy()

        conventional = data[
            conventional_col
        ].to_numpy()

        corrected = data[
            corrected_col
        ].to_numpy()

        all_values = np.concatenate([
            observed,
            conventional,
            corrected
        ])

        if np.any(all_values <= 0):
            raise ValueError(
                f"Non-positive values for {symbol}"
            )

        lower = all_values.min() * 0.6
        upper = all_values.max() * 1.7

        ax.plot(
            [lower, upper],
            [lower, upper],
            linestyle="--",
            color="gray",
            linewidth=1.2,
            label="Perfect agreement",
            zorder=1
        )

        ax.scatter(
            observed,
            conventional,
            facecolors="none",
            edgecolors=SECONDARY_COLOR,
            marker="o",
            s=100,
            linewidths=1.5,
            label="Conventional estimate",
            zorder=3
        )

        ax.scatter(
            observed,
            corrected,
            color=PRIMARY_COLOR,
            marker="x",
            s=45,
            linewidths=1.5,
            label="Boundary-corrected estimate",
            zorder=4
        )

        # Label only the primary bottleneck to avoid overlap
        ax.annotate(
            "Node 1",
            xy=(
                data.loc[1, observed_col],
                data.loc[1, corrected_col]
            ),
            xytext=(-10, 10),
            textcoords="offset points",
            ha="right",
            fontsize=9
        )

        ax.set_xscale("log")
        ax.set_yscale("log")

        ax.set_xlim(lower, upper)
        ax.set_ylim(lower, upper)

        ax.set_aspect("equal", adjustable="box")

        ax.set_xlabel(
            f"Observed {symbol} (packets)"
        )

        ax.set_ylabel(
            f"Estimated {symbol} (packets)"
        )

        ax.set_title(title)

        ax.grid(
            which="major",
            linestyle="--",
            alpha=0.25
        )

        ax.legend(
            loc="upper left",
            frameon=False,
            fontsize=8
        )

    fig.suptitle(
        "Baseline Little's Law Verification\n"
        "Mean Results Across Eight Replications",
        fontweight="bold"
    )

    save_figure(
        fig,
        "baseline_littles_law_verification"
    )


# ============================================================
# Main execution
# ============================================================

def main():
    """Generate all baseline performance figures."""

    configure_plot_style()

    network = pd.read_csv(
        TABLE_DIR / "baseline_network.csv"
    )

    network_ci = pd.read_csv(
        TABLE_DIR / "baseline_network_ci.csv"
    )

    nodes_ci = pd.read_csv(
        TABLE_DIR / "baseline_nodes_ci.csv"
    )

    little = pd.read_csv(
        TABLE_DIR / "baseline_littles_law.csv"
    )

    # Input verification
    assert len(network) == 8
    assert len(network_ci) == 4
    assert len(nodes_ci) == 63
    assert len(little) == 56

    assert little["corrected_L_passed"].all()
    assert little["corrected_Lq_passed"].all()

    print("\nGENERATING BASELINE FIGURES\n")

    # Figure 1
    plot_network_performance(
        network,
        network_ci
    )

    # Figure 2
    plot_node_utilization(
        nodes_ci
    )

    # Figure 3
    plot_node_congestion(
        nodes_ci=nodes_ci,
        metric="average_queue_length",
        title="Baseline Average Queue Length",
        ylabel="Average Queue Length (packets)",
        filename="baseline_node_queue_length"
    )

    # Figure 4
    plot_node_congestion(
        nodes_ci=nodes_ci,
        metric="mean_waiting_time_ms",
        title="Baseline Mean Waiting Time",
        ylabel="Mean Waiting Time (ms)",
        filename="baseline_node_waiting_time"
    )

    # Figure 5
    plot_latency_breakdown(
        nodes_ci
    )

    # Figure 6
    plot_littles_law(
        little
    )

    print("\nVISUALIZATION SUMMARY")
    print("Figures generated: 6")
    print("PNG files: 6")
    print("PDF files: 6")
    print("Total output files: 12")

    print(
        "\nBaseline visualization completed successfully."
    )


if __name__ == "__main__":
    main()
