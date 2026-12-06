"""Generate publication-ready optimization and sensitivity figures."""

from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from matplotlib.colors import ListedColormap, BoundaryNorm
from matplotlib.patches import Patch
from matplotlib.ticker import FuncFormatter


# ============================================================
# 1. Global configuration
# ============================================================

TABLE_DIR = Path("results/tables")
FIGURE_DIR = Path("results/figures")

FIGURE_DIR.mkdir(parents=True, exist_ok=True)

DPI = 300

TRAFFIC_ORDER = [
    "low",
    "normal",
    "moderate_high",
    "high",
    "elevated_background"
]

TRAFFIC_LABELS = [
    "Low",
    "Normal",
    "Moderate-\nhigh",
    "High",
    "Elevated\nbackground"
]

CONFIGURATIONS = [
    "baseline",
    "upgrade_A",
    "upgrade_B",
    "upgrade_C",
    "upgrade_D"
]

UPGRADES = CONFIGURATIONS[1:]

LABELS = {
    "baseline": "Baseline",
    "upgrade_A": "A",
    "upgrade_B": "B",
    "upgrade_C": "C",
    "upgrade_D": "D"
}

COLORS = {
    "baseline": "#C44E52",
    "upgrade_A": "#4C72B0",
    "upgrade_B": "#16856B",
    "upgrade_C": "#DD8452",
    "upgrade_D": "#8172B3"
}

MARKERS = {
    "baseline": "X",
    "upgrade_A": "o",
    "upgrade_B": "D",
    "upgrade_C": "s",
    "upgrade_D": "^"
}

NODE_LABELS = {
    1: "Ingress router",
    2: "DPI / Firewall",
    3: "Load balancer",
    4: "Compute A",
    5: "Compute B",
    6: "Quarantine",
    7: "Database"
}

FIGURE_NAMES = [
    "optimization_upgrade_performance",
    "optimization_paired_differences",
    "optimization_sensitivity_p99",
    "optimization_sensitivity_mean",
    "optimization_significance_heatmap",
    "optimization_bottleneck_migration",
    "optimization_node_waiting_time",
    "optimization_latency_tradeoff",
    "optimization_sensitivity_throughput",
    "optimization_crn_variance_reduction"
]

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 10,
    "axes.titlesize": 12,
    "axes.labelsize": 10,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.titleweight": "bold",
    "axes.axisbelow": True,
    "legend.fontsize": 9,
    "legend.frameon": False,
    "figure.titlesize": 15,
    "figure.titleweight": "bold",
    "figure.facecolor": "white",
    "savefig.facecolor": "white",
    "savefig.dpi": DPI,
    "pdf.fonttype": 42,
    "ps.fonttype": 42
})


# ============================================================
# 2. Load and verify input data
# ============================================================

def load_data():

    files = {
        "network": "sensitivity_network.csv",
        "network_ci": "sensitivity_network_ci.csv",
        "nodes_ci": "sensitivity_nodes_ci.csv",
        "tests": "sensitivity_paired_tests.csv",
        "differences": "sensitivity_paired_differences.csv",
        "bottlenecks": "sensitivity_bottleneck_summary.csv",
        "node_summary": "sensitivity_node_summary.csv",
        "tradeoff": "sensitivity_latency_tradeoff.csv",
        "robustness": "sensitivity_robustness_summary.csv"
    }

    data = {}

    for key, filename in files.items():

        path = TABLE_DIR / filename

        if not path.exists():
            raise FileNotFoundError(path)

        data[key] = pd.read_csv(path)

    expected_rows = {
        "network": 200,
        "network_ci": 100,
        "nodes_ci": 1575,
        "tests": 60,
        "differences": 480,
        "bottlenecks": 25,
        "node_summary": 175,
        "tradeoff": 5,
        "robustness": 5
    }

    for key, expected in expected_rows.items():

        assert len(data[key]) == expected, (
            f"{key}: unexpected number of records"
        )

        assert set(
            data[key]["traffic_scenario"]
        ) == set(TRAFFIC_ORDER)

    assert not data["network_ci"].duplicated([
        "traffic_scenario", "scenario", "metric"
    ]).any()

    assert not data["nodes_ci"].duplicated([
        "traffic_scenario", "scenario",
        "node_id", "metric"
    ]).any()

    assert not data["bottlenecks"].duplicated([
        "traffic_scenario", "scenario"
    ]).any()

    assert not data["tests"].duplicated([
        "traffic_scenario", "metric",
        "scenario_x", "scenario_y"
    ]).any()

    for key in ["network_ci", "nodes_ci"]:

        table = data[key]

        assert np.isfinite(
            table[["mean", "ci_lower", "ci_upper"]]
            .to_numpy()
        ).all()

        assert (table["ci_lower"] <= table["mean"]).all()
        assert (table["ci_upper"] >= table["mean"]).all()
        assert (table["n"] == 8).all()

    print("\nINPUT DATA VERIFICATION\n")

    for key, expected in expected_rows.items():
        print(f"{key}: {expected} records - PASS")

    print("\nAll input data checks passed.")

    return data


