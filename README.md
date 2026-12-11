# Performance Modeling and Bottleneck Optimization of a Distributed Cloud Edge-to-Core Network Pipeline

**CSC 546 — Operations Research II**  
University of Victoria  
Fall 2026

---

## 1. Project Overview

This project develops a discrete-event simulation (DES) model
of a distributed cloud edge-to-core network pipeline to
evaluate network performance, identify processing bottlenecks,
and investigate resource allocation strategies.

The simulation is implemented from scratch in Python using
an event-driven architecture without relying on an external
discrete-event simulation framework.

The primary objective is to identify an effective allocation
of two additional processing resources that minimizes
end-to-end P99 latency.

The project integrates:

- Discrete-event simulation.
- Nonhomogeneous Poisson process (NHPP) arrival modeling.
- Multi-server queueing systems.
- Finite-capacity buffers and manufacturing blocking.
- Warm-up analysis using Welch's method.
- Independent simulation replications.
- Confidence interval estimation.
- Common random numbers (CRN).
- Paired statistical comparisons.
- Traffic sensitivity and robustness analysis.
- Bottleneck migration analysis.

---

## 2. Network Architecture

The network consists of eight nodes, including seven
processing nodes and one departure sink.

```mermaid
flowchart LR
    A[External Arrivals] --> N1[Node 1: Ingress Router]
    N1 --> N2[Node 2: DPI / Firewall]
    N2 -->|90%| N3[Node 3: Load Balancer]
    N2 -->|10%| N6[Node 6: Quarantine]
    N3 -->|60%| N4[Node 4: Compute A]
    N3 -->|40%| N5[Node 5: Compute B]
    N4 --> N7[Node 7: Database]
    N5 --> N7
    N6 --> N7
    N7 --> N8[Node 8: Departure Sink]
```

### Baseline Node Configuration

| Node | Function | Servers | Service Distribution |
|---|---|---:|---|
| 1 | Ingress Router | 3 | Log-normal: mean = 4 ms, SD = 1.2 ms |
| 2 | DPI / Firewall | 2 | Exponential: rate = 0.5/ms |
| 3 | Load Balancer | 4 | Triangular: min = 1, mode = 2, max = 4 ms |
| 4 | Compute Cluster A | 5 | Weibull: shape = 1.5, scale = 6 ms |
| 5 | Compute Cluster B | 3 | Erlang: shape = 3, mean = 8 ms |
| 6 | Security Quarantine | 1 | Gamma: shape = 2, scale = 5 ms |
| 7 | Database | 4 | Uniform: 2–5 ms |
| 8 | Departure Sink | — | No service |

Node 3 has a finite total system capacity of 15 packets.

Manufacturing blocking is implemented using a
blocking-after-service policy.

---

## 3. Simulation Model

### 3.1. Discrete-Event Simulation

The simulation engine includes:

- A future event list (FEL).
- A simulation clock.
- Packet entities.
- Arrival and service-completion events.
- Multi-server processing nodes.
- FIFO queues.
- Probabilistic packet routing.
- Finite-capacity management.
- Manufacturing blocking and unblocking.
- Time-weighted performance statistics.

The simulation uses milliseconds as its internal time unit.

### 3.2. Traffic Arrival Model

External packet arrivals follow a nonhomogeneous Poisson
process with a squared-sine intensity function:

$$
\lambda(t)=\lambda_{\min}
+(\lambda_{\max}-\lambda_{\min})
\sin^2\left(\frac{\pi t}{T}\right)
$$

where:

- $\lambda_{\min}$ is the background arrival rate.
- $\lambda_{\max}$ is the peak arrival rate.
- $T$ is the observation duration.

The observation period represents a compressed peak-hour
traffic pattern with gradually increasing and decreasing
traffic intensity.

### 3.3. Performance Metrics

The simulation collects the following metrics:

**Network-level metrics**

- Throughput.
- Mean end-to-end latency.
- P99 end-to-end latency.
- Node 3 blocking probability.
- Packet conservation.

