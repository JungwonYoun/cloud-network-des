"""
Visualize statistical routing verification results.
"""

from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt


INPUT_FILE = Path(
    "results/tables/routing_verification.csv"
)

OUTPUT_DIR = Path("results/figures")


def main():

    results = pd.read_csv(INPUT_FILE)

    labels = [
        "Node 2 to Node 3",
        "Node 2 to Node 6",
        "Node 3 to Node 4",
        "Node 3 to Node 5",
        "CPU Path",
        "GPU Path",
        "Quarantine Path"
    ]

    # Convert probability differences into
    # percentage points.
    differences = (
        results["observed_probability"]
        - results["expected_probability"]
    ) * 100

    fig, ax = plt.subplots(
        figsize=(9, 5)
    )

    positions = range(len(labels))

    ax.barh(
        positions,
        differences,
        alpha=0.8
    )

    ax.axvline(
        x=0,
        linestyle="--",
        color="black",
        label="Theoretical probability"
    )

    ax.set_yticks(positions)
    ax.set_yticklabels(labels)
    ax.invert_yaxis()

    ax.set_xlabel(
        "Observed - Theoretical Probability "
        "(percentage points)"
    )

    ax.set_title(
        "Network Routing Probability Verification"
    )

    ax.set_xlim(-0.12, 0.12)

    ax.grid(
        axis="x",
        alpha=0.3
    )

    ax.legend()

    fig.tight_layout()

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    fig.savefig(
        OUTPUT_DIR / "routing_verification.png",
        dpi=300,
        bbox_inches="tight"
    )

    fig.savefig(
        OUTPUT_DIR / "routing_verification.pdf",
        bbox_inches="tight"
    )

    plt.close(fig)

    print("Routing verification figures saved.")


if __name__ == "__main__":

    main()