# ============================================================
# 3. Shared plotting utilities
# ============================================================

def save_figure(fig, filename):

    for extension in ["png", "pdf"]:

        path = FIGURE_DIR / f"{filename}.{extension}"

        fig.savefig(
            path,
            dpi=DPI,
            bbox_inches="tight",
            pad_inches=0.15
        )

        print(f"Saved: {path}")

    plt.close(fig)


def add_grid(ax, axis="y"):

    ax.grid(
        True,
        axis=axis,
        linestyle="--",
        linewidth=0.6,
        alpha=0.35
    )


def confidence_errors(table):

    return np.vstack([
        table["mean"].to_numpy()
        - table["ci_lower"].to_numpy(),

        table["ci_upper"].to_numpy()
        - table["mean"].to_numpy()
    ])


def format_log_axis(ax):

    ax.yaxis.set_major_formatter(
        FuncFormatter(lambda value, _: f"{value:g}")
    )


def select_ci(data, traffic, metric, configurations):

    selected = data[
        (data["traffic_scenario"] == traffic)
        & (data["metric"] == metric)
    ]

    return (
        selected.set_index("scenario")
        .loc[configurations]
        .reset_index()
    )


def get_candidate_comparison(
    tests,
    traffic,
    alternative,
    metric="p99_latency_ms"
):

    candidate = "upgrade_B"

    selected = tests[
        (tests["traffic_scenario"] == traffic)
        & (tests["metric"] == metric)
        & (
            (
                (tests["scenario_x"] == alternative)
                & (tests["scenario_y"] == candidate)
            )
            |
            (
                (tests["scenario_x"] == candidate)
                & (tests["scenario_y"] == alternative)
            )
        )
    ]

    assert len(selected) == 1

    row = selected.iloc[0].copy()

    # Orient all differences as alternative minus B.
    # Positive differences indicate lower latency for B.

    if row["scenario_x"] == candidate:

        lower = row["ci_lower"]
        upper = row["ci_upper"]

        row["mean_difference"] *= -1
        row["ci_lower"] = -upper
        row["ci_upper"] = -lower

    return row


# ============================================================
# Figure 1. Normal-traffic upgrade performance
# ============================================================

def plot_upgrade_performance(data):

    metrics = [
        (
            "throughput_packets_per_second",
            "Throughput",
            "Packets/s",
            False
        ),
        (
            "mean_latency_ms",
            "Mean latency",
            "Latency (ms, log scale)",
            True
        ),
        (
            "p99_latency_ms",
            "P99 latency",
            "Latency (ms, log scale)",
            True
        )
    ]

    fig, axes = plt.subplots(
        1, 3,
        figsize=(14, 4.8),
        constrained_layout=True
    )

    raw = data["network"]
    raw = raw[raw["traffic_scenario"] == "normal"]

    for ax, (metric, title, ylabel, log_scale) in zip(
        axes, metrics
    ):

        selected = select_ci(
            data["network_ci"],
            "normal",
            metric,
            CONFIGURATIONS
        )

        for i, row in selected.iterrows():

            scenario = row["scenario"]

            values = raw.loc[
                raw["scenario"] == scenario,
                metric
            ].to_numpy()

            jitter = np.linspace(-0.12, 0.12, len(values))

            ax.scatter(
                i + jitter,
                values,
                color=COLORS[scenario],
                alpha=0.35,
                s=18,
                zorder=2
            )

            ax.errorbar(
                i,
                row["mean"],
                yerr=[
                    [row["mean"] - row["ci_lower"]],
                    [row["ci_upper"] - row["mean"]]
                ],
                fmt=MARKERS[scenario],
                color=COLORS[scenario],
                markersize=8,
                capsize=4,
                linewidth=2,
                zorder=3
            )

        if log_scale:

            assert (selected["ci_lower"] > 0).all()

            ax.set_yscale("log")
            format_log_axis(ax)

        ax.set_xticks(range(5))
        ax.set_xticklabels([
            LABELS[s] for s in CONFIGURATIONS
        ])

        ax.set_title(title)
        ax.set_ylabel(ylabel)

        add_grid(ax)

    fig.suptitle(
        "Network Performance under Normal Traffic"
    )

    fig.supxlabel(
        "Small points: individual replications; "
        "large markers: mean and 95% CI",
        fontsize=9
    )

    save_figure(fig, FIGURE_NAMES[0])


