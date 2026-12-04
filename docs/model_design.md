# Simulation Model Design

## 1. System Overview

The system represents a multi-tier edge-to-cloud packet
processing network consisting of eight nodes, including
seven processing nodes and one sink.

The simulation models packet arrivals, queueing,
service completion, probabilistic routing, and
manufacturing blocking.

## 2. Network Topology

```mermaid
flowchart TD
    A[External Arrivals] --> N1[Node 1: Ingress Router]
    N1 --> N2[Node 2: DPI and Firewall]
    N2 -->|90%| N3[Node 3: Load Balancer]
    N2 -->|10%| N6[Node 6: Security Quarantine]
    N3 -->|60%| N4[Node 4: CPU Cluster]
    N3 -->|40%| N5[Node 5: GPU Cluster]
    N4 --> N7[Node 7: Database]
    N5 --> N7
    N6 --> N7
    N7 --> N8[Node 8: Sink]
```

## 3. Simulation Components

| Component | Description |
|---|---|
| Entity | Network packet |
| Resource | Processing server, core, or thread |
| Queue | Packets waiting for service |
| Simulation Clock | Current simulation time in milliseconds |
| Future Event List | Chronologically ordered future events |
| System State | Queue lengths and server states |

## 4. Network Parameters

| Node | Servers | Distribution | Parameters |
|---|---:|---|---|
| 1 | 3 | Log-normal | Mean = 4, SD = 1.2 (provisional interpretation) |
| 2 | 2 | Exponential | Rate = 0.5 |
| 3 | 4 | Triangular | Min = 1, Mode = 2, Max = 4 |
| 4 | 5 | Weibull | Shape = 1.5, Scale = 6 |
| 5 | 3 | Erlang | Shape = 3, Mean = 8 |
| 6 | 1 | Gamma | Shape = 2, Scale = 5 |
| 7 | 4 | Uniform | Min = 2, Max = 5 |
| 8 | 0 | None | Sink |

All service times are measured in milliseconds.

Node 3 has a finite buffer capacity parameter of
15 packets. The precise interpretation of this
capacity will be documented in assumptions.md.

## 5. Event Types

The proposed simulation engine will handle:

- External packet arrivals
- Internal packet arrivals
- Service completions
- Unblocking and packet transfers
- Final packet departures

## 6. Arrival Process

External packet arrivals follow a Non-Homogeneous
Poisson Process (NHPP).

Following the instructor's clarification on
November 23, 2026, the 48-second observation
period represents a compressed peak-hour traffic
pattern:

Modest traffic -> High traffic -> Modest traffic

The arrival rate function and its parameters
will be defined during experimental design.

## 7. Performance Metrics

- Network throughput
- Mean end-to-end latency
- 99th percentile end-to-end latency
- Node utilization
- Average queue length at Node 3
- Blocking probability at Node 3
- Little's Law verification at all processing nodes

## 8. Experimental Design

- Observation period: 48,000 ms after warm-up
- Independent replications: 8
- Confidence level: 95%
- Warm-up duration: determined experimentally
- Resource upgrade budget: 2 additional processing units
- Optimization objective: minimize P99 end-to-end latency
- Comparison methods: CRN and paired t-tests
- Sensitivity analysis: traffic arrival parameters

## 9. Open Modeling Decisions

- Interpretation of Node 3 buffer capacity
- Interpretation of Node 1 log-normal parameters
- Inconsistency between Node 6 routing and the
  description of upstream blocking at Node 3
- NHPP arrival rate function and parameters
- Warm-up traffic conditions
- Detailed event-handling and statistics collection rules

These decisions will be documented in assumptions.md
before the final simulation experiments.