**Node-level metrics**

- Server utilization.
- Server occupancy.
- Average queue length.
- Average number of packets in the system.
- Mean waiting time.
- Mean service time.
- Mean blocking time.
- Mean residence time.
- Node throughput.

Little's Law is evaluated for all seven processing nodes,
including finite-observation boundary corrections.

---

## 4. Experimental Design

### 4.1. Simulation Parameters

| Parameter | Value |
|---|---|
| Observation duration | 48,000 ms |
| Independent replications per condition | 8 |
| Main experiment seeds | 2000–2007 |
| Confidence level | 95% |
| Warm-up method | Welch's method |
| Warm-up duration | 3,000 or 5,000 ms |
| Additional resource budget | 2 servers |
| Primary optimization metric | P99 latency |
| Statistical comparison | Paired t-test |
| Multiple comparison correction | Holm method |
| Additional robustness test | Exact sign test |

A drain period is used after the observation window
to complete packets that arrived during the observation
period.

Throughput is measured using departures within the
observation window, while end-to-end latency is measured
for packets arriving within that window, including
their eventual completion during the drain period.

### 4.2. Traffic Scenarios

| Traffic Scenario | Minimum Rate (packets/ms) | Peak Rate (packets/ms) | Mean Rate (packets/ms) | Warm-up (ms) |
|---|---:|---:|---:|---:|
| Low | 0.30 | 0.60 | 0.450 | 3,000 |
| Normal | 0.30 | 0.90 | 0.600 | 3,000 |
| Moderate-high | 0.30 | 1.05 | 0.675 | 3,000 |
| High | 0.30 | 1.20 | 0.750 | 3,000 |
| Elevated background | 0.45 | 0.90 | 0.675 | 5,000 |

The traffic scenarios were designed to evaluate the
robustness of resource allocation recommendations under
different peak intensities and background traffic levels.

### 4.3. Experiment Size

The main experimental dataset contains:

- 5 traffic scenarios.
- 5 resource configurations, including the baseline.
- 8 replications per experimental condition.
- 200 configuration runs.

The 200 runs include 40 previously generated normal-traffic
runs and 160 additional sensitivity experiment runs.

A separate sensitivity warm-up validation experiment
contains 200 pilot runs.

Common random numbers are used to synchronize stochastic
inputs across resource configurations within each
replication.

Consequently, configurations are paired rather than
statistically independent within a replication.

---

## 5. Resource Allocation Strategies

Four upgrade configurations were selected based on
theoretical capacity analysis and observed bottlenecks.

Each upgrade allocates exactly two additional
processing resources.

| Configuration | Resource Allocation | Total Servers |
|---|---|---:|
| Baseline | No additional resources | 22 |
| A | Node 1: +2 | 24 |
| B | Node 1: +1, Node 6: +1 | 24 |
| C | Node 1: +1, Node 5: +1 | 24 |
| D | Node 1: +1, Node 2: +1 | 24 |

Configuration A represents the initial bottleneck-focused
allocation.

Configurations B, C, and D investigate alternative
strategies that distribute resources between the ingress
router and potential downstream bottlenecks.

---

## 6. Key Findings

### 6.1. Baseline Performance

Under normal traffic, Node 1 was identified as the
primary waiting-time bottleneck.

| Metric | Baseline Result |
|---|---:|
| Throughput | 599.85 packets/s |
| Mean latency | 804.21 ms |
| P99 latency | 2,156.91 ms |
| Node 1 utilization | 79.99% |
| Node 1 mean queue length | 469.21 packets |
| Node 1 mean waiting time | 782.26 ms |
| Observed Node 3 blocking probability | 0 |

Although the average utilization of Node 1 remained
below 100%, the time-varying arrival intensity exceeded
its nominal processing capacity during part of the
observation period.

This resulted in substantial transient congestion.

![Baseline network performance](results/figures/baseline_network_performance.png)

### 6.2. Normal-Traffic Upgrade Performance