# ============================================================
# Figure 2. Paired P99 differences
# ============================================================

def plot_paired_differences(data):

    alternatives = [
        "upgrade_A",
        "upgrade_C",
        "upgrade_D"
    ]

    fig, ax = plt.subplots(
        figsize=(8.5, 4.8),
        constrained_layout=True
    )

    rows = []

    for alternative in alternatives:

        row = get_candidate_comparison(
            data["tests"],
            "normal",
            alternative
        )

        rows.append(row)

    ax.axvline(
        0,
        color="#555555",
        linestyle="--",
        linewidth=1.2
    )

    for i, (alternative, row) in enumerate(
        zip(alternatives, rows)
    ):

        mean = row["mean_difference"]

        ax.errorbar(
            mean,
            i,
            xerr=[
                [mean - row["ci_lower"]],
                [row["ci_upper"] - mean]
            ],
            fmt="D",
            color=COLORS["upgrade_B"],
            capsize=5,
            markersize=8,
            linewidth=2
        )

        ax.annotate(
            f"Holm p = {row['p_value_holm']:.4f}",
            (mean, i),
            xytext=(0, 13),
            textcoords="offset points",
            ha="center",
            fontsize=9
        )

    ax.set_yticks(range(3))
    ax.set_yticklabels([
        f"{LABELS[s]} minus B" for s in alternatives
    ])

    ax.set_ylim(-0.6, 2.6)
    ax.invert_yaxis()

    upper = max(row["ci_upper"] for row in rows)

    ax.set_xlim(-5, upper * 1.2)

    ax.set_xlabel(
        "Paired P99 latency difference (ms)"
    )

    ax.set_title(
        "Configuration B versus Alternative Upgrades"
    )

    add_grid(ax, axis="x")

    fig.supxlabel(
        "Positive differences favor B. "
        "Intervals are individual 95% paired CIs.",
        fontsize=9
    )

    save_figure(fig, FIGURE_NAMES[1])


# ============================================================
# Figures 3 and 4. Traffic sensitivity
# ============================================================

def plot_latency_sensitivity(data, metric, title, filename):

    fig, axes = plt.subplots(
        1, 2,
        figsize=(13.5, 5.4),
        constrained_layout=True
    )

    for ax, scenarios, panel_title in [
        (
            axes[0],
            CONFIGURATIONS,
            "Baseline and upgrades"
        ),
        (
            axes[1],
            UPGRADES,
            "Upgrade configurations"
        )
    ]:

        offsets = np.linspace(
            -0.24, 0.24, len(scenarios)
        )

        for offset, scenario in zip(offsets, scenarios):

            selected = data["network_ci"]

            selected = selected[
                (selected["scenario"] == scenario)
                & (selected["metric"] == metric)
            ]

            selected = (
                selected.set_index("traffic_scenario")
                .loc[TRAFFIC_ORDER]
                .reset_index()
            )

            assert (selected["ci_lower"] > 0).all()

            ax.errorbar(
                np.arange(5) + offset,
                selected["mean"],
                yerr=confidence_errors(selected),
                fmt=MARKERS[scenario],
                color=COLORS[scenario],
                markersize=7,
                capsize=3,
                linewidth=1.5,
                label=LABELS[scenario],
                zorder=4 if scenario == "upgrade_B" else 3
            )

        ax.set_yscale("log")
        format_log_axis(ax)

        ax.set_xticks(range(5))
        ax.set_xticklabels(TRAFFIC_LABELS)

        ax.set_ylabel("Latency (ms, log scale)")
        ax.set_title(panel_title)

        ax.legend(
            loc="upper left",
            ncol=2
        )

        add_grid(ax)

    fig.suptitle(title)

    fig.supxlabel(
        "Traffic scenarios are categorical. "
        "Markers show means and 95% confidence intervals.",
        fontsize=9
    )

    save_figure(fig, filename)


