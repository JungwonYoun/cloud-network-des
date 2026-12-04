"""
Visualization of NHPP arrival process verification.
"""

from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from src.config import (
    ARRIVAL_CONFIG,
    OBSERVATION_TIME
)


INPUT_DIR = Path("results/tables")
OUTPUT_DIR = Path("results/figures")


def save_figure(fig, filename):

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    fig.tight_layout()

    fig.savefig(
        OUTPUT_DIR / f"{filename}.png",
        dpi=300,
        bbox_inches="tight"
    )

    fig.savefig(
        OUTPUT_DIR / f"{filename}.pdf",
        bbox_inches="tight"
    )

    plt.close(fig)


# ==================================================
# 1. ARRIVAL RATE FUNCTION
# ==================================================

def plot_arrival_rate():

    times = np.linspace(
        0,
        OBSERVATION_TIME,
        1000
    )

    min_rate = ARRIVAL_CONFIG["min_rate"]
    peak_rate = ARRIVAL_CONFIG["peak_rate"]

    rates = (
        min_rate
        + (peak_rate - min_rate)
        * np.sin(
            np.pi * times / OBSERVATION_TIME
        ) ** 2
    )

    fig, ax = plt.subplots(figsize=(8, 4.5))

    ax.plot(
        times / 1000,
        rates * 1000,
        linewidth=2,
        label="Arrival intensity"
    )

    ax.axhline(
        y=750,
        linestyle="--",
        label="Node 1 nominal capacity"
    )

    ax.set_xlabel("Observation time (seconds)")
    ax.set_ylabel("Arrival rate (packets/second)")

    ax.set_title(
        "Baseline NHPP Arrival Rate Function"
    )

    ax.set_xlim(0, OBSERVATION_TIME / 1000)
    ax.set_ylim(bottom=0)

    ax.grid(alpha=0.3)
    ax.legend()

    save_figure(
        fig,
        "nhpp_arrival_rate"
    )


# ==================================================
# 2. INTERVAL COUNT VERIFICATION
# ==================================================

def plot_interval_verification():

    results = pd.read_csv(
        INPUT_DIR / "nhpp_interval_verification.csv"
    )

    positions = np.arange(len(results))

    means = results["sample_mean"].to_numpy()

    expected = results[
        "theoretical_mean"
    ].to_numpy()

    lower = results[
        "mean_ci_lower"
    ].to_numpy()

    upper = results[
        "mean_ci_upper"
    ].to_numpy()

    errors = np.array([
        means - lower,
        upper - means
    ])

    labels = [
        f"{start:g}-{end:g}"
        for start, end in zip(
            results["start_seconds"],
            results["end_seconds"]
        )
    ]

    fig, ax = plt.subplots(figsize=(9, 5))

    ax.bar(
        positions,
        expected,
        alpha=0.4,
        label="Theoretical mean"
    )

    ax.errorbar(
        positions,
        means,
        yerr=errors,
        fmt="o",
        capsize=5,
        label="Sample mean and 95% CI"
    )

    ax.set_xticks(positions)
    ax.set_xticklabels(labels)

    ax.set_xlabel("Time interval (seconds)")
    ax.set_ylabel("Arrival count")

    ax.set_title(
        "NHPP Interval Arrival Count Verification"
    )

    ax.grid(axis="y", alpha=0.3)
    ax.legend()

    save_figure(
        fig,
        "nhpp_interval_verification"
    )


# ==================================================
# 3. CORRELATION HEATMAP
# ==================================================

def plot_correlation_matrix():

    correlations = pd.read_csv(
        INPUT_DIR / "nhpp_interval_correlations.csv",
        index_col=0
    )

    values = correlations.to_numpy()

    labels = [
        f"I{i + 1}"
        for i in range(len(correlations))
    ]

    fig, ax = plt.subplots(figsize=(7, 6))

    image = ax.imshow(
        values,
        cmap="coolwarm",
        vmin=-1,
        vmax=1
    )

    ax.set_xticks(range(len(labels)))
    ax.set_yticks(range(len(labels)))

    ax.set_xticklabels(labels)
    ax.set_yticklabels(labels)

    for i in range(len(labels)):

        for j in range(len(labels)):

            ax.text(
                j,
                i,
                f"{values[i, j]:.2f}",
                ha="center",
                va="center",
                color=(
                    "white"
                    if abs(values[i, j]) > 0.6
                    else "black"
                )
            )

    fig.colorbar(
        image,
        ax=ax,
        label="Pearson correlation"
    )

    ax.set_title(
        "NHPP Interval Arrival Count Correlations"
    )

    save_figure(
        fig,
        "nhpp_interval_correlations"
    )


# ==================================================
# 4. MAIN
# ==================================================

def main():

    plot_arrival_rate()

    plot_interval_verification()

    plot_correlation_matrix()

    print("NHPP verification figures saved.")


if __name__ == "__main__":

    main()