| Configuration | Throughput (packets/s) | Mean Latency (ms) | P99 Latency (ms) |
|---|---:|---:|---:|
| Baseline | 599.85 | 804.21 | 2,156.91 |
| A | 599.85 | 25.99 | 106.42 |
| B | 599.85 | 24.15 | 60.84 |
| C | 599.85 | 25.53 | 105.36 |
| D | 599.85 | 24.43 | 102.61 |

Configuration B achieved the lowest observed mean
latency and P99 latency under normal traffic.

Compared with the baseline, Configuration B reduced:

- Mean latency by approximately 97.00%.
- P99 latency by approximately 97.18%.

Network throughput remained approximately unchanged.

![Normal-traffic upgrade performance](results/figures/optimization_upgrade_performance.png)

### 6.3. Statistical Comparison

Paired t-tests were conducted using synchronized
replication seeds.

Under normal traffic, Configuration B achieved
significantly lower P99 latency than all three
alternative upgrade configurations.

| Comparison | P99 Improvement (ms) | Holm-adjusted p-value |
|---|---:|---:|
| B versus A | 45.58 | 0.0021 |
| B versus C | 44.52 | 0.0039 |
| B versus D | 41.77 | 0.0022 |

Configuration B achieved an estimated P99 latency
of 60.84 ms, with a 95% confidence interval of
[54.53, 67.14] ms.

![Paired statistical comparison](results/figures/optimization_paired_differences.png)

### 6.4. Traffic Sensitivity Analysis

Configuration B achieved the lowest observed P99
latency across all five evaluated traffic scenarios.

| Traffic Scenario | Baseline P99 (ms) | Configuration B P99 (ms) | Reduction |
|---|---:|---:|---:|
| Low | 48.51 | 37.47 | 22.74% |
| Normal | 2,156.91 | 60.84 | 97.18% |
| Moderate-high | 5,460.12 | 429.86 | 92.13% |
| High | 9,271.69 | 2,149.48 | 76.82% |
| Elevated background | 2,510.98 | 61.20 | 97.56% |

![P99 latency sensitivity](results/figures/optimization_sensitivity_p99.png)

Among the 15 comparisons between Configuration B
and alternative upgrades:

- 9 demonstrated statistically significant P99
  improvements after within-traffic Holm correction.
- 6 remained significant after global Holm correction.

Statistical superiority was not established under
moderate-high and high traffic after Holm correction.

![Statistical significance heatmap](results/figures/optimization_significance_heatmap.png)

### 6.5. Bottleneck Migration

The simulation results demonstrate that increasing
capacity at the primary bottleneck can shift congestion
to downstream processing nodes.

Under normal traffic:

| Configuration | Waiting-Time Bottleneck | Mean Waiting Time (ms) |
|---|---|---:|
| Baseline | Node 1 | 782.26 |
| A | Node 6 | 26.43 |
| B | Node 5 | 3.83 |

Configuration B distributes resources between the
ingress router and security quarantine node, mitigating
both ingress congestion and downstream waiting.

![Bottleneck migration](results/figures/optimization_bottleneck_migration.png)

### 6.6. Mean–Tail Latency Trade-off

Configuration B achieved the lowest observed P99
latency across all five traffic scenarios.

However, Configuration A achieved lower observed mean
latency under moderate-high and high traffic.

These findings demonstrate that minimizing average
latency and minimizing tail latency may require
different resource allocation strategies.

![Mean-tail latency trade-off](results/figures/optimization_latency_tradeoff.png)

---

## 7. Final Recommendation

The recommended resource allocation is Configuration B:

- Add one processing resource to Node 1.
- Add one processing resource to Node 6.

This recommendation is supported by:

1. Substantial reductions in mean and P99 latency.
2. Statistically significant P99 improvements over
   all three alternatives under normal traffic.
3. Mitigation of ingress and downstream congestion.
4. The lowest observed P99 latency across all five
   evaluated traffic scenarios.
5. Preservation of normal-traffic throughput.