# ============================================================
# Figure 5. Statistical significance heatmap
# ============================================================

def plot_significance_heatmap(data):

    alternatives = [
        "upgrade_A",
        "upgrade_C",
        "upgrade_D"
    ]

    matrix = np.zeros((5, 3), dtype=int)

    annotations = np.empty((5, 3), dtype=object)

    for i, traffic in enumerate(TRAFFIC_ORDER):

        for j, alternative in enumerate(alternatives):

            row = get_candidate_comparison(
                data["tests"],
                traffic,
                alternative
            )

            favors_b = row["mean_difference"] > 0

            if favors_b and row["p_value_holm_global"] < 0.05:

                matrix[i, j] = 2

            elif favors_b and row["p_value_holm"] < 0.05:

                matrix[i, j] = 1

            else:

                matrix[i, j] = 0

            p_value = row["p_value_holm"]

            annotations[i, j] = (
                "p < 0.0001"
                if p_value < 0.0001
                else f"p = {p_value:.4f}"
            )

    colors = [
        "#E5E7EB",
        "#E8B65D",
        "#16856B"
    ]

    cmap = ListedColormap(colors)

    norm = BoundaryNorm(
        [-0.5, 0.5, 1.5, 2.5],
        cmap.N
    )

    fig, ax = plt.subplots(
        figsize=(8.5, 5.8),
        constrained_layout=True
    )

    ax.imshow(
        matrix,
        cmap=cmap,
        norm=norm,
        aspect="auto"
    )

    for i in range(5):

        for j in range(3):

            ax.text(
                j,
                i,
                annotations[i, j],
                ha="center",
                va="center",
                fontsize=10,
                color="white" if matrix[i, j] == 2
                else "#222222"
            )

    ax.set_xticks(range(3))
    ax.set_xticklabels([
        f"B vs. {LABELS[s]}" for s in alternatives
    ])

    ax.set_yticks(range(5))
    ax.set_yticklabels([
        label.replace("\n", " ")
        for label in TRAFFIC_LABELS
    ])

    ax.set_title(
        "Statistical Evidence Supporting Configuration B"
    )

    ax.legend(
        handles=[
            Patch(
                facecolor=colors[2],
                label="Significant after global Holm correction"
            ),
            Patch(
                facecolor=colors[1],
                label="Significant within traffic only"
            ),
            Patch(
                facecolor=colors[0],
                label="Superiority of B not established"
            )
        ],
        loc="upper center",
        bbox_to_anchor=(0.5, -0.10),
        fontsize=9
    )

    fig.supxlabel(
        "Cell values: within-traffic Holm-adjusted p-values.",
        fontsize=9
    )

    save_figure(fig, FIGURE_NAMES[4])


# ============================================================
# Figure 6. Bottleneck migration heatmap
# ============================================================

