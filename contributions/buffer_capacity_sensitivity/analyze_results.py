"""Summarize paired buffer-capacity sensitivity results and create a plot."""

from pathlib import Path
import sys

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

RESULTS_DIR = Path(__file__).resolve().parent / "results"
INPUT = RESULTS_DIR / "buffer_capacity_replications.csv"
METRICS = [
    "mean_latency_ms",
    "p99_latency_ms",
    "throughput_packets_per_second",
    "node3_average_queue_length",
    "node3_blocking_probability",
    "node2_mean_blocking_time_ms",
    "node3_utilization",
]


def analyze(input_path: Path = INPUT) -> tuple[pd.DataFrame, pd.DataFrame]:
    data = pd.read_csv(input_path)
    required = {"scenario", "replication", *METRICS}
    missing = required.difference(data.columns)
    if missing:
        raise ValueError(f"Missing required columns: {sorted(missing)}")

    wide = data.pivot(index="replication", columns="scenario", values=METRICS)
    summaries = []
    comparisons = []

    for metric in METRICS:
        for scenario in ("total_system", "waiting_buffer"):
            values = wide[metric][scenario].dropna().to_numpy(dtype=float)
            n = len(values)
            mean = float(np.mean(values))
            sem = stats.sem(values)
            critical = stats.t.ppf(0.975, df=n - 1)
            summaries.append({
                "metric": metric,
                "scenario": scenario,
                "n": n,
                "mean": mean,
                "std": float(np.std(values, ddof=1)),
                "ci95_lower": mean - critical * sem,
                "ci95_upper": mean + critical * sem,
            })

        paired = wide[metric].dropna(subset=["total_system", "waiting_buffer"])
        baseline = paired["total_system"].to_numpy(dtype=float)
        alternative = paired["waiting_buffer"].to_numpy(dtype=float)
        difference = alternative - baseline
        n = len(difference)
        mean_diff = float(np.mean(difference))
        sem_diff = stats.sem(difference)
        critical = stats.t.ppf(0.975, df=n - 1)
        test = stats.ttest_rel(alternative, baseline)
        comparisons.append({
            "metric": metric,
            "n_pairs": n,
            "mean_difference_waiting_minus_total": mean_diff,
            "ci95_lower": mean_diff - critical * sem_diff,
            "ci95_upper": mean_diff + critical * sem_diff,
            "t_statistic": float(test.statistic),
            "p_value": float(test.pvalue),
        })

    summary_df = pd.DataFrame(summaries)
    comparison_df = pd.DataFrame(comparisons)
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    summary_df.to_csv(RESULTS_DIR / "buffer_capacity_summary.csv", index=False)
    comparison_df.to_csv(RESULTS_DIR / "buffer_capacity_paired_tests.csv", index=False)

    # Compact visual comparison of the two capacity assumptions.
    latency = summary_df[summary_df["metric"].isin(["mean_latency_ms", "p99_latency_ms"])]
    fig, ax = plt.subplots(figsize=(8, 5))
    labels = ["Mean latency", "P99 latency"]
    x = np.arange(len(labels))
    width = 0.34
    for offset, scenario, label in [(-width / 2, "total_system", "K=15 total system"),
                                    (width / 2, "waiting_buffer", "K=15 waiting spaces")]:
        subset = latency[latency["scenario"] == scenario].set_index("metric")
        means = [subset.loc["mean_latency_ms", "mean"], subset.loc["p99_latency_ms", "mean"]]
        lower = [subset.loc[m, "mean"] - subset.loc[m, "ci95_lower"] for m in ("mean_latency_ms", "p99_latency_ms")]
        upper = [subset.loc[m, "ci95_upper"] - subset.loc[m, "mean"] for m in ("mean_latency_ms", "p99_latency_ms")]
        ax.bar(x + offset, means, width, label=label, yerr=[lower, upper], capsize=4)
    ax.set_xticks(x, labels)
    ax.set_ylabel("Latency (ms)")
    ax.set_title("Node 3 buffer-capacity interpretation sensitivity")
    ax.legend()
    ax.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    fig.savefig(RESULTS_DIR / "buffer_capacity_latency.png", dpi=180)
    plt.close(fig)

    print("\nSummary (means and 95% confidence intervals):")
    print(summary_df.to_string(index=False))
    print("\nPaired t-tests (waiting_buffer minus total_system):")
    print(comparison_df.to_string(index=False))
    return summary_df, comparison_df


if __name__ == "__main__":
    analyze()
