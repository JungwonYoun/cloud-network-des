"""Quantitative evaluation of candidate warm-up periods."""

from pathlib import Path

import pandas as pd


TABLE_DIR = Path("results/tables")

INPUT_PATH = TABLE_DIR / "warmup_replication_means.csv"

REFERENCE_START = 10000
REFERENCE_END = 20000

INTERVALS = [
    (0, 500),
    (500, 1000),
    (1000, 2000),
    (2000, 3000),
    (3000, 5000),
    (5000, 10000)
]


def main():

    data = pd.read_csv(INPUT_PATH)

    metrics = ["network_population"] + [
        f"node_{i}_population"
        for i in range(1, 8)
    ]

    reference = data[
        (data["time_ms"] >= REFERENCE_START)
        & (data["time_ms"] < REFERENCE_END)
    ][metrics].mean()

    records = []

    for start, end in INTERVALS:

        current = data[
            (data["time_ms"] >= start)
            & (data["time_ms"] < end)
        ][metrics].mean()

        relative_difference = (
            (current - reference).abs()
            / reference
        ) * 100

        records.append({
            "interval_s": f"{start/1000}-{end/1000}",
            "network_mean": current["network_population"],
            "network_diff_pct": relative_difference[
                "network_population"
            ],
            "mean_node_diff_pct": relative_difference[
                metrics[1:]
            ].mean(),
            "max_node_diff_pct": relative_difference[
                metrics[1:]
            ].max()
        })

    results = pd.DataFrame(records)

    print("\nREFERENCE PERIOD: 10-20 seconds\n")
    print(reference.round(4).to_string())

    print("\nWARM-UP INTERVAL COMPARISON\n")
    print(results.round(4).to_string(index=False))

    results.to_csv(
        TABLE_DIR / "warmup_interval_comparison.csv",
        index=False
    )

    print("\nSelected warm-up duration: 3000 ms")
    print("Selection based on Welch plots and interval comparisons.")


if __name__ == "__main__":
    main()
