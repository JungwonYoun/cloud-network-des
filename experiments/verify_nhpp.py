"""
Statistical verification of NHPP arrival generation.

Compares empirical arrival counts with theoretical
Poisson process properties across independent replications.
"""

import math
from pathlib import Path

import numpy as np
import pandas as pd

from scipy.stats import t, chi2

from src.arrivals import NHPPArrivalGenerator
from src.distributions import RandomStreams
from src.config import ARRIVAL_CONFIG, OBSERVATION_TIME


# ==================================================
# 1. EXPERIMENT SETTINGS
# ==================================================

NUM_REPLICATIONS = 100
BASE_SEED = 42

MIN_RATE = ARRIVAL_CONFIG["min_rate"]
PEAK_RATE = ARRIVAL_CONFIG["peak_rate"]

NUM_INTERVALS = 8
CONFIDENCE_LEVEL = 0.95

OUTPUT_DIR = Path("results/tables")


# ==================================================
# 2. THEORETICAL ARRIVAL COUNTS
# ==================================================

def cumulative_intensity(time):

    average_rate = (
        MIN_RATE + PEAK_RATE
    ) / 2.0

    amplitude = (
        PEAK_RATE - MIN_RATE
    )

    return (
        average_rate * time
        - amplitude * OBSERVATION_TIME
        / (4.0 * math.pi)
        * math.sin(
            2.0 * math.pi * time
            / OBSERVATION_TIME
        )
    )


def expected_interval_counts(edges):

    return np.array([
        cumulative_intensity(end)
        - cumulative_intensity(start)

        for start, end in zip(
            edges[:-1],
            edges[1:]
        )
    ])


# ==================================================
# 3. INDEPENDENT REPLICATIONS
# ==================================================

def run_replications(edges):

    records = []

    for replication in range(NUM_REPLICATIONS):

        seed = BASE_SEED + replication

        streams = RandomStreams(seed=seed)

        generator = NHPPArrivalGenerator(
            rng=streams.arrival,
            min_rate=MIN_RATE,
            peak_rate=PEAK_RATE,
            observation_time=OBSERVATION_TIME,
            warmup_time=0.0
        )

        arrivals = generator.generate_arrivals()

        interval_counts, _ = np.histogram(
            arrivals,
            bins=edges
        )

        assert sum(interval_counts) == len(arrivals)

        record = {
            "replication": replication + 1,
            "seed": seed,
            "total_arrivals": len(arrivals)
        }

        for i, count in enumerate(interval_counts):

            record[f"interval_{i + 1}"] = count

        records.append(record)

    return pd.DataFrame(records)


# ==================================================
# 4. STATISTICAL SUMMARY
# ==================================================

def summarize_counts(values, expected_mean):

    values = np.asarray(values)

    n = len(values)

    sample_mean = np.mean(values)

    sample_variance = np.var(
        values,
        ddof=1
    )

    sample_std = np.sqrt(sample_variance)

    alpha = 1.0 - CONFIDENCE_LEVEL

    critical_t = t.ppf(
        1.0 - alpha / 2.0,
        df=n - 1
    )

    margin = (
        critical_t
        * sample_std
        / np.sqrt(n)
    )

    ci_lower = sample_mean - margin
    ci_upper = sample_mean + margin

    # Approximate variance confidence interval.
    # Based on the normal approximation to
    # large Poisson arrival counts.
    variance_ci_lower = (
        (n - 1) * sample_variance
        / chi2.ppf(1.0 - alpha / 2.0, n - 1)
    )

    variance_ci_upper = (
        (n - 1) * sample_variance
        / chi2.ppf(alpha / 2.0, n - 1)
    )

    return {
        "theoretical_mean": expected_mean,
        "sample_mean": sample_mean,
        "mean_ci_lower": ci_lower,
        "mean_ci_upper": ci_upper,
        "theoretical_variance": expected_mean,
        "sample_variance": sample_variance,
        "variance_ci_lower": variance_ci_lower,
        "variance_ci_upper": variance_ci_upper,
        "sample_std": sample_std,
        "dispersion_index":
            sample_variance / sample_mean,
        "mean_relative_error_pct":
            abs(sample_mean - expected_mean)
            / expected_mean * 100,
        "mean_in_ci":
            ci_lower <= expected_mean <= ci_upper,
        "variance_in_ci":
            variance_ci_lower
            <= expected_mean
            <= variance_ci_upper
    }


# ==================================================
# 5. MAIN EXPERIMENT
# ==================================================

def main():

    edges = np.linspace(
        0.0,
        OBSERVATION_TIME,
        NUM_INTERVALS + 1
    )

    expected_counts = expected_interval_counts(
        edges
    )

    replications = run_replications(edges)

    total_summary = summarize_counts(
        replications["total_arrivals"],
        cumulative_intensity(OBSERVATION_TIME)
    )

    total_results = pd.DataFrame([
        total_summary
    ])

    interval_rows = []

    for i in range(NUM_INTERVALS):

        summary = summarize_counts(
            replications[f"interval_{i + 1}"],
            expected_counts[i]
        )

        summary["interval"] = i + 1

        summary["start_seconds"] = (
            edges[i] / 1000
        )

        summary["end_seconds"] = (
            edges[i + 1] / 1000
        )

        interval_rows.append(summary)

    interval_results = pd.DataFrame(
        interval_rows
    )

    interval_columns = [
        f"interval_{i + 1}"
        for i in range(NUM_INTERVALS)
    ]

    correlation_matrix = replications[
        interval_columns
    ].corr()

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    replications.to_csv(
        OUTPUT_DIR / "nhpp_replications.csv",
        index=False
    )

    total_results.to_csv(
        OUTPUT_DIR / "nhpp_total_verification.csv",
        index=False
    )

    interval_results.to_csv(
        OUTPUT_DIR / "nhpp_interval_verification.csv",
        index=False
    )

    correlation_matrix.to_csv(
        OUTPUT_DIR / "nhpp_interval_correlations.csv"
    )

    print("\nTOTAL ARRIVAL COUNT VERIFICATION\n")

    for key, value in total_summary.items():

        print(f"{key}: {value}")

    print("\nINTERVAL ARRIVAL COUNT VERIFICATION\n")

    display_columns = [
        "interval",
        "theoretical_mean",
        "sample_mean",
        "theoretical_variance",
        "sample_variance",
        "dispersion_index",
        "mean_in_ci",
        "variance_in_ci"
    ]

    print(
        interval_results[
            display_columns
        ].to_string(
            index=False,
            float_format=lambda x: f"{x:.4f}"
        )
    )

    print("\nINTERVAL CORRELATION MATRIX\n")

    print(
        correlation_matrix.to_string(
            float_format=lambda x: f"{x:.4f}"
        )
    )


if __name__ == "__main__":

    main()