def plot_bottleneck_migration(data):

    table = data["bottlenecks"]

    matrix = table.pivot(
        index="traffic_scenario",
        columns="scenario",
        values="waiting_bottleneck_node"
    ).loc[
        TRAFFIC_ORDER,
        CONFIGURATIONS
    ].to_numpy(dtype=int)

    waiting = table.pivot(
        index="traffic_scenario",
        columns="scenario",
        values="max_waiting_time_ms"
    ).loc[
        TRAFFIC_ORDER,
        CONFIGURATIONS
    ].to_numpy()

    assert np.isin(matrix, range(1, 8)).all()

    node_colors = [
        "#C44E52",
        "#8172B3",
        "#64B5CD",
        "#55A868",
        "#4C72B0",
        "#DD8452",
        "#937860"
    ]

    cmap = ListedColormap(node_colors)

    norm = BoundaryNorm(
        np.arange(0.5, 8.0, 1),
        cmap.N
    )

    fig, ax = plt.subplots(
        figsize=(10, 6),
        constrained_layout=True
    )

    ax.imshow(
        matrix,
        cmap=cmap,
        norm=norm,
        aspect="auto"
    )

    for i in range(5):

        for j in range(5):

            ax.text(
                j,
                i,
                f"N{matrix[i, j]}\n"
                f"{waiting[i, j]:.2f} ms",
                ha="center",
                va="center",
                fontsize=9,
                color="white",
                fontweight="bold"
            )

    ax.set_xticks(range(5))
    ax.set_xticklabels([
        LABELS[s] for s in CONFIGURATIONS
    ])

    ax.set_yticks(range(5))
    ax.set_yticklabels([
        label.replace("\n", " ")
        for label in TRAFFIC_LABELS
    ])

    ax.set_title(
        "Waiting-Time Bottleneck Migration"
    )

    handles = [
        Patch(
            facecolor=node_colors[node_id - 1],
            label=f"N{node_id}: {NODE_LABELS[node_id]}"
        )
        for node_id in sorted(np.unique(matrix))
    ]

    ax.legend(
        handles=handles,
        loc="upper center",
        bbox_to_anchor=(0.5, -0.10),
        ncol=2
    )

    fig.supxlabel(
        "Each cell identifies the node with the largest "
        "mean waiting time.",
        fontsize=9
    )

    save_figure(fig, FIGURE_NAMES[5])


# ============================================================
# Figure 7. Node-level waiting time
# ============================================================

def plot_node_waiting_time(data):

    fig, axes = plt.subplots(
        1, 2,
        figsize=(13.5, 5.5),
        constrained_layout=True
    )

    scenarios = [
        "baseline",
        "upgrade_A",
        "upgrade_B"
    ]

    for ax, traffic, title in [
        (axes[0], "normal", "Normal traffic"),
        (axes[1], "high", "High traffic")
    ]:

        offsets = [-0.23, 0, 0.23]

        for offset, scenario in zip(offsets, scenarios):

            selected = data["nodes_ci"]

            selected = selected[
                (selected["traffic_scenario"] == traffic)
                & (selected["scenario"] == scenario)
                & (selected["metric"] == "mean_waiting_time_ms")
            ].sort_values("node_id")

            assert len(selected) == 7

            ax.errorbar(
                selected["node_id"].to_numpy() + offset,
                selected["mean"],
                yerr=confidence_errors(selected),
                fmt=MARKERS[scenario],
                color=COLORS[scenario],
                markersize=7,
                capsize=3,
                linewidth=1.5,
                label=LABELS[scenario]
            )

        # Symmetric logarithmic scaling retains zero values
        # and avoids silently clipping negative CI bounds.

        ax.set_yscale("symlog", linthresh=0.1)

        ax.set_xticks(range(1, 8))
        ax.set_xticklabels([
            f"N{i}" for i in range(1, 8)
        ])

        ax.set_title(title)
        ax.set_xlabel("Processing node")

        ax.set_ylabel(
            "Mean waiting time (ms, symlog scale)"
        )

        ax.legend()
        add_grid(ax)

    fig.suptitle(
        "Node-Level Waiting Time before and after Upgrades"
    )

    fig.supxlabel(
        "Markers show means and 95% CIs. "
        "The scale is linear near zero and logarithmic elsewhere.",
        fontsize=9
    )

    save_figure(fig, FIGURE_NAMES[6])


# ============================================================
# Figure 8. Mean-tail latency trade-off
# ============================================================

