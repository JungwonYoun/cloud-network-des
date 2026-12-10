"""Analyze capacity-sweep replications using CIs and paired comparisons."""
from pathlib import Path
import pandas as pd
import numpy as np
from scipy import stats
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
INPUT = HERE / "results" / "buffer_capacity_sweep_replications.csv"
METRICS = ["mean_latency_ms", "p99_latency_ms", "throughput_packets_per_second",
           "node3_average_queue_length", "node3_blocking_probability",
           "node2_average_queue_length", "node3_utilization"]


def analyze(path: Path = INPUT):
    df = pd.read_csv(path)
    summary = []
    paired_rows = []
    for (traffic, k), group in df.groupby(["traffic_scenario", "capacity_k"]):
        for metric in METRICS:
            x = group[metric].dropna().to_numpy(float)
            n = len(x)
            mean = float(np.mean(x))
            half = float(stats.t.ppf(.975, n - 1) * stats.sem(x)) if n > 1 else float("nan")
            summary.append({"traffic_scenario": traffic, "capacity_k": k, "metric": metric,
                            "n": n, "mean": mean, "ci95_lower": mean-half, "ci95_upper": mean+half})

    summary_df = pd.DataFrame(summary)
    # Paired comparisons against the assignment baseline K=15, within each traffic scenario.
    for traffic, subset in df.groupby("traffic_scenario"):
        for k in sorted(subset.capacity_k.unique()):
            if k == 15:
                continue
            for metric in METRICS:
                wide = subset[subset.capacity_k.isin([15, k])].pivot(
                    index="replication", columns="capacity_k", values=metric
                ).dropna()
                if len(wide) < 2:
                    continue
                delta = wide[k].to_numpy(float) - wide[15].to_numpy(float)
                n = len(delta)
                half = stats.t.ppf(.975, n-1) * stats.sem(delta)
                test = stats.ttest_rel(wide[k], wide[15])
                paired_rows.append({"traffic_scenario": traffic, "comparison": f"K={k} minus K=15",
                                    "metric": metric, "n_pairs": n, "mean_difference": float(np.mean(delta)),
                                    "ci95_lower": float(np.mean(delta)-half),
                                    "ci95_upper": float(np.mean(delta)+half),
                                    "t_statistic": float(test.statistic), "p_value": float(test.pvalue)})

    paired_df = pd.DataFrame(paired_rows)
    out = HERE / "results"
    summary_df.to_csv(out / "buffer_capacity_sweep_summary.csv", index=False)
    paired_df.to_csv(out / "buffer_capacity_sweep_paired_tests.csv", index=False)

    for traffic in df.traffic_scenario.unique():
        sub = summary_df[(summary_df.traffic_scenario == traffic) &
                         (summary_df.metric.isin(["mean_latency_ms", "p99_latency_ms"]))]
        fig, ax = plt.subplots(figsize=(8, 5))
        for metric, label in [("mean_latency_ms", "Mean latency"), ("p99_latency_ms", "P99 latency")]:
            s = sub[sub.metric == metric].sort_values("capacity_k")
            ax.errorbar(s.capacity_k, s["mean"],
                        yerr=[s["mean"]-s["ci95_lower"], s["ci95_upper"]-s["mean"]],
                        marker="o", capsize=3, label=label)
        ax.set_xlabel("Node 3 total system capacity K (packets)")
        ax.set_ylabel("Latency (ms)")
        ax.set_title(f"Node 3 buffer capacity sensitivity — {traffic} traffic")
        ax.grid(alpha=.25)
        ax.legend()
        fig.tight_layout()
        fig.savefig(out / f"buffer_capacity_sweep_{traffic}.png", dpi=180)
        plt.close(fig)

    print("Saved summary, paired tests, and plots in", out)
    print(paired_df.to_string(index=False))
    return summary_df, paired_df


if __name__ == "__main__":
    analyze()