Configuration B is recommended among the evaluated
resource allocations for minimizing P99 latency.

The results do not establish global optimality across
all possible resource allocation combinations.

---

## 8. Model Verification

The simulation implementation was verified using
analytical comparisons, deterministic test cases,
statistical diagnostics, and automated tests.

| Verification Component | Result |
|---|---|
| Automated tests | 257 tests passed |
| Service-time distribution verification | Passed |
| M/M/1 analytical verification | Passed |
| Routing probability verification | Passed |
| NHPP arrival count verification | Passed |
| NHPP interval independence diagnostics | Inconclusive |
| Finite buffer verification | Passed |
| Manufacturing blocking verification | Passed |
| Packet conservation | Passed |
| Packet-level CRN synchronization | Passed for seed 2000 |
| Resource allocation constraints | Passed |
| Corrected Little's Law: baseline | 56/56 node-run checks passed for each of L and Lq |
| Corrected Little's Law: upgrades | 224/224 node-run checks passed for each of L and Lq |
| Corrected Little's Law: sensitivity | 1,400/1,400 node-run checks passed for each of L and Lq |
| Optimization figure files | 20/20 files verified |

NHPP verification included arrival count, interval
distribution, and interval correlation diagnostics.

An additional statistical audit identified three
nominally significant correlations among 28 interval
pairs. One remained significant after Holm correction.
The interval independence diagnostics are therefore
inconclusive.

Packet-level CRN synchronization was verified for
seed 2000. Observation arrival counts also matched
across configurations within each scenario and seed.

The sensitivity dataset includes the baseline and
normal-traffic upgrade runs. Their Little's Law
verification counts are therefore not additive.

No manufacturing blocking was observed in the 200
main experimental runs. Blocking functionality was
verified separately using controlled test scenarios.

These verification procedures support implementation
correctness but do not establish real-world model
validity.

---

## 9. Repository Structure

```text
cloud-network-des/
├── docs/
│   ├── assumptions.md
│   └── model_design.md
├── experiments/
│   ├── capacity_analysis.py
│   ├── verify_mm1.py
│   ├── verify_routing.py
│   ├── verify_nhpp.py
│   ├── verify_network_metrics.py
│   ├── verify_final_integration.py
│   ├── warmup_analysis.py
│   ├── plot_warmup_analysis.py
│   ├── evaluate_warmup.py
│   ├── replication_runner.py
│   ├── run_baseline.py
│   ├── statistical_analysis.py
│   ├── analyze_baseline.py
│   ├── plot_baseline.py
│   ├── run_upgrades.py
│   ├── verify_upgrade_crn.py
│   ├── analyze_upgrades.py
│   ├── validate_sensitivity_warmup.py
│   ├── run_sensitivity.py
│   ├── analyze_sensitivity.py
│   ├── evaluate_robustness.py
│   ├── plot_optimization.py
│   ├── plot_mm1_verification.py
│   ├── plot_routing_verification.py
│   ├── plot_nhpp_verification.py
│   ├── plot_network_metrics.py
│   └── ...
├── report/
├── results/
│   ├── figures/
│   └── tables/
├── src/
│   ├── config.py
│   ├── events.py
│   ├── simulation.py
│   ├── entities.py
│   ├── distributions.py
│   ├── queueing.py
│   ├── metrics.py
│   ├── network.py
│   ├── arrivals.py
│   └── resources.py
├── tests/
├── .gitignore
├── README.md
└── requirements.txt
```

### Directory Descriptions

| Directory | Purpose |
|---|---|
| `src/` | Core simulation implementation |
| `experiments/` | Verification, simulation experiments, statistical analysis, and visualization |
| `tests/` | Automated unit and integration tests |
| `docs/` | Model design, assumptions, methodology, and detailed findings |
| `results/tables/` | Replication-level results and statistical summaries |
| `results/figures/` | Generated PNG and PDF figures |
| `report/` | Technical report materials |

---

## 10. Installation

### 10.1. Requirements

