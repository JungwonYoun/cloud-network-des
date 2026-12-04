"""
Generate the M/M/1 statistical verification figure.
"""

from pathlib import Path

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt


ROOT_DIR = Path(__file__).resolve().parents[1]

INPUT_FILE = (
    ROOT_DIR / "results" / "tables"
    / "mm1_verification.csv"
)

OUTPUT_DIR = (
    ROOT_DIR / "results" / "figures"
)


def main():

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    df = pd.read_csv(INPUT_FILE)

    labels = [
        "Utilization",
        "Throughput",
        "Average Queue Length",
        "Average Number in System",
        "Mean Waiting Time",
        "Mean Service Time",
        "Mean Residence Time"
    ]

    # Normalize theoretical values to 100%.
    means = (
        df["simulation_mean"]
        / df["theoretical"]
        * 100
    )

    lower = (
        df["ci_lower"]
        / df["theoretical"]
        * 100
    )

    upper = (
        df["ci_upper"]
        / df["theoretical"]
        * 100
    )

    errors = np.array([
        means - lower,
        upper - means
    ])

    positions = np.arange(len(df))

    fig, ax = plt.subplots(
        figsize=(9, 5)
    )

    ax.errorbar(
        means,
        positions,
        xerr=errors,
        fmt="o",
        capsize=5,
        label="Simulation mean and 95% CI"
    )

    ax.axvline(
        x=100,
        linestyle="--",
        label="Theoretical value"
    )

    ax.set_yticks(positions)
    ax.set_yticklabels(labels)

    ax.invert_yaxis()

    ax.set_xlabel(
        "Percentage of Theoretical Value (%)"
    )

    ax.set_title(
        "M/M/1 Statistical Verification"
    )

    ax.grid(
        axis="x",
        alpha=0.25
    )

    ax.legend()

    fig.tight_layout()

    fig.savefig(
        OUTPUT_DIR / "mm1_verification.png",
        dpi=300,
        bbox_inches="tight"
    )

    fig.savefig(
        OUTPUT_DIR / "mm1_verification.pdf",
        bbox_inches="tight"
    )

    plt.close(fig)

    print("Verification figures saved to:")
    print(OUTPUT_DIR / "mm1_verification.png")
    print(OUTPUT_DIR / "mm1_verification.pdf")


if __name__ == "__main__":
    main()
