# Node 3 Buffer Capacity Sensitivity Study

This is an **isolated contribution**. It adds no changes to the existing `src/`, `experiments/`, or `tests/` project files.

## Research question

How sensitive are network performance results to the interpretation of Node 3's configured capacity `K = 15`?

- `total_system` (assignment baseline): 15 packets total, including 4 in service and up to 11 waiting.
- `waiting_buffer` (alternative sensitivity case): 15 waiting spaces, plus up to 4 packets in service (19 total).

The assignment's stated total-capacity interpretation remains the baseline. The second case is a what-if comparison, not a correction to the assignment.

## Method

- Keep the network topology, routing, traffic rates, service distributions, warm-up, and observation duration unchanged.
- Run the two scenarios with the same seed for each replication (`use_crn=True`) to create paired comparisons.
- Default to the project's 8 replications, 3,000 ms warm-up, and 48,000 ms observation period.
- Drain the system after observation and check packet conservation, complete drainage, and complete latency samples.
- Report replication-level metrics, 95% t confidence intervals, and paired t-tests.

## Run from the repository root

```bash
python -m contributions.buffer_capacity_sensitivity.run_experiment
python -m contributions.buffer_capacity_sensitivity.analyze_results
```

For a quick smoke test:

```bash
python -m contributions.buffer_capacity_sensitivity.run_experiment --replications 2 --warmup 100 --observation 1000
python -m contributions.buffer_capacity_sensitivity.analyze_results
```

The smoke-test results are for checking that the workflow runs; use the default full settings for report-quality results.

## Outputs

Created under `contributions/buffer_capacity_sensitivity/results/`:

- `buffer_capacity_replications.csv`
- `buffer_capacity_summary.csv`
- `buffer_capacity_paired_tests.csv`
- `buffer_capacity_latency.png`

## Interpretation

The paired difference is calculated as `waiting_buffer - total_system`. A positive latency difference means the alternative waiting-buffer interpretation produced higher latency; a negative value means lower latency. Interpret p-values together with the estimated difference and its 95% confidence interval. Do not claim one interpretation is universally better from a single metric.

## Main contribution: capacity sweep

The primary experiment is `run_capacity_sweep.py`. It keeps the assignment's **total-system** interpretation and varies Node 3's total capacity across `K = 4, 6, 8, 11, 15, 20, 25`. It runs both nominal traffic and a high-traffic stress case. Each capacity uses the same seed within a replication, enabling paired comparisons against the assignment baseline `K=15`.

Run the full study and analysis:

```bash
python -m contributions.buffer_capacity_sensitivity.run_capacity_sweep
python -m contributions.buffer_capacity_sensitivity.analyze_capacity_sweep
```

The full study uses the configured 8 replications, 3,000 ms warm-up, and 48,000 ms observation duration. Use this full run—not the short smoke test—for report conclusions. The earlier `run_experiment.py` is an optional secondary comparison of the two documented capacity interpretations.