The project was developed using Python 3.13.17.

The main dependencies used in the verified environment are:

| Package | Version |
|---|---|
| NumPy | 2.5.5 |
| Pandas | 3.1.2 |
| SciPy | 1.18.1 |
| Matplotlib | 3.11.2 |
| Pytest | 9.2.0 |

The complete list of pinned dependencies is provided
in `requirements.txt`.

### 10.2. Clone the Repository

```bash
git clone https://github.com/JungwonYoun/cloud-network-des.git
cd cloud-network-des
```

Repository access is required if the repository
is private.

### 10.3. Create a Virtual Environment

For macOS or Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

For Windows PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

### 10.4. Install Dependencies

```bash
python -m pip install -r requirements.txt
```

All subsequent commands should be executed from
the repository root directory.

---

## 11. Reproducing the Results

The repository includes previously generated simulation
results, statistical summaries, and figures.

All commands below must be executed from the repository
root with the virtual environment activated.

To reproduce the complete experimental workflow,
execute the following stages in order.

Simulation, analysis, and plotting commands may
overwrite existing generated outputs.

### 11.1. Run Automated Tests

```bash
python -m pytest -q
```

The verified test suite contains 257 passing tests.

### 11.2. Run Model Verification

```bash
python -m experiments.capacity_analysis
python -m experiments.verify_mm1
python -m experiments.verify_routing
python -m experiments.verify_nhpp
python -m experiments.verify_network_metrics
python -m experiments.verify_final_integration
```

To regenerate the supplementary verification figures:

```bash
python -m experiments.plot_mm1_verification
python -m experiments.plot_routing_verification
python -m experiments.plot_nhpp_verification
python -m experiments.plot_network_metrics
```

### 11.3. Reproduce Warm-up Analysis

```bash
python -m experiments.warmup_analysis
python -m experiments.plot_warmup_analysis
python -m experiments.evaluate_warmup
```

### 11.4. Run Baseline Experiments

```bash
python -m experiments.run_baseline
python -m experiments.analyze_baseline
python -m experiments.plot_baseline
```

### 11.5. Run Resource Allocation Experiments

```bash
python -m experiments.run_upgrades
python -m experiments.verify_upgrade_crn
python -m experiments.analyze_upgrades
```

### 11.6. Run Traffic Sensitivity Experiments

**Important:** The sensitivity experiment requires
the normal-traffic results generated by the baseline
and resource allocation experiments.

Complete Sections 11.4 and 11.5 before running
the sensitivity experiment.

```bash
python -m experiments.validate_sensitivity_warmup
python -m experiments.run_sensitivity
python -m experiments.analyze_sensitivity
python -m experiments.evaluate_robustness
```

The sensitivity dataset combines:

- 8 existing normal-traffic baseline runs.
- 32 existing normal-traffic upgrade runs.
- 160 additional runs across the remaining traffic scenarios.

The resulting dataset contains 200 unique
configuration-seed runs.

### 11.7. Generate Optimization Figures

```bash
python -m experiments.plot_optimization
```

### 11.8. Regenerate Statistical Analysis Only

If the required replication-level CSV files are
already available, the main statistical summaries
can be regenerated without rerunning the simulations.

```bash
python -m experiments.analyze_baseline
python -m experiments.analyze_upgrades
python -m experiments.analyze_sensitivity
python -m experiments.evaluate_robustness
```

### 11.9. Regenerate Figures Only

If the required result tables are already available,
the main figures can be regenerated using:

```bash
python -m experiments.plot_baseline
python -m experiments.plot_optimization
```

The supplementary verification and warm-up figures
can also be regenerated from their saved input tables.

### 11.10. Execution Time

During development, the main traffic sensitivity
experiment required approximately 16 minutes,
excluding separate warm-up validation and other
experiments.

Execution time depends on hardware, Python
environment, and experimental configuration.

---

## 12. Generated Outputs

### 12.1. Key Result Tables