def plot_latency_tradeoff(data):

    fig, axes = plt.subplots(
        1, 2,
        figsize=(12.5, 5.5),
        constrained_layout=True
    )

    for ax, traffic, title in [
        (
            axes[0],
            "moderate_high",
            "Moderate-high traffic"
        ),
        (
            axes[1],
            "high",
            "High traffic"
        )
    ]:

        mean_ci = select_ci(
            data["network_ci"],
            traffic,
            "mean_latency_ms",
            UPGRADES
        )

        p99_ci = select_ci(
            data["network_ci"],
            traffic,
            "p99_latency_ms",
            UPGRADES
        )

        for i, scenario in enumerate(UPGRADES):

            x = mean_ci.iloc[i]
            y = p99_ci.iloc[i]

            ax.errorbar(
                x["mean"],
                y["mean"],
                xerr=[
                    [x["mean"] - x["ci_lower"]],
                    [x["ci_upper"] - x["mean"]]
                ],
                yerr=[
                    [y["mean"] - y["ci_lower"]],
                    [y["ci_upper"] - y["mean"]]
                ],
                fmt=MARKERS[scenario],
                color=COLORS[scenario],
                markersize=9,
                capsize=4,
                linewidth=1.5,
                alpha=1.0 if scenario == "upgrade_B"
                else 0.8,
                label=LABELS[scenario]
            )

            ax.annotate(
                LABELS[scenario],
                (x["mean"], y["mean"]),
                xytext=(7, 8),
                textcoords="offset points",
                fontsize=10,
                fontweight="bold"
            )

        ax.set_xlabel("Mean latency (ms)")
        ax.set_ylabel("P99 latency (ms)")
        ax.set_title(title)

        add_grid(ax, axis="both")

        ax.legend()

    fig.suptitle(
        "Mean versus Tail Latency Trade-off"
    )

    fig.supxlabel(
        "Lower values on both axes are preferable. "
        "Error bars are marginal 95% CIs, not joint regions.",
        fontsize=9
    )

    save_figure(fig, FIGURE_NAMES[7])


# ============================================================
# Figure 9. Throughput under traffic variation
# ============================================================

def plot_throughput_sensitivity(data):

    fig, axes = plt.subplots(
        1, 2,
        figsize=(13.5, 5.5),
        constrained_layout=True
    )

    theoretical_rates = np.array([
        450, 600, 675, 750, 675
    ])

    ax = axes[0]

    ax.scatter(
        np.arange(5),
        theoretical_rates,
        marker="_",
        s=450,
        linewidth=2.5,
        color="#222222",
        label="Expected arrival rate",
        zorder=5
    )

    for offset, scenario in zip(
        np.linspace(-0.25, 0.25, 5),
        CONFIGURATIONS
    ):

        selected = data["network_ci"]

        selected = selected[
            (selected["scenario"] == scenario)
            & (
                selected["metric"]
                == "throughput_packets_per_second"
            )
        ].set_index(
            "traffic_scenario"
        ).loc[TRAFFIC_ORDER].reset_index()

        ax.errorbar(
            np.arange(5) + offset,
            selected["mean"],
            yerr=confidence_errors(selected),
            fmt=MARKERS[scenario],
            color=COLORS[scenario],
            markersize=6,
            capsize=3,
            linewidth=1.5,
            label=LABELS[scenario]
        )

    ax.set_xticks(range(5))
    ax.set_xticklabels(TRAFFIC_LABELS)
    ax.set_ylabel("Throughput (packets/s)")
    ax.set_title("Observed throughput")
    ax.legend(ncol=2)

    add_grid(ax)

    ax = axes[1]

    # Replication-level departure-to-arrival ratio.
    # This is a finite-window count ratio, not a delivery rate.

    network = data["network"].copy()

    assert (network["observation_arrivals"] > 0).all()

    network["departure_arrival_ratio_pct"] = (
        100
        * network["observation_departures"]
        / network["observation_arrivals"]
    )

    summary = network.groupby([
        "traffic_scenario", "scenario"
    ])["departure_arrival_ratio_pct"].mean()

    for offset, scenario in zip(
        [-0.23, 0, 0.23],
        ["baseline", "upgrade_A", "upgrade_B"]
    ):

        values = [
            summary.loc[(traffic, scenario)]
            for traffic in TRAFFIC_ORDER
        ]

        ax.bar(
            np.arange(5) + offset,
            values,
            width=0.21,
            color=COLORS[scenario],
            label=LABELS[scenario]
        )

    ax.axhline(
        100,
        color="#555555",
        linestyle="--",
        linewidth=1
    )

    ax.set_xticks(range(5))
    ax.set_xticklabels(TRAFFIC_LABELS)

    ax.set_ylabel("Departures / arrivals (%)")
    ax.set_title("Observation-window count ratio")

    ax.legend(
        loc="upper center",
        bbox_to_anchor=(0.5, -0.18),
        ncol=3
    )
    add_grid(ax)

    fig.suptitle(
        "Throughput Performance across Traffic Conditions"
    )

    fig.supxlabel(
        "The count ratio can exceed 100% due to initial "
        "population and does not measure packet loss.",
        fontsize=9
    )

    save_figure(fig, FIGURE_NAMES[8])


# ============================================================
# Figure 10. CRN variance reduction
# ============================================================

def plot_crn_variance_reduction(data):

    tests = data["tests"]

    fig, axes = plt.subplots(
        1, 2,
        figsize=(14, 6),
        constrained_layout=True
    )

    pairs = [
        ("upgrade_A", "upgrade_B"),
        ("upgrade_A", "upgrade_C"),
        ("upgrade_A", "upgrade_D"),
        ("upgrade_B", "upgrade_C"),
        ("upgrade_B", "upgrade_D"),
        ("upgrade_C", "upgrade_D")
    ]

    for ax, metric, title in [
        (
            axes[0],
            "mean_latency_ms",
            "Mean latency"
        ),
        (
            axes[1],
            "p99_latency_ms",
            "P99 latency"
        )
    ]:

        for i, traffic in enumerate(TRAFFIC_ORDER):

            selected = tests[
                (tests["traffic_scenario"] == traffic)
                & (tests["metric"] == metric)
            ]

            for j, (x, y) in enumerate(pairs):

                row = selected[
                    (selected["scenario_x"] == x)
                    & (selected["scenario_y"] == y)
                ]

                assert len(row) == 1

                value = row.iloc[0][
                    "variance_reduction_pct"
                ]

                if not np.isfinite(value):
                    continue

                offset = (j - 2.5) * 0.085

                ax.scatter(
                    i + offset,
                    value,
                    color="#16856B" if value >= 0
                    else "#C44E52",
                    marker="o" if value >= 0 else "v",
                    s=38,
                    alpha=0.85,
                    zorder=3
                )

        ax.axhline(
            0,
            color="#555555",
            linestyle="--",
            linewidth=1.2
        )

        ax.set_xticks(range(5))
        ax.set_xticklabels(TRAFFIC_LABELS)

        ax.set_title(title)

        ax.set_ylabel(
            "Estimated variance reduction (%)"
        )

        add_grid(ax)

        ax.legend(
            handles=[
                Patch(
                    facecolor="#16856B",
                    label="Nonnegative reduction"
                ),
                Patch(
                    facecolor="#C44E52",
                    label="Variance increase"
                )
            ]
        )

    fig.suptitle(
        "Effectiveness of Common Random Numbers"
    )

    fig.supxlabel(
        "Each point represents one upgrade pair. "
        "Negative values indicate estimated variance increases.",
        fontsize=9
    )

    save_figure(fig, FIGURE_NAMES[9])


# ============================================================
# 4. Output verification
# ============================================================

def verify_figures():

    print("\nFIGURE OUTPUT VERIFICATION\n")

    verified = 0

    for filename in FIGURE_NAMES:

        for extension in ["png", "pdf"]:

            path = FIGURE_DIR / f"{filename}.{extension}"

            assert path.exists(), (
                f"Missing output: {path}"
            )

            assert path.stat().st_size > 0, (
                f"Empty output: {path}"
            )

            with path.open("rb") as file:

                signature = file.read(8)

            if extension == "png":

                assert signature == b"\x89PNG\r\n\x1a\n"

            else:

                assert signature.startswith(b"%PDF-")

            size_kb = path.stat().st_size / 1024

            print(
                f"{path.name}: "
                f"{size_kb:.1f} KB - PASS"
            )

            verified += 1

    assert verified == 20

    print(f"\nFigure files verified: {verified}/20")
    print("All optimization figures generated successfully.")


# ============================================================
# Main execution
# ============================================================

def main():

    print("=" * 70)
    print("OPTIMIZATION RESULTS VISUALIZATION")
    print("=" * 70)

    data = load_data()

    print("\nGENERATING FIGURES\n")

    plot_upgrade_performance(data)

    plot_paired_differences(data)

    plot_latency_sensitivity(
        data,
        "p99_latency_ms",
        "P99 Latency across Traffic Conditions",
        FIGURE_NAMES[2]
    )

    plot_latency_sensitivity(
        data,
        "mean_latency_ms",
        "Mean Latency across Traffic Conditions",
        FIGURE_NAMES[3]
    )

    plot_significance_heatmap(data)

    plot_bottleneck_migration(data)

    plot_node_waiting_time(data)

    plot_latency_tradeoff(data)

    plot_throughput_sensitivity(data)

    plot_crn_variance_reduction(data)

    verify_figures()


if __name__ == "__main__":
    main()