| File | Description |
|---|---|
| `baseline_network.csv` | Baseline replication-level network metrics |
| `baseline_nodes.csv` | Baseline node-level metrics |
| `baseline_network_ci.csv` | Baseline network confidence intervals |
| `baseline_nodes_ci.csv` | Baseline node confidence intervals |
| `baseline_littles_law.csv` | Baseline Little's Law verification |
| `upgrade_performance_summary.csv` | Upgrade performance comparison |
| `upgrade_paired_tests.csv` | Paired statistical comparisons |
| `upgrade_crn_verification.csv` | CRN synchronization verification |
| `sensitivity_network.csv` | Network results across traffic scenarios |
| `sensitivity_nodes.csv` | Node-level sensitivity results |
| `sensitivity_network_ci.csv` | Network sensitivity confidence intervals |
| `sensitivity_paired_tests.csv` | Sensitivity statistical comparisons |
| `sensitivity_robustness_summary.csv` | Robustness summary |
| `sensitivity_bottleneck_summary.csv` | Bottleneck migration summary |
| `sensitivity_latency_tradeoff.csv` | Mean-tail latency trade-off |
| `sensitivity_sign_tests.csv` | Exact sign test results |
| `sensitivity_diagnostic_summary.csv` | Statistical diagnostic summary |
| `upgrades_network.csv` | Normal-traffic upgrade replication-level network metrics |
| `upgrades_nodes.csv` | Normal-traffic upgrade node-level metrics |
| `upgrades_network_ci.csv` | Upgrade network confidence intervals |
| `upgrades_nodes_ci.csv` | Upgrade node confidence intervals |
| `sensitivity_nodes_ci.csv` | Node-level sensitivity confidence intervals |
| `sensitivity_littles_law.csv` | Sensitivity Little's Law verification |
| `sensitivity_paired_differences.csv` | Seed-matched latency differences |
| `warmup_interval_comparison.csv` | Baseline warm-up interval evaluation |
| `sensitivity_warmup_evaluation.csv` | Sensitivity warm-up validation |

All result tables are stored in `results/tables/`.

### 12.2. Optimization Figures

The following figures are available in both PNG
and PDF formats:

- `optimization_upgrade_performance`
- `optimization_paired_differences`
- `optimization_sensitivity_p99`
- `optimization_sensitivity_mean`
- `optimization_significance_heatmap`
- `optimization_bottleneck_migration`
- `optimization_node_waiting_time`
- `optimization_latency_tradeoff`
- `optimization_sensitivity_throughput`
- `optimization_crn_variance_reduction`

All figures are stored in `results/figures/`.

---

## 13. Assumptions and Limitations

The main assumptions and limitations include:

- Synthetic traffic arrival patterns rather than
  empirically calibrated network traffic.
- Fixed routing probabilities and service distributions.
- Zero transmission delay between processing nodes.
- Interpretation of Node 3 capacity as total system
  capacity.
- No observed blocking in the main experiments.
- Eight independent replications per condition,
  limiting statistical power.
- Potential departures from paired t-test normality
  assumptions.
- Nonuniform variance reduction from CRN.
- Finite observation periods and empirically
  selected warm-up durations.
- Evaluation of four selected resource allocations
  rather than an exhaustive search of all 28
  possible allocations.
- Selection and statistical comparison of the final
  candidate using the same experimental dataset.
- Simplified resource costs.
- Absence of validation against a real cloud network.

The results should therefore be interpreted within
the scope of the specified simulation model and
evaluated experimental conditions.

---

## 14. Additional Documentation

Detailed project documentation is available in:

- [Model Design](docs/model_design.md)
- [Assumptions, Methodology, and Experimental Findings](docs/assumptions.md)

These documents provide additional information
about simulation implementation, modeling decisions,
verification procedures, experimental methodology,
statistical analysis, and interpretation of results.

---

## 15. Acknowledgments

This project was developed as part of CSC 546 —
Operations Research II at the University of Victoria.

The simulation problem, network specifications, and
experimental requirements were based on the course
project materials.