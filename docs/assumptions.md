# Simulation Assumptions and Modeling Decisions

This document records the assumptions and modeling
decisions used in the simulation. These assumptions
supplement the instructor-provided project specification.

## 1. Time Representation

- All simulation times are expressed in milliseconds.
- The observation period is 48,000 milliseconds.
- The simulation clock advances according to scheduled
  events rather than fixed time increments.

## 2. Queue Discipline

- All processing nodes follow a First In, First Out
  (FIFO) queue discipline.
- Service is non-preemptive.
- Servers within the same node are assumed to be
  statistically identical.

## 3. Queue Capacity

- Nodes 1, 2, 4, 5, 6, and 7 have unlimited queues.
- Node 3 has a finite capacity parameter of K = 15.
- Node 8 is a sink and has no processing queue.

### Node 3 Capacity Interpretation

The provisional baseline interpretation is that K = 15
represents the total system capacity, including packets
waiting in the queue and packets receiving service.

This interpretation follows standard Kendall notation.

However, the project specification also describes K
as a memory buffer limit. Therefore, waiting-buffer-only
capacity will be supported as an alternative interpretation.

This decision remains subject to instructor clarification.

## 4. Transmission Delay

- Transmission delays between nodes are assumed to be zero.
- A packet can enter its destination node immediately
  after completing service, provided capacity is available.
- End-to-end latency includes queueing, service,
  and blocking times.

## 5. Service Time Distributions

- Service times are generated from the distributions
  specified in the project description.
- Service-time samples are assumed to be independent
  across packets and nodes within each replication.

### Node 1 Log-normal Parameters

The specified values of 4.0 ms and 1.2 ms are provisionally
interpreted as the arithmetic mean and standard deviation
of the service time.

These values will be converted into log-space parameters
before generating log-normal random variates.

This interpretation remains subject to instructor
clarification.

## 6. Manufacturing Blocking

Blocking After Service (BAS) is used.

When a packet completes service at an upstream node
but Node 3 has no available capacity:

1. The packet remains at the upstream server.
2. The server enters the BLOCKED state.
3. The server cannot process another packet.
4. The packet is transferred when capacity becomes available.
5. The upstream server is released after successful transfer.

Blocked transfer requests are handled in FIFO order.

No packets are discarded because of buffer congestion.

Server states are classified as:

- IDLE
- BUSY
- BLOCKED

Processing utilization, blocked-time fraction, and
total server occupancy will be recorded separately.

## 7. Network Routing

- Routing probabilities follow the project specification.
- Routing decisions are independent across packets.
- Node 6 forwards packets directly to Node 7.

The specification mentions Security Quarantine in the
description of upstream blocking at Node 3. However,
the explicit routing description directs Node 6 to Node 7.

The provisional model follows the explicit routing
description. Therefore, Node 3 directly blocks only
servers attempting transfers from Node 2.

## 8. External Arrival Process

External arrivals follow a Non-Homogeneous Poisson
Process (NHPP).

Following the instructor's clarification on
November 23, 2026, the observation period represents
a compressed peak-hour traffic pattern:

Modest traffic -> High traffic -> Modest traffic

### 8.1. Arrival Rate Function

A squared-sine function is used as the initial
baseline arrival rate model:

lambda(t) = lambda_min
          + (lambda_peak - lambda_min)
          * sin^2(pi * t / T)

where:

- t: elapsed observation time in milliseconds
- T: observation duration (48,000 ms)
- lambda_min: minimum arrival rate
- lambda_peak: peak arrival rate

### 8.2. Theoretical Capacity Analysis

The theoretical processing capacity of each node
is calculated as the number of servers divided
by the expected service time.

Routing probabilities are incorporated to estimate
the external arrival rate threshold for each node.

The analysis identifies Node 1 as the predicted
bottleneck, with a theoretical processing capacity
of 750 packets per second.

The analysis code is available in:

experiments/capacity_analysis.py

The numerical results are stored in:

results/tables/theoretical_capacity.csv

### 8.3. Initial Baseline Traffic Parameters

| Parameter | Value (packets/ms) | Value (packets/sec) |
|---|---:|---:|
| Minimum arrival rate | 0.3 | 300 |
| Peak arrival rate | 0.9 | 900 |
| Average arrival rate | 0.6 | 600 |

The minimum arrival rate corresponds to 40% of
Node 1's theoretical processing capacity.

The peak arrival rate corresponds to 120% of
Node 1's theoretical processing capacity.

The average arrival rate corresponds to 80% of
Node 1's theoretical processing capacity.

The expected number of external arrivals during
the observation period is 28,800 packets.

These parameters are selected to investigate
temporary congestion and subsequent recovery
under time-varying traffic conditions.

### 8.4. Sensitivity Analysis

The initial baseline parameters will be evaluated
through simulation experiments.

Alternative traffic parameters will be examined
to determine whether bottleneck identification
and resource allocation recommendations remain
robust under different traffic conditions.

The theoretical bottleneck prediction does not
account for stochastic queueing delays or blocking.
It will be evaluated against simulation results.

## 9. Warm-up Period

- The simulation starts with empty queues and idle servers.
- Constant modest traffic is proposed during warm-up.
- The warm-up duration will be determined experimentally
  using Welch's method.
- Warm-up statistics are excluded from the final
  observation-period performance estimates.
- Queue contents and server states are preserved
  at the end of warm-up.

## 10. Simulation Termination

The observation period lasts 48,000 milliseconds
after warm-up.

External arrivals stop at the end of the observation period.

A drain period is proposed to complete remaining packets
and avoid excluding long-latency packets from the
latency analysis.

Throughput and time-average statistics are measured
during the observation period.

Latency statistics are calculated for packets arriving
during the observation period, including those completing
during the drain period.

Finite-window effects in Little's Law verification
will be addressed during statistics implementation.

## 11. Randomness and Replications

- Each experimental scenario uses eight independent
  replications.
- Random seeds are recorded for reproducibility.
- Separate random number streams are used for arrival,
  service, and routing processes.
- Common Random Numbers (CRN) are used when comparing
  alternative resource allocation configurations.

## 12. Event Scheduling and Tie-breaking Rules

The Future Event List (FEL) is implemented using
a min-heap priority queue.

Events are processed according to the following
order:

1. Earliest scheduled event time.
2. Service completion before arrival when event
   times are identical.
3. Insertion order when both event time and
   event priority are identical.

Service completion is distinguished from actual
departure because manufacturing blocking may
prevent a completed packet from immediately
leaving its current node.

The tie-breaking rule is a modeling decision
adopted to ensure consistent and reproducible
event processing.

## 13. Simulation Clock and Execution Boundaries

The simulation clock is initialized at zero,
and all simulation time values are expressed
in milliseconds.

The clock advances directly to the scheduled
time of the next event rather than progressing
through fixed time increments.

Events cannot be scheduled before the current
simulation time. Events scheduled at the current
simulation time are permitted to support
instantaneous transfers between nodes.

The simulation engine supports two execution modes:

- Fixed-time execution: processes events up to
  and including a specified simulation time.
- Event-list execution: continues until the
  Future Event List becomes empty.

Events scheduled beyond a specified execution
boundary remain in the Future Event List,
allowing the simulation to resume without
resetting the system state.

This design supports separate warm-up,
observation, and potential drain phases.

The observation period is 48,000 milliseconds
following the warm-up period.

The exact warm-up duration, statistical
collection boundaries, and drain procedure
will be determined during subsequent
implementation and experimentation.

## 14. Open Decisions

The following items require further clarification,
implementation, or experimental validation:

- Node 3 capacity interpretation
- Node 1 log-normal parameter interpretation
- Node 6 routing and blocking inconsistency
- Experimental validation of baseline arrival rates
- Warm-up duration
- Simultaneous event handling
- Detailed performance metric definitions
- Finite-window Little's Law verification

## 15. Packet, Server, and Node Representation

Each packet maintains its external arrival time,
final departure time, and individual node visit records.

For each processing node visit, four timestamps
are recorded:

- Node arrival time
- Service start time
- Service completion time
- Node departure time

These timestamps allow waiting time, service time,
blocking time, and total node residence time
to be calculated separately.

Servers are represented using three mutually
exclusive states:

- IDLE: available for service.
- BUSY: actively processing a packet.
- BLOCKED: service is complete, but the packet
  cannot be transferred to the downstream node.

A blocked server retains its packet and cannot
accept another packet until the transfer succeeds.

Waiting queues follow a First-In-First-Out (FIFO)
discipline. When multiple servers are available,
the server with the lowest ID is selected.

Nodes without explicitly specified buffer limits
are modeled with unlimited waiting queues.

The number of packets in a processing node includes
waiting packets, packets receiving service,
and packets held by blocked servers.

Processing utilization and blocking fractions
will be measured separately.

The Node class represents queue capacity as the
maximum number of waiting packets. The interpretation
of Node 3's specified capacity (K = 15) remains
subject to clarification.

Node 8 is treated as a departure sink rather than
a processing node with servers.

## 16. Random Variate Generation

All service times are generated using NumPy's
random number generation functions and are
expressed in milliseconds.

The log-normal parameters specified for Node 1
are interpreted as the arithmetic mean and
standard deviation of the service time.

These parameters are converted into the
corresponding log-space parameters before sampling.

The exponential rate parameter is converted
to a scale parameter by taking its reciprocal.

The Weibull scale parameter is applied to
the unit-scale Weibull random variates.

The Erlang distribution is implemented as a
Gamma distribution with an integer shape parameter.

### Random Number Streams

Each replication uses a master seed from which
10 separate random number streams are generated
using NumPy's SeedSequence.

The streams are allocated as follows:

- One stream for external arrivals.
- Two streams for routing decisions at Nodes 2 and 3.
- Seven streams for service times at Nodes 1 through 7.

This design supports reproducibility and reduces
interference between different stochastic components.

The same stream structure will be used when
implementing Common Random Numbers (CRN)
for alternative system configurations.

Additional synchronization may be required to
maintain packet-level correspondence across
different configurations.

### Distribution Verification

Each service time distribution is checked using
100,000 generated random variates.

The sample mean and variance are compared
with their theoretical values.

The relative tolerance levels are:

- Mean: 3%
- Variance: 8%

These tolerances are implementation verification
criteria rather than statistical confidence intervals.

## 17. Single-Node Simulation Verification

Before implementing the complete network, a simplified
single-node queueing model is used to verify the core
discrete-event simulation logic.

The verification model uses the following assumptions:

- An unlimited FIFO waiting queue.
- Manually scheduled external arrivals.
- No downstream routing or blocking.
- Service completion and node departure occur
  at the same simulation time.
- Deterministic service times can be injected
  for reproducible verification tests.
- Random service times can also be generated
  using the configured probability distributions.

### Preliminary Integration Results

A preliminary simulation was conducted using the
Node 1 configuration with three servers, log-normal
service times, ten packets arriving at 1 ms intervals,
and random seed 42.

The following results were obtained:

| Metric | Result |
|---|---:|
| Total arrivals | 10 |
| Total departures | 10 |
| Remaining packets | 0 |
| Final simulation time (ms) | 18.6375 |
| Mean waiting time (ms) | 1.2297 |
| Mean service time (ms) | 4.7386 |
| Mean residence time (ms) | 5.9683 |

Packet conservation and the relationship between
waiting time, service time, and residence time
were satisfied.

This experiment is a preliminary integration check,
not a statistical validation of the complete network.

## 18. Statistical Verification Using an M/M/1 Queue

The core discrete-event simulation engine was
verified against the theoretical steady-state
performance measures of an M/M/1 queue.

### Experimental Configuration

- Arrival rate: 0.4 packets/ms
- Service rate: 0.5 packets/ms
- Number of servers: 1
- Queue discipline: FIFO
- Queue capacity: Unlimited
- Warm-up period: 10,000 ms
- Observation period: 200,000 ms
- Independent replications: 8
- Random seeds: 42–49
- Confidence level: 95%

Time-weighted statistics were reset after the
warm-up period without resetting the system state.

Packet-level statistics were calculated using
packets departing during the observation period.

### Verification Results

All seven theoretical performance measures fell
within their corresponding 95% confidence intervals.

Relative errors ranged from approximately 0.26%
to 2.09%.

Packet conservation was satisfied in all eight
replications.

Little's Law was also verified for both the
average number in the system and the average
queue length, with relative differences below
0.003%.

These results provide evidence that the core
simulation logic and statistical collection
methods are functioning consistently under
the tested M/M/1 configuration.

### Limitations

The verification experiment uses a stationary
single-node queueing system.

The selected warm-up duration has not been
independently assessed through convergence analysis.

Network routing, nonstationary arrivals, finite
buffers, and manufacturing blocking require
additional verification.

## 19. Multi-Node Simulation Architecture

The network simulation uses a centralized
discrete-event simulation architecture.

- A single global simulation clock.
- A single global Future Event List (FEL).
- Seven processing nodes with 22 servers in total.
- Node 8 is represented as a logical sink.
- Separate time-weighted statistics for each node.
- Separate random number streams for service generation.
- Independent configuration copies for each simulation.

### Architecture Verification

The initialization check confirmed that:

- All seven processing nodes were initialized correctly.
- All 22 servers were initially idle.
- All queues were initially empty.
- No packets were present in the system.
- Service-time generation reproduced the previously
  verified samples using random seed 42.

### Current Implementation Limitations

At this stage, all waiting queues are temporarily
unlimited.

Network routing, event handling, nonstationary
arrivals, finite buffers, and manufacturing blocking
will be implemented in subsequent stages.

The initialization check does not constitute
verification of the complete network behavior.

## 20. Network Routing and Verification

### Routing Implementation

- External packets enter the network through Node 1.
- A packet retains its identity throughout the network.
- Routing decisions are based on the configured
  transition probabilities.
- Deterministic transitions do not consume random
  numbers.
- Separate random number streams are used for
  probabilistic routing at Nodes 2 and 3.
- Internal transfers occur instantaneously.
- Node 8 represents the final system departure.
- Each processing node visit records arrival,
  service start, service completion, and departure times.

### Deterministic Verification

All three valid network paths were verified using
deterministic routing and fixed service times.

Additional tests verified:

- Node visit timestamps
- End-to-end latency
- Concurrent processing across multiple nodes
- FIFO queue discipline
- Packet conservation
- Partial simulation execution
- Random service time integration

All 18 network unit tests and all 99 project unit
tests passed.

### Statistical Routing Verification

Experimental settings:

- Number of routing trials: 100,000
- Random seed: 42
- Significance level: 0.05
- Statistical method: Chi-square goodness-of-fit test

Observed end-to-end path probabilities:

| Path | Theoretical | Observed |
|---|---:|---:|
| CPU | 0.54 | 0.53903 |
| GPU | 0.36 | 0.36078 |
| Quarantine | 0.10 | 0.10019 |

Chi-square goodness-of-fit results:

| Experiment | Chi-square | P-value |
|---|---:|---:|
| Node 2 Routing | 0.040111 | 0.841263 |
| Node 3 Routing | 0.339301 | 0.560233 |
| End-to-End Paths | 0.379341 | 0.827232 |

All three tests failed to reject the null hypothesis
at the 5% significance level.

The maximum absolute probability difference was
0.097 percentage points.

These results provide evidence that the routing
implementation is consistent with the configured
transition probabilities.

### Current Limitations

- All queues remain temporarily unlimited.
- Manufacturing blocking is not yet implemented.
- NHPP external arrivals are not yet implemented.
- Network-level performance statistics are not yet
  fully integrated.
- Statistical routing verification uses a single seed
  and isolated routing decisions rather than full
  network simulation replications.
- The three statistical tests are based on related
  routing observations and are not independent.
- Node 6 currently routes directly to Node 7,
  following the configured network topology.

## 21. NHPP Arrival Generation and Verification

### Arrival Process Model

External packet arrivals follow a non-homogeneous
Poisson process (NHPP).

The observation period represents a compressed
48-second peak-hour traffic pattern.

A squared sine intensity function is used to model
a modest-to-high-to-modest traffic pattern.

Baseline parameters:

- Minimum arrival rate: 0.3 packets/ms
- Peak arrival rate: 0.9 packets/ms
- Average arrival rate: 0.6 packets/ms
- Observation duration: 48,000 ms
- Expected observation arrivals: 28,800 packets

The arrival function and its parameters are
modeling decisions rather than prescribed values.

### Warm-up and Observation Period

- Constant modest traffic is used during warm-up.
- The observation-relative time is calculated by
  subtracting the warm-up duration from the
  global simulation clock.
- The observation duration remains 48 seconds
  regardless of the warm-up duration.
- No external arrivals are generated after the
  observation period.
- The final warm-up duration remains undetermined.

### NHPP Generation Algorithm

The thinning algorithm is used to generate NHPP
arrival times.

Candidate arrivals are generated from a homogeneous
Poisson process with a rate equal to the maximum
arrival intensity.

Each candidate is accepted with probability equal
to the current intensity divided by the maximum
intensity.

Accepted arrival times are generated in advance
and scheduled in the Future Event List.

### Statistical Verification

Experimental settings:

- Independent replications: 100
- Seeds: 42 through 141
- Observation duration: 48,000 ms
- Warm-up duration: 0 ms
- Number of time intervals: 8
- Confidence level: 95%

Total arrival count results:

| Metric | Theoretical | Observed |
|---|---:|---:|
| Mean | 28800 | 28810.11 |
| Variance | 28800 | 32916.04 |
| Standard deviation | 169.71 | 181.43 |
| Dispersion index | 1.0000 | 1.1425 |

The relative error of the sample mean was 0.0351%.

The 95% confidence interval for the mean was
[28774.11, 28846.11].

The approximate 95% confidence interval for the
variance was [25374.84, 44419.84].

Both intervals contained their theoretical values.

All eight time intervals also contained their
theoretical means and variances within their
respective confidence intervals.

Most interval correlations were small. However,
the largest absolute off-diagonal correlation
was 0.3219 between intervals 1 and 5.

This correlation warrants caution when interpreting
the independent increments property. Correlation
analysis alone does not establish independence.

### Full Network Integration

The NHPP generator was integrated with the
NetworkSimulation class.

A preliminary integration experiment was conducted
using seed 42 and no warm-up period.

| Metric | Result |
|---|---:|
| Scheduled arrivals | 28830 |
| Observation duration (ms) | 48000 |
| Departures at observation end | 28827 |
| Remaining packets at observation end | 3 |
| Observation throughput (packets/s) | 600.5625 |
| Final departures after draining | 28830 |
| Remaining packets after draining | 0 |
| Drain duration (ms) | 7.5522 |
| Mean latency (ms) | 739.1813 |
| P99 latency (ms) | 2038.7104 |
| Processed events | 170072 |

Packet conservation was verified at the end of
the observation period and after draining.

### Current Limitations

- All processing queues remain unlimited.
- Manufacturing blocking is not yet implemented.
- The final warm-up duration has not been selected.
- Network-level performance statistics are not
  yet fully integrated.
- The preliminary latency results are based on
  a single replication.
- The latency calculations include packets
  completed during the drain period.
- Preliminary performance results must not be
  interpreted as final baseline estimates.
- The variance confidence intervals rely on
  a normal approximation to large Poisson counts.
- Statistical verification provides supporting
  evidence rather than proof of correctness.

## 22. Finite Buffer Implementation and Verification

### Capacity Interpretation

Node 3 has a configured finite capacity of K = 15.

Two interpretations are supported:

1. Total system capacity:
   K includes packets in service and waiting.

2. Waiting buffer capacity:
   K includes only packets waiting in the queue.

The baseline model provisionally adopts the
total system capacity interpretation, consistent
with conventional Kendall notation.

### Baseline Capacity Configuration

| Parameter | Total System | Waiting Buffer |
|---|---:|---:|
| Number of servers | 4 | 4 |
| Waiting capacity | 11 | 15 |
| Total system capacity | 15 | 19 |

All other processing nodes retain unlimited queues.

### Implementation

The resolve_queue_capacity() function converts
the configured capacity into waiting queue capacity.

Under the total system capacity interpretation:

    Queue capacity = K - Number of servers

Under the waiting buffer interpretation:

    Queue capacity = K

The can_accept_packet() method determines whether
a destination node can accommodate another packet.

A processing node can accept a packet when:

- At least one server is idle, or
- At least one waiting space is available.

The sink always accepts incoming packets.

### Deterministic Verification

The following states were verified for Node 3
under the total system capacity interpretation.

| State | Busy | Queue | Total | Accept |
|---|---:|---:|---:|---|
| Initial | 0 | 0 | 0 | True |
| All servers busy | 4 | 0 | 4 | True |
| Full capacity | 4 | 11 | 15 | False |
| One space available | 4 | 10 | 14 | True |

The capacity restriction correctly prevents
additional admissions when the node is full
and permits admissions when space becomes available.

### Unit Test Results

| Test category | Passed |
|---|---:|
| Capacity conversion | 8 |
| Input validation | 6 |
| Network initialization | 3 |
| Packet acceptance | 5 |
| Optimization compatibility | 2 |
| Total finite buffer tests | 24 |

All 24 finite buffer tests passed.

All 157 project unit tests passed.

### Capacity Optimization Compatibility

The configured capacity K remains fixed when
additional servers are allocated to Node 3.

Under the total system capacity interpretation,
adding servers reduces the available waiting capacity.

Under the waiting buffer interpretation,
adding servers increases the total system capacity.

Both behaviors were verified through unit tests.

### Current Limitations

- The interpretation of K = 15 remains provisional.
- Finite buffer functionality is disabled by default
  until manufacturing blocking is implemented.
- Packet acceptance has been verified independently
  of the full event-driven transfer mechanism.
- Blocking, unblocking, and packet conservation under
  finite-capacity conditions require further verification.

## 23. Manufacturing Blocking Implementation and Verification

### Blocking Policy

The network implements blocking after service
(BAS), also known as manufacturing blocking.

When a packet completes service but its destination
has no available capacity, the packet remains at
its upstream server.

The upstream server enters the BLOCKED state and
cannot process another packet until the blocked
packet is successfully transferred.

Packets are not discarded due to finite capacity.

### Unblocking Mechanism

Blocked transfers are maintained in a separate
FIFO queue for each destination.

When a departure creates available downstream
capacity, previously blocked packets are transferred
in the order in which they became blocked.

Unblocking is event-driven rather than based on
periodic polling.

The original routing destination is retained
throughout the blocking period.

### Timestamp Definitions

Service completion time and actual departure time
are recorded separately.

    Blocking time = Departure time
                    - Service completion time

    Residence time = Waiting time
                     + Service time
                     + Blocking time

### Blocking Probability

Blocking probability is defined as:

    Initially blocked transfer attempts
    -----------------------------------
    Total initial transfer attempts

Successful unblocking does not count as an
additional transfer attempt.

### Deterministic Verification

A small verification network was constructed
with the following parameters:

- Three simultaneous external arrivals
- Deterministic CPU routing
- One server at Node 3
- Node 3 total capacity of one packet
- Node 3 service time of 10 ms
- Other service times of 1 ms

| Packet | Completion (ms) | Departure (ms) | Blocking (ms) |
|---|---:|---:|---:|
| 1 | 2 | 2 | 0 |
| 2 | 2 | 12 | 10 |
| 3 | 3 | 22 | 19 |

All observed blocking durations matched the
manually calculated theoretical results.

The blocking probability was 2/3, and all three
packets successfully completed the network.

The final simulation clock was 34 ms.

FIFO unblocking and packet conservation were
verified.

### Unit Test Verification

All 22 manufacturing blocking unit tests passed.

All 179 project unit tests passed before finite
buffer functionality was enabled by default.

The tests covered:

- Server state transitions
- Blocked packet retention
- FIFO unblocking
- Service resumption
- Blocking duration
- Blocking probability
- Capacity restrictions
- Packet conservation
- Timestamp consistency

All 179 project unit tests also passed after
finite buffer functionality was enabled by default.

### Full Network Verification

Finite buffer functionality is enabled by default.

A preliminary full-network verification was
conducted using the original baseline configuration.

Experimental settings:

- Seed: 42
- Warm-up duration: 0 ms
- Observation duration: 48,000 ms
- Node 3 servers: 4
- Node 3 total capacity: 15
- Node 3 waiting capacity: 11

| Metric | Result |
|---|---:|
| External arrivals | 28830 |
| Observation departures | 28827 |
| Remaining packets at observation end | 3 |
| Throughput (packets/s) | 600.5625 |
| Maximum Node 3 occupancy | 8 |
| Maximum Node 3 queue length | 4 |
| Maximum Node 2 blocked servers | 0 |
| Transfer attempts to Node 3 | 25922 |
| Blocked attempts to Node 3 | 0 |
| Blocking probability | 0.0 |
| Observation event-level checks | 170068 |
| Final completed packets | 28830 |
| Final remaining packets | 0 |
| Mean latency (ms) | 739.1813 |
| P99 latency (ms) | 2038.7104 |
| Final simulation clock (ms) | 48007.5522 |
| Total processed events | 170072 |

Capacity restrictions and packet conservation
were verified after every processed event,
including the drain period.

No blocking occurred during this replication.

The maximum observed occupancy of Node 3 was
eight packets, below its configured capacity
of fifteen packets.

The finite-capacity and unlimited-capacity
models produced identical performance results
under the same seed and arrival configuration.

### Current Limitations

- The interpretation of K = 15 as total system
  capacity remains provisional.
- FIFO unblocking is an adopted modeling policy.
- Node 6 retains its direct routing to Node 7.
- The implementation assumes an acyclic network.
- The preliminary experiment uses one replication
  without a warm-up period.
- Blocking counters do not yet exclude warm-up
  observations automatically.
- Latency statistics include packets completed
  during the drain period.
- Network-level time-weighted statistics remain
  to be integrated.
- Zero observed blocking does not establish
  that the true blocking probability is zero.
- Preliminary results are not final baseline
  performance estimates.

## 24. Network Performance Measurement and Verification

### 24.1. Time-Weighted Statistics

Time-weighted statistics are collected independently for each of the seven processing nodes. Before each event changes the network state, the accumulated areas are updated using the previous state and the elapsed simulation time.

The following performance measures are calculated:

- Average queue length
- Average number of packets in the system
- Server utilization
- Server blocking fraction
- Server occupancy

Server utilization includes only active processing time. Blocking fraction represents the proportion of server time spent in the blocked state. Server occupancy is defined as the sum of utilization and blocking fraction.

### 24.2. Observation Period and Warm-up Exclusion

The simulation is divided into three phases:

1. Warm-up period
2. Observation period
3. Draining period

Statistics collected during warm-up are excluded from the observation results. Resetting statistics does not modify the network state, packet histories, future event list, or random number streams.

The observation window follows the half-open interval convention `[start_time, end_time)`. Events occurring at the observation start are included, whereas events occurring at the observation end are excluded.

An observation snapshot is recorded before draining to prevent post-observation activities from affecting time-weighted statistics, throughput, and blocking probability.

### 24.3. Network-Level Performance Metrics

Network throughput is calculated as the number of departures during the observation period divided by the observation duration.

Mean and 99th-percentile end-to-end latencies are calculated using the cohort of packets arriving at the network during the observation period. The network is drained after observation to obtain complete latency measurements for this cohort.

The blocking probability at Node 3 is defined as the number of initially blocked transfer attempts divided by the total number of initial transfer attempts during observation. Unblocking attempts are not counted as new transfer attempts.

If no transfer attempts occur, the blocking probability is undefined rather than zero.

### 24.4. Node-Level Performance Metrics

Node-level duration statistics are calculated using packets arriving at the corresponding node during the observation period.

Residence time includes waiting time, active service time, and manufacturing blocking time.

The following consistency relationship is verified:

$$
W = W_q + S + B
$$

where:

- $W$: Mean residence time
- $W_q$: Mean waiting time
- $S$: Mean service time
- $B$: Mean blocking time

Node population statistics are also checked against the relationship:

$$
L = L_q + c(U + B_f)
$$

where:

- $L$: Average number of packets in the system
- $L_q$: Average queue length
- $c$: Number of servers
- $U$: Server utilization
- $B_f$: Server blocking fraction

### 24.5. Little's Law Verification

Little's Law is evaluated for all seven processing nodes at both the system and queue levels.

Two complementary approaches are implemented:

- Conventional verification using arrival rates and mean residence or waiting times.
- Boundary-corrected verification using the overlap between individual packet residence or waiting intervals and the observation window.

The conventional relationships are:

$$
L = \lambda W
$$

$$
L_q = \lambda W_q
$$

The boundary-corrected approach accounts for packets entering before observation or departing after observation. It provides a finite-window sample-path consistency check without requiring stationary arrival conditions.

### 24.6. Deterministic Verification

Deterministic experiments were conducted to verify:

- Time-weighted statistics
- Warm-up exclusion
- Observation boundary handling
- Packet cohort selection
- Network-level performance metrics
- Node-level performance metrics
- Manufacturing blocking
- Little's Law

All deterministic integration checks and network performance metric unit tests passed. The complete regression test suite also passed.

In the deterministic blocking scenario, Node 2 exhibited an average system population of 0.825 and an average queue length of 0.025 over a 40 ms observation period.

Both values agreed with the corresponding Little's Law calculations.

A second deterministic scenario included observation boundary effects. The observed average population at Node 2 was 1.7 packets, which was reproduced by the boundary-corrected calculation even though the conventional calculation was undefined.

### 24.7. Full-Network Verification

A preliminary full-network experiment was conducted under the following conditions:

| Parameter | Value |
|---|---:|
| Random seed | 42 |
| Warm-up duration | 0 ms |
| Observation duration | 48,000 ms |
| Minimum arrival rate | 300 packets/s |
| Peak arrival rate | 900 packets/s |
| Finite buffer | Enabled |
| Manufacturing blocking | Enabled |
| Draining | Enabled |
| Number of replications | 1 |

The following results were obtained:

| Metric | Result |
|---|---:|
| Observation arrivals | 28,830 |
| Observation departures | 28,827 |
| Remaining packets at observation end | 3 |
| Throughput (packets/s) | 600.5625 |
| Mean end-to-end latency (ms) | 739.181256 |
| P99 end-to-end latency (ms) | 2,038.710369 |
| Observed Node 3 blocking probability | 0 |
| Remaining packets after draining | 0 |
| Processed events | 170,072 |

The results reproduced the previous baseline experiment under identical conditions.

All seven processing nodes passed both system-level and queue-level boundary-corrected Little's Law verification.

The maximum conventional system-level relative error was approximately 0.00394%.

The following additional verification checks passed:

- Packet conservation
- Complete latency cohort
- Server occupancy consistency
- Node population consistency
- Residence time decomposition
- Complete network drainage

### 24.8. Preliminary Bottleneck Identification

Node 1 exhibited the highest server utilization, average queue length, and mean waiting time.

| Node | Utilization (%) | Average Queue Length | Mean Waiting Time (ms) |
|---|---:|---:|---:|
| 1 | 80.0771 | 431.080448 | 717.719788 |
| 2 | 59.8878 | 0.499374 | 0.831424 |
| 3 | 31.4670 | 0.010039 | 0.018590 |
| 4 | 35.2280 | 0.015641 | 0.047989 |
| 5 | 56.7990 | 0.351555 | 1.641980 |
| 6 | 58.5404 | 0.865685 | 14.289161 |
| 7 | 52.5768 | 0.135173 | 0.225062 |

The mean residence time at Node 1 was approximately 721.72 ms, consisting of 717.72 ms of waiting time and 4.00 ms of active service time.

Approximately 99.45% of the residence time at Node 1 was attributable to queueing.

These observations are consistent with the theoretical capacity analysis identifying Node 1 as the potential primary bottleneck.

No manufacturing blocking was observed under the preliminary baseline conditions. However, manufacturing blocking behavior was successfully verified in controlled deterministic experiments.

### 24.9. Verification Figures

#### Server Utilization

![Server Utilization by Node](../results/figures/network_node_utilization.png)

#### Average Queue Length

![Average Queue Length by Node](../results/figures/network_node_queue_length.png)

A logarithmic scale is used to accommodate the substantial differences in average queue lengths across nodes.

#### Residence Time Breakdown

![Node-Level Residence Time Breakdown](../results/figures/network_node_latency_breakdown.png)

#### Little's Law Verification

![Little's Law Verification](../results/figures/network_littles_law_verification.png)

The observed and reconstructed average populations agree closely across all seven processing nodes.

### 24.10. Limitations

The full-network verification experiment represents a single replication without warm-up. Its results are intended for implementation verification and preliminary performance analysis rather than final statistical inference.

The absence of observed manufacturing blocking does not establish that the true blocking probability is zero.

The boundary-corrected Little's Law verification demonstrates consistency between time-weighted statistics and packet-level records, rather than independently establishing the validity of the entire simulation model.

The preliminary figures will be refined after the final replication experiments.

The final warm-up duration, independent replications, confidence intervals, traffic sensitivity analysis, and resource allocation experiments will be addressed in subsequent stages.

### 24.11. Reproducibility

The verification procedures and visualization scripts are available in:

- `tests/test_network_metrics.py`
- `experiments/verify_network_metrics.py`
- `experiments/plot_network_metrics.py`

Verification tables:

- `results/tables/network_metrics_verification.csv`
- `results/tables/node_metrics_verification.csv`
- `results/tables/littles_law_verification.csv`

Verification figures:

- `results/figures/network_node_utilization.png`
- `results/figures/network_node_queue_length.png`
- `results/figures/network_node_latency_breakdown.png`
- `results/figures/network_littles_law_verification.png`

All verification figures are also available in PDF format.

---

## 25. Final Network Integration and Verification

### 25.1. Common Random Numbers (CRN)

Common Random Numbers (CRN) were implemented to support
paired comparisons between alternative resource allocation
configurations.

A packet-level random number generation approach was
adopted to maintain synchronization even when changes
in server capacity alter the order of simulation events.

Each packet-level random stream is determined by:

- Replication seed
- Packet ID
- Node ID
- Random purpose (service or routing)

The same replication seed is used across competing
configurations, while different seeds are used across
independent replications.

CRN is disabled by default to preserve compatibility
with the previously verified simulation model.

### 25.2. CRN Verification

A full-network verification was conducted using Seed 42
and a 48-second observation period without warm-up.

The baseline configuration contained 22 servers, while
the upgraded configuration contained 24 servers, with
two additional servers assigned to Node 1.

| Verification Metric | Result |
|---|---:|
| Matched arrival times | 28,830 |
| Matched routing paths | 28,830 |
| Matched service times | 141,248 |
| Packets with different latencies | 23,505 |
| Complete network drainage | PASS |

All arrival times, routing paths, and service times
were synchronized across the two configurations.

Differences in packet latency resulted from changes
in network operation rather than changes in the
underlying random inputs.

Eight additional automated tests were implemented
to verify CRN functionality.

### 25.3. Resource Configuration

A resource configuration utility was implemented in
`src/resources.py` to support baseline and upgraded
network configurations.

The utility enforces the following requirements:

- The original baseline configuration is preserved.
- Each upgraded configuration contains exactly two
  additional servers.
- Additional servers can only be assigned to valid
  processing nodes.
- Server allocations must be positive integers.
- Non-resource model parameters remain unchanged.
- The configured finite-buffer interpretation is preserved.

The following configurations were used for verification.

| Configuration | Allocation | Total Servers |
|---|---|---:|
| Baseline | None | 22 |
| Upgrade A | Node 1 +2 | 24 |
| Upgrade B | Node 1 +1, Node 6 +1 | 24 |
| Upgrade C | Node 2 +1, Node 5 +1 | 24 |
| Upgrade D | Node 3 +2 | 24 |

Under the total-system capacity interpretation,
adding two servers to Node 3 reduces its waiting
queue capacity from 11 to 9 while preserving its
total capacity of 15 packets.

Twenty-two automated resource configuration tests
were implemented and passed.

These configurations were selected for functional
verification and do not represent the final
optimization alternatives.

### 25.4. Final Integration Verification

The final integration experiment combined all major
simulation components:

- Nonhomogeneous Poisson arrivals
- Multi-node network routing
- Heterogeneous service distributions
- Finite-buffer management
- Manufacturing blocking
- Common Random Numbers
- Warm-up and observation boundaries
- Post-observation network drainage
- Network and node-level performance metrics
- Little's Law verification

The experiment used the following settings.

| Parameter | Value |
|---|---|
| Random seed | 42 |
| Warm-up duration | 5,000 ms |
| Observation duration | 48,000 ms |
| Minimum arrival rate | 0.3 packets/ms |
| Peak arrival rate | 0.9 packets/ms |
| Baseline servers | 22 |
| Upgrade servers | 24 |
| Upgrade allocation | Node 1 +2 |
| CRN | Enabled |
| Finite buffer | Enabled |
| Post-observation drainage | Enabled |

The warm-up duration and upgrade allocation were
selected for integration verification only.

### 25.5. Integration Verification Results

| Verification Metric | Baseline | Upgrade |
|---|---:|---:|
| Scheduled arrivals | 30,252 | 30,252 |
| Observation arrivals | 28,707 | 28,707 |
| Observation departures | 28,711 | 28,711 |
| Initial population | 8 | 8 |
| Final observation population | 4 | 4 |
| Remaining packets after drainage | 0 | 0 |
| Incomplete observation packets | 0 | 0 |
| Packet conservation | PASS | PASS |
| Boundary-corrected Little's Law | 7/7 PASS | 7/7 PASS |

CRN synchronization was verified for all 30,252
packets and 148,231 service times.

The packet conservation relationship was satisfied
in both configurations:

Initial population + Arrivals
= Departures + Final population

8 + 28,707 = 28,711 + 4

### 25.6. Preliminary Performance Comparison

| Metric | Baseline | Upgrade |
|---|---:|---:|
| Throughput (packets/s) | 598.145833 | 598.145833 |
| Mean latency (ms) | 846.276778 | 26.939132 |
| P99 latency (ms) | 2287.408010 | 100.171948 |
| Node 3 blocking probability | 0.0 | 0.0 |

The upgraded configuration reduced mean latency
by approximately 96.82% and P99 latency by
approximately 95.62%.

These preliminary results are consistent with
the theoretical capacity analysis identifying
Node 1 as a potential bottleneck.

However, these results are based on a single
replication and should not be interpreted as
statistically validated optimization results.

### 25.7. Automated Test Summary

| Test Category | Number of Tests |
|---|---:|
| Previously implemented tests | 227 |
| CRN tests | 8 |
| Resource configuration tests | 22 |
| Total | 257 |

All 257 automated tests passed.

### 25.8. Limitations and Remaining Work

The final integration verification confirms
functional consistency under the tested conditions.

The following tasks remain:

- Determine an appropriate warm-up duration.
- Conduct independent simulation replications.
- Estimate performance metrics and confidence intervals.
- Identify and evaluate resource allocation alternatives.
- Perform paired statistical comparisons using CRN.
- Conduct arrival parameter sensitivity analysis.

The absence of observed blocking in this experiment
does not establish that blocking is impossible under
other traffic conditions.

### 25.9. Reproducibility

Run the automated test suite:

    python -m pytest tests/ -q

Run the final integration verification:

    python -m experiments.verify_final_integration

The integration verification script is located at:

`experiments/verify_final_integration.py`

---

## 26. Warm-up Analysis and Initialization Bias

### 26.1. Objective

The network simulation is initialized with empty
queues, idle servers, and no packets in the system.

A warm-up period was introduced to reduce the
influence of these artificial initial conditions
on the subsequent performance measurements.

Since the observation period represents
time-varying peak-hour traffic, the warm-up
analysis was conducted separately under a
constant modest arrival rate.

### 26.2. Pilot Experiment Design

| Parameter | Value |
|---|---|
| Resource configuration | Baseline |
| Number of replications | 20 |
| Random seeds | 1000–1019 |
| Pilot duration | 20,000 ms |
| Sampling interval | 100 ms |
| Arrival rate | 0.3 packets/ms |
| Samples per replication | 201 |
| Total samples | 4,020 |
| CRN mode | Enabled |
| Moving average window | 11 observations |

The pilot experiment recorded the following
instantaneous network states:

- Total network population
- Node-level population
- Node-level queue length
- Number of busy servers
- Number of blocked servers
- Server occupancy

All data collection checks passed, and no missing
values were observed.

### 26.3. Welch's Method

Welch's method was applied by calculating
across-replication averages at each sampling
time and smoothing the resulting trajectories
using a centered moving average.

The moving average window contained 11
observations, corresponding to a span of
1,000 ms between the first and last sampling
points in a complete window.

Shorter windows were used at the boundaries.

The total network population was used as the
primary stabilization indicator, while
node-level population, queue length, and
server occupancy were used as supplementary
indicators.

### 26.4. Visual Analysis

The total network population approached a
relatively stable level within the early
portion of the pilot experiment.

The smoothed network population generally
fluctuated around approximately 5.4–6.1 packets
after the initial transient period.

Node-level population and server occupancy
also fluctuated around relatively stable
levels without persistent upward or downward
trends.

The observed server occupancy levels were
consistent with the theoretical nominal
utilization levels under modest traffic.

#### Total Network Population

![Network Population](../results/figures/warmup_network_population.png)

#### Node Population

![Node Population](../results/figures/warmup_node_population.png)

#### Node Queue Length

![Node Queue Length](../results/figures/warmup_node_queue_length.png)

#### Server Occupancy

![Server Occupancy](../results/figures/warmup_node_occupancy.png)

### 26.5. Quantitative Evaluation

The interval from 10 to 20 seconds was selected
as a reference period for descriptive comparison.

The reference mean network population was 5.7605.

| Node | Reference Mean Population |
|---|---:|
| Node 1 | 1.2550 |
| Node 2 | 0.6600 |
| Node 3 | 0.6250 |
| Node 4 | 0.8670 |
| Node 5 | 0.8850 |
| Node 6 | 0.3965 |
| Node 7 | 1.0720 |

The relative difference was calculated as:

D = |Interval Mean - Reference Mean|
    / Reference Mean × 100%

| Interval (s) | Network Mean | Network Difference (%) | Mean Node Difference (%) | Max Node Difference (%) |
|---|---:|---:|---:|---:|
| 0–0.5 | 4.1700 | 27.6105 | 27.5296 | 35.5932 |
| 0.5–1 | 5.4500 | 5.3902 | 15.9523 | 32.8000 |
| 1–2 | 5.6200 | 2.4390 | 7.9727 | 15.9091 |
| 2–3 | 5.9650 | 3.5500 | 5.8022 | 18.5372 |
| 3–5 | 5.6975 | 1.0937 | 3.9037 | 8.4000 |
| 5–10 | 5.6720 | 1.5363 | 4.3804 | 9.4578 |

Both evaluated intervals after 3 seconds
exhibited:

- Network population differences below 2%.
- Mean node population differences below 5%.
- Maximum node population differences below 10%.

These descriptive observations supported
the selection of a conservative warm-up
duration.

### 26.6. Selected Warm-up Duration

A warm-up duration of 3,000 ms was selected
based on the combined visual and quantitative
analysis.

Although the total network population appeared
to stabilize earlier, node-level population
differences were also considered to reduce
the potential influence of initialization
bias across individual processing nodes.

The selected warm-up duration was recorded
in `src/config.py`.

### 26.7. Final Experiment Timeline

| Phase | Simulation Time |
|---|---|
| Warm-up | 0–3,000 ms |
| Observation | 3,000–51,000 ms |
| Peak arrival rate | 27,000 ms |
| Arrival cutoff | 51,000 ms |
| Drainage | After 51,000 ms |

The arrival rate remains constant at
0.3 packets/ms during warm-up.

During the 48-second observation period,
the arrival rate follows the specified
squared-sine NHPP intensity function.

Warm-up observations are excluded from
performance measurements, while the network
state is preserved at the observation boundary.

### 26.8. Limitations

The selected warm-up duration is an empirical
choice rather than a mathematically proven
convergence time.

The interval comparisons are descriptive and
do not constitute a formal stationarity or
equivalence test.

The comparison intervals have different
lengths and therefore different levels of
sampling variability.

The pilot analysis was conducted using the
baseline configuration under modest traffic.

The appropriateness of the selected warm-up
duration should be reconsidered if the
initial traffic conditions change substantially.

Instantaneous state samples should not be
interpreted as exact time-weighted statistics.

The time-varying observation period is not
assumed to be stationary.

### 26.9. Reproducibility

Generate the pilot simulation data:

    python -m experiments.warmup_analysis

Generate Welch statistics and visualizations:

    python -m experiments.plot_warmup_analysis

Evaluate candidate warm-up intervals:

    python -m experiments.evaluate_warmup

Output tables:

- `results/tables/warmup_pilot_samples.csv`
- `results/tables/warmup_replication_means.csv`
- `results/tables/warmup_welch_smoothed.csv`
- `results/tables/warmup_interval_comparison.csv`

---

## 27. Independent Replication Framework

### 27.1. Objective

A reusable experimental framework was developed
to automate independent simulation replications,
performance measurement, verification, and
result collection.

The same framework supports baseline experiments,
resource allocation experiments, and traffic
sensitivity analysis.

### 27.2. Framework Architecture

The experimental framework is implemented in
`experiments/replication_runner.py`.

It consists of three main functions:

| Function | Purpose |
|---|---|
| `run_replication()` | Execute one simulation replication and collect performance metrics |
| `run_experiment()` | Execute multiple independent replications |
| `save_experiment_results()` | Export replication-level results to CSV files |

Each replication creates a new simulation
instance to prevent state information from
being carried over between replications.

### 27.3. Random Seed Management

The main experiments use eight independent
replications with random seeds 2000–2007.

| Replication | Random Seed |
|---|---:|
| 1 | 2000 |
| 2 | 2001 |
| 3 | 2002 |
| 4 | 2003 |
| 5 | 2004 |
| 6 | 2005 |
| 7 | 2006 |
| 8 | 2007 |

Different seeds are used across replications.

The same replication seeds are reused across
alternative system configurations to support
Common Random Numbers (CRN) and paired
statistical comparisons.

The experimental seeds are separate from those
used in the warm-up pilot study.

### 27.4. Replication Procedure

Each replication performs the following steps:

1. Create the specified resource configuration.
2. Initialize a new network simulation.
3. Generate NHPP arrival times.
4. Execute the warm-up period.
5. Execute the observation period.
6. Drain the remaining packets.
7. Collect network-level performance metrics.
8. Collect node-level performance metrics.
9. Verify Little's Law.
10. Validate simulation integrity.

### 27.5. Default Experimental Settings

| Parameter | Value |
|---|---|
| Number of replications | 8 |
| Warm-up duration | 3,000 ms |
| Observation duration | 48,000 ms |
| Minimum arrival rate | 0.3 packets/ms |
| Peak arrival rate | 0.9 packets/ms |
| CRN | Enabled |
| Finite buffer | Enabled |
| Drainage | Enabled |

The framework allows experimental parameters
to be overridden without modifying the core
simulation engine.

### 27.6. Results Collection

Four replication-level result tables are
generated for each experimental scenario.

| Table | Expected Rows for 8 Replications |
|---|---:|
| Network metrics | 8 |
| Node metrics | 56 |
| Little's Law verification | 56 |
| Replication verification | 8 |

Each result includes experimental metadata,
including the scenario name, replication
number, random seed, resource allocation,
arrival rates, and observation duration.

Replication-level results are preserved
to support subsequent confidence interval
estimation and paired statistical comparisons.

### 27.7. Automatic Verification

Each replication is checked for:

- Packet conservation.
- Complete drainage.
- Complete latency samples.
- Correct observation boundaries.
- Boundary-corrected Little's Law for L.
- Boundary-corrected Little's Law for Lq.

The experiment raises an error if any required
verification condition fails.

The framework also checks the expected number
of result records and the uniqueness of
replication seeds.

### 27.8. Framework Verification Experiment

A shortened experiment was conducted to verify
the replication framework before executing
the full baseline experiments.

| Parameter | Value |
|---|---|
| Configuration | Baseline |
| Replications | 2 |
| Random seeds | 9000–9001 |
| Warm-up duration | 1,000 ms |
| Observation duration | 5,000 ms |

#### Performance Results

| Metric | Replication 1 | Replication 2 |
|---|---:|---:|
| Observation arrivals | 2893 | 3033 |
| Throughput (packets/s) | 578.2 | 607.2 |
| Mean latency (ms) | 84.312605 | 107.430097 |
| P99 latency (ms) | 202.501829 | 255.500078 |

#### Result Table Dimensions

| Table | Rows | Columns |
|---|---:|---:|
| Network metrics | 2 | 22 |
| Node metrics | 14 | 28 |
| Little's Law | 14 | 25 |
| Verification | 2 | 22 |

All required replication verification checks
passed for both replications.

The observed table dimensions matched the
expected number of replication-level and
node-level records.

### 27.9. Limitations

The shortened verification experiment was
designed to validate the experimental
framework rather than estimate baseline
network performance.

Its results are excluded from the final
statistical analysis.

Different random seeds are used to construct
independent replications, while matching seeds
are intentionally used across configurations
for paired comparisons.

The effectiveness of CRN in reducing the
variance of paired differences will be
evaluated during the optimization experiments.

CSV export and full-duration experiment
execution will be verified during the
baseline experiment stage.

---

## 28. Baseline Simulation Experiments

### 28.1. Objective

The baseline experiment was conducted to evaluate
the performance of the original network configuration
before introducing additional computational resources.

The baseline results provide a reference for
subsequent bottleneck identification, resource
allocation, and statistical comparisons.

### 28.2. Experimental Configuration

| Parameter | Value |
|---|---|
| Scenario | Baseline |
| Total servers | 22 |
| Additional servers | 0 |
| Independent replications | 8 |
| Random seeds | 2000–2007 |
| Warm-up duration | 3,000 ms |
| Observation duration | 48,000 ms |
| Minimum arrival rate | 300 packets/s |
| Peak arrival rate | 900 packets/s |
| Expected average arrival rate | 600 packets/s |
| CRN | Enabled |
| Finite buffer | Enabled |
| Drainage | Enabled |

### 28.3. Network-Level Performance

| Replication | Seed | Arrivals | Throughput (packets/s) | Mean Latency (ms) | P99 Latency (ms) |
|---|---:|---:|---:|---:|---:|
| 1 | 2000 | 28775 | 599.5000 | 774.0367 | 2105.0803 |
| 2 | 2001 | 28867 | 601.5000 | 801.5810 | 2253.1655 |
| 3 | 2002 | 28738 | 598.6667 | 812.2730 | 2131.2501 |
| 4 | 2003 | 28708 | 598.1458 | 795.1537 | 2117.7523 |
| 5 | 2004 | 28837 | 600.8958 | 872.5766 | 2243.3188 |
| 6 | 2005 | 28735 | 598.7292 | 757.8236 | 2002.7448 |
| 7 | 2006 | 28803 | 600.0625 | 826.2573 | 2267.2863 |
| 8 | 2007 | 28860 | 601.2917 | 793.9823 | 2134.7025 |

#### Replication Averages

| Metric | Mean |
|---|---:|
| Observation arrivals | 28790.3750 |
| Throughput (packets/s) | 599.8490 |
| Mean latency (ms) | 804.2105 |
| P99 latency (ms) | 2156.9126 |
| Node 3 blocking probability | 0.0000 |

The average throughput was close to the theoretical
average arrival rate of 600 packets/s.

However, the network experienced substantial
end-to-end latency, particularly in the upper
tail of the latency distribution.

The average replication-level P99 latency was
approximately 2.68 times the mean latency.

### 28.4. Node Utilization and Congestion

| Node | Utilization (%) | Average Queue Length | Average Population | Blocking Fraction (%) |
|---|---:|---:|---:|---:|
| 1 | 79.9862 | 469.2130 | 471.6126 | 0.0 |
| 2 | 59.8211 | 0.5468 | 1.7433 | 0.0 |
| 3 | 31.5132 | 0.0108 | 1.2713 | 0.0 |
| 4 | 35.0262 | 0.0154 | 1.7667 | 0.0 |
| 5 | 57.5555 | 0.4025 | 2.1292 | 0.0 |
| 6 | 59.9300 | 1.0213 | 1.6206 | 0.0 |
| 7 | 52.4913 | 0.1378 | 2.2374 | 0.0 |

Node 1 exhibited the highest average utilization
and substantially greater queue congestion than
all other processing nodes.

The average queue length at Node 1 was
approximately 459 times that of Node 6,
which exhibited the second-highest average
queue length.

### 28.5. Node Latency Breakdown

| Node | Waiting (ms) | Service (ms) | Blocking (ms) | Residence (ms) | Waiting Share (%) |
|---|---:|---:|---:|---:|---:|
| 1 | 782.2575 | 4.0006 | 0.0 | 786.2581 | 99.4912 |
| 2 | 0.9116 | 1.9947 | 0.0 | 2.9063 | 31.3678 |
| 3 | 0.0200 | 2.3349 | 0.0 | 2.3549 | 0.8478 |
| 4 | 0.0475 | 5.4076 | 0.0 | 5.4551 | 0.8707 |
| 5 | 1.8631 | 7.9933 | 0.0 | 9.8564 | 18.9022 |
| 6 | 17.0029 | 9.9941 | 0.0 | 26.9970 | 62.9808 |
| 7 | 0.2297 | 3.5003 | 0.0 | 3.7299 | 6.1574 |

Approximately 99.49% of the mean residence
time at Node 1 was attributable to queueing
delay rather than service time.

This result suggests that insufficient
processing capacity during peak traffic
is the primary source of network latency.

### 28.6. Node Arrival and Throughput Rates

| Node | Arrival Rate (packets/s) | Throughput (packets/s) |
|---|---:|---:|
| 1 | 599.7995 | 599.8099 |
| 2 | 599.8099 | 599.8125 |
| 3 | 539.8490 | 539.8672 |
| 4 | 323.8411 | 323.8646 |
| 5 | 216.0260 | 216.0156 |
| 6 | 59.9635 | 59.9714 |
| 7 | 599.8516 | 599.8490 |

The observed node arrival rates were consistent
with the specified routing probabilities.

Small differences between arrival and departure
rates are attributable to changes in node
population across the observation boundaries.

### 28.7. Preliminary Bottleneck Identification

Node 1 was identified as the primary baseline
bottleneck based on the combined evidence from:

- Theoretical processing capacity.
- Average server utilization.
- Average queue length.
- Mean waiting time.
- Mean residence time.

The nominal processing capacity of Node 1
is 750 packets/s, while the peak external
arrival intensity is 900 packets/s.

Although the average utilization remained
below 100%, temporary overload during peak
traffic can generate substantial queue
accumulation and latency.

Node 6 was identified as a potential secondary
bottleneck due to its relatively high waiting
time and single-server configuration.

Node 5 was also identified as a potential
candidate for resource allocation.

The final resource allocation recommendation
will be determined through comparative
simulation experiments and paired statistical
tests.

### 28.8. Blocking Analysis

No blocking events were observed at Node 3
during the eight baseline observation periods.

The observed blocking fractions and mean
blocking times were also zero across all
processing nodes.

These results indicate that finite-buffer
blocking was not an observed contributor to
baseline latency under the selected traffic
conditions.

However, the absence of observed blocking
does not establish that the underlying
blocking probability is exactly zero.

### 28.9. Little's Law Verification

| Node | Maximum Conventional L Error (%) | Maximum Conventional Lq Error (%) | Corrected L Passes | Corrected Lq Passes |
|---|---:|---:|---:|---:|
| 1 | 0.000017 | 0.000000 | 8/8 | 8/8 |
| 2 | 0.003069 | 0.000000 | 8/8 | 8/8 |
| 3 | 0.007089 | 0.000000 | 8/8 | 8/8 |
| 4 | 0.016429 | 0.000000 | 8/8 | 8/8 |
| 5 | 0.018898 | 0.000000 | 8/8 | 8/8 |
| 6 | 0.020227 | 0.009483 | 8/8 | 8/8 |
| 7 | 0.005017 | 0.000000 | 8/8 | 8/8 |

All 56 boundary-corrected L checks and
all 56 boundary-corrected Lq checks passed.

The maximum conventional relative error
was below 0.021% across all processing nodes.

The results provide evidence of consistency
between time-weighted population statistics
and packet-level duration measurements.

### 28.10. Simulation and CSV Verification

All eight baseline replications passed the
required simulation integrity checks.

| Output Table | Rows | Columns | Missing Values |
|---|---:|---:|---:|
| Network metrics | 8 | 22 | 0 |
| Node metrics | 56 | 28 | 0 |
| Little's Law | 56 | 25 | 0 |
| Verification | 8 | 22 | 0 |

Additional CSV structural checks confirmed:

- Correct replication identifiers.
- Correct random seed assignments.
- Complete node-level records.
- No duplicate records.
- No missing values.
- Successful simulation integrity checks.

The total baseline experiment execution
time was 45.42 seconds on the development
machine.

### 28.11. Limitations

The results presented in this section are
descriptive averages across eight independent
replications.

Statistical uncertainty will be quantified
using 95% confidence intervals in the next
analysis stage.

The reported P99 latency is the mean of
replication-level P99 estimates rather than
the percentile of pooled packet-level data.

The node-level latency statistics are based
on node-specific visit cohorts. Therefore,
unweighted sums of node residence times
should not be interpreted as end-to-end
network latency.

The baseline bottleneck identification
applies to the selected traffic and
resource configuration.

Additional experiments are required to
evaluate bottleneck migration after resource
upgrades and under alternative traffic
conditions.

### 28.12. Reproducibility

Execute the full baseline experiment:

    python -m experiments.run_baseline

Generated result files:

- `results/tables/baseline_network.csv`
- `results/tables/baseline_nodes.csv`
- `results/tables/baseline_littles_law.csv`
- `results/tables/baseline_verification.csv`

The preliminary node analysis was conducted
using the saved replication-level CSV files.
Formal statistical summaries will be generated
in the subsequent confidence interval stage.

---

## 29. Confidence Interval Estimation

### 29.1. Objective

Confidence intervals were calculated to quantify
the statistical uncertainty associated with
baseline performance estimates.

The analysis was based on eight independent
simulation replications rather than individual
packet-level observations.

### 29.2. Statistical Methodology

Student's t confidence intervals were calculated
using the following formula:

$$
\bar{X} \pm t_{1-\alpha/2,n-1}
\frac{s}{\sqrt{n}}
$$

where:

- $\bar{X}$ is the sample mean.
- $s$ is the sample standard deviation.
- $n$ is the number of independent replications.
- $\alpha$ is the significance level.

The statistical configuration was:

| Parameter | Value |
|---|---:|
| Independent replications | 8 |
| Confidence level | 95% |
| Significance level | 0.05 |
| Degrees of freedom | 7 |
| t critical value | 2.364624 |

The sample standard deviation was calculated
using the sample variance denominator of n - 1.

### 29.3. Reusable Statistical Analysis

A reusable confidence interval function was
implemented in `experiments/statistical_analysis.py`.

The function calculates:

- Sample size.
- Sample mean.
- Sample standard deviation.
- Standard error.
- Degrees of freedom.
- Confidence level.
- t critical value.
- Lower and upper confidence limits.
- Confidence interval half width.
- Relative half width.
- Minimum and maximum observations.
- Zero-variance indicator.

Relative half width was calculated as:

$$
\text{Relative Half Width}
=
\frac{\text{Half Width}}{|\bar{X}|}
\times 100
$$

Relative half width is undefined when the
sample mean is zero.

### 29.4. Network-Level Confidence Intervals

| Metric | Mean | Standard Deviation | Lower 95% CI | Upper 95% CI | Relative Half Width (%) |
|---|---:|---:|---:|---:|---:|
| Throughput (packets/s) | 599.848958 | 1.288579 | 598.771680 | 600.926237 | 0.179592 |
| Mean latency (ms) | 804.210503 | 34.807118 | 775.111024 | 833.309982 | 3.618391 |
| P99 latency (ms) | 2156.912571 | 91.067252 | 2080.778443 | 2233.046699 | 3.529773 |
| Node 3 blocking probability | 0.0 | 0.0 | 0.0 | 0.0 | N/A |

The theoretical average arrival rate of
600 packets/s falls within the estimated
throughput confidence interval.

The three non-zero network-level performance
metrics exhibited relative half widths below 4%.

### 29.5. Node Utilization Confidence Intervals

Utilization values are expressed as proportions.

| Node | Mean | Lower 95% CI | Upper 95% CI | Relative Half Width (%) |
|---|---:|---:|---:|---:|
| 1 | 0.799862 | 0.798177 | 0.801547 | 0.210702 |
| 2 | 0.598211 | 0.596515 | 0.599908 | 0.283555 |
| 3 | 0.315132 | 0.314305 | 0.315958 | 0.262345 |
| 4 | 0.350262 | 0.347627 | 0.352896 | 0.752106 |
| 5 | 0.575555 | 0.572734 | 0.578375 | 0.490032 |
| 6 | 0.599300 | 0.589457 | 0.609143 | 1.642408 |
| 7 | 0.524913 | 0.524197 | 0.525629 | 0.136443 |

Node 1 exhibited the highest estimated
average utilization.

### 29.6. Average Queue Length Confidence Intervals

| Node | Mean | Lower 95% CI | Upper 95% CI | Relative Half Width (%) |
|---|---:|---:|---:|---:|
| 1 | 469.213013 | 451.461152 | 486.964875 | 3.783327 |
| 2 | 0.546843 | 0.525749 | 0.567937 | 3.857412 |
| 3 | 0.010779 | 0.010312 | 0.011247 | 4.337503 |
| 4 | 0.015384 | 0.013927 | 0.016841 | 9.472800 |
| 5 | 0.402493 | 0.380328 | 0.424658 | 5.506844 |
| 6 | 1.021260 | 0.880284 | 1.162236 | 13.804161 |
| 7 | 0.137768 | 0.134320 | 0.141216 | 2.502639 |

The confidence interval for Node 1 was
substantially higher than those of all
other processing nodes.

This provides additional descriptive
evidence of severe congestion at Node 1.

### 29.7. Mean Waiting Time Confidence Intervals

All waiting times are expressed in milliseconds.

| Node | Mean | Lower 95% CI | Upper 95% CI | Relative Half Width (%) |
|---|---:|---:|---:|---:|
| 1 | 782.257509 | 753.250568 | 811.264449 | 3.708106 |
| 2 | 0.911649 | 0.877451 | 0.945848 | 3.751317 |
| 3 | 0.019965 | 0.019133 | 0.020798 | 4.168911 |
| 4 | 0.047498 | 0.043057 | 0.051939 | 9.350164 |
| 5 | 1.863070 | 1.763263 | 1.962878 | 5.357153 |
| 6 | 17.002922 | 14.841946 | 19.163898 | 12.709440 |
| 7 | 0.229668 | 0.223987 | 0.235350 | 2.473787 |

Node 1 exhibited substantially greater
queueing delay than all other nodes.

Node 6 exhibited the second-highest mean
waiting time and relatively greater
statistical uncertainty.

### 29.8. Mean Residence Time Confidence Intervals

All residence times are expressed in milliseconds.

| Node | Mean | Lower 95% CI | Upper 95% CI | Relative Half Width (%) |
|---|---:|---:|---:|---:|
| 1 | 786.258148 | 757.246524 | 815.269771 | 3.689834 |
| 2 | 2.906320 | 2.870660 | 2.941981 | 1.227009 |
| 3 | 2.354886 | 2.351116 | 2.358655 | 0.160084 |
| 4 | 5.455089 | 5.426153 | 5.484025 | 0.530440 |
| 5 | 9.856365 | 9.743068 | 9.969662 | 1.149476 |
| 6 | 26.997011 | 24.831289 | 29.162733 | 8.022082 |
| 7 | 3.729944 | 3.720422 | 3.739466 | 0.255293 |

### 29.9. Statistical Precision

The relative half widths of the three non-zero
network-level performance metrics were:

| Metric | Relative Half Width (%) |
|---|---:|
| Throughput | 0.179592 |
| Mean latency | 3.618391 |
| P99 latency | 3.529773 |

Node 6 exhibited relatively greater uncertainty
in its queue length and waiting time estimates.

| Metric | Relative Half Width (%) |
|---|---:|
| Node 6 average queue length | 13.804161 |
| Node 6 mean waiting time | 12.709440 |

The original eight-replication design was
retained for subsequent experiments.

This decision was based on the observed
precision of the primary performance metrics
and the required experimental design.

It does not establish that eight replications
are sufficient for every performance metric.

### 29.10. Zero-Variance Metrics

A total of 15 metrics exhibited zero sample
variance:

- Node 3 blocking probability.
- Mean blocking time at all seven processing nodes.
- Blocking fraction at all seven processing nodes.

All observed values for these metrics were zero.

Consequently, the Student's t formula produced
degenerate intervals of [0, 0].

These intervals should not be interpreted as
evidence that the underlying blocking probability
or expected blocking time is necessarily zero.

The corresponding relative half widths were
stored as missing values because division by
a zero mean is undefined.

### 29.11. Statistical Verification

All 67 confidence intervals were independently
checked against the corresponding SciPy
statistical calculations.

| Verification Item | Result |
|---|---|
| Confidence intervals verified | 67/67 |
| Sample sizes | PASS |
| Degrees of freedom | PASS |
| Sample statistics | PASS |
| SciPy reference comparison | PASS |
| Confidence interval consistency | PASS |
| Relative half width | PASS |
| Zero-variance intervals | 15 |
| Expected missing values | 15 |
| Unexpected missing values | 0 |
| Negative lower bounds | 0 |
| Proportion intervals outside [0, 1] | 0 |

All statistical verification checks passed.

Zero-variance intervals were verified separately
because the standard t-interval implementation
may not return meaningful bounds when the
standard error is zero.

No confidence interval required physical
range adjustment.

### 29.12. Statistical Output Files

| Output File | Rows | Columns |
|---|---:|---:|
| baseline_network_ci.csv | 4 | 17 |
| baseline_nodes_ci.csv | 63 | 19 |
| Total confidence intervals | 67 | - |

The node-level output includes nine
performance metrics for each of the seven
processing nodes.

### 29.13. Limitations

The confidence intervals are individual
95% confidence intervals rather than
simultaneous confidence intervals.

The Student's t methodology assumes independent
replication-level observations and is exact
under normally distributed observations.

With only eight replications, evidence
supporting the normality assumption is limited.

The reported P99 latency estimates represent
the expected replication-level P99 rather
than the percentile of pooled packet data.

Non-overlapping confidence intervals provide
descriptive evidence of performance differences
but are not a substitute for formal paired
hypothesis testing.

Resource allocation alternatives will be
compared using common random numbers and
paired statistical tests in subsequent experiments.

### 29.14. Reproducibility

Execute the baseline statistical analysis:

    python -m experiments.analyze_baseline

Required input files:

- `results/tables/baseline_network.csv`
- `results/tables/baseline_nodes.csv`

Generated output files:

- `results/tables/baseline_network_ci.csv`
- `results/tables/baseline_nodes_ci.csv`

Statistical analysis is performed using the
saved replication-level results without
rerunning the simulation.

## 30. Baseline Performance Visualization

### 30.1. Objective

The purpose of baseline performance visualization is to communicate
network performance, statistical uncertainty, node-level congestion,
and model verification results.

All figures are generated from the eight independent baseline
replications and their corresponding statistical summary tables.

No additional simulation runs are required.

### 30.2. Visualization Methodology

The visualization module is implemented in:

`experiments/plot_baseline.py`

The following visualization conventions are applied:

- English titles, labels, and legends.
- Consistent colors and typography.
- 95% confidence intervals for selected performance metrics.
- Red highlighting for the primary bottleneck.
- Blue highlighting for other processing nodes.
- Logarithmic scales for queue length and waiting time.
- Separate vertical axis scales for latency decomposition.
- PNG and PDF output formats.
- PNG resolution of 300 DPI.

### 30.3. Network Performance

![Baseline Network Performance](../results/figures/baseline_network_performance.png)

The figure presents individual replication observations,
sample means, and 95% confidence intervals.

| Metric | Mean | 95% CI |
|---|---:|---:|
| Throughput (packets/s) | 599.8490 | [598.7717, 600.9262] |
| Mean latency (ms) | 804.2105 | [775.1110, 833.3100] |
| P99 latency (ms) | 2156.9126 | [2080.7784, 2233.0467] |

The average throughput is close to the theoretical average
arrival rate of 600 packets per second.

However, the relatively high mean and P99 latency indicate
substantial congestion despite the high throughput.

The reported P99 estimate represents the mean of the eight
replication-level P99 latency estimates rather than a pooled
packet-level percentile.

### 30.4. Node Utilization

![Baseline Node Utilization](../results/figures/baseline_node_utilization.png)

Node 1 exhibits the highest average utilization at 79.9862%,
with a 95% confidence interval of approximately
[79.8177%, 80.1547%].

All other processing nodes have average utilization below 60%.

The results support the identification of Node 1 as the
primary bottleneck when considered together with queue length
and waiting time.

Average utilization below 100% does not exclude temporary
overloading during the peak traffic period.

### 30.5. Average Queue Length

![Baseline Average Queue Length](../results/figures/baseline_node_queue_length.png)

Node 1 has an average queue length of 469.2130 packets,
with a 95% confidence interval of [451.4612, 486.9649].

Node 6 has the second-largest average queue length
of 1.0213 packets.

The average queue length at Node 1 is approximately
459 times that at Node 6.

A logarithmic scale is used to preserve the visibility
of differences among the remaining processing nodes.

### 30.6. Mean Waiting Time

![Baseline Mean Waiting Time](../results/figures/baseline_node_waiting_time.png)

Node 1 exhibits the longest mean waiting time of
782.2575 ms, with a 95% confidence interval of
[753.2506, 811.2644].

Node 6 exhibits the second-longest mean waiting time
of 17.0029 ms.

The mean waiting time at Node 1 is approximately
46 times that at Node 6.

These results provide additional evidence that congestion
at the ingress edge router dominates baseline network delay.

### 30.7. Node Latency Breakdown

![Baseline Node Latency Breakdown](../results/figures/baseline_node_latency_breakdown.png)

Node residence time is decomposed into three components:

- Waiting time
- Service time
- Blocking time

Node 1 has a mean residence time of 786.2581 ms,
of which approximately 99.49% is attributable to waiting.

Its mean service time is approximately 4.0006 ms.

Therefore, the primary performance limitation is queueing
delay rather than unusually long individual service times.

Node 6 has the second-largest mean residence time
of approximately 26.9970 ms.

Separate vertical axis scales are used for Node 1 and
the remaining processing nodes to improve readability.

No blocking delay was observed in the eight baseline
replications.

### 30.8. Little's Law Visualization

![Baseline Little's Law Verification](../results/figures/baseline_littles_law_verification.png)

The figure compares observed time-weighted population
statistics with conventional and boundary-corrected
Little's Law estimates.

Two relationships are examined:

- Number in system: L = lambda * W
- Queue length: Lq = lambda * Wq

Both conventional and boundary-corrected estimates
closely follow the perfect-agreement reference line.

The maximum conventional relative error across all
nodes and replications is below 0.021%.

For Node 2, the maximum conventional relative error
for the number in system is approximately 0.003069%.

All 56 node-replication combinations passed the
boundary-corrected verification for both L and Lq.

The visualization presents averages across replications
and supplements, rather than replaces, the individual
replication-level verification results.

### 30.9. Implications for Resource Optimization

The visualization results consistently identify Node 1
as the primary bottleneck.

| Metric | Node 1 | Node 6 |
|---|---:|---:|
| Utilization (%) | 79.9862 | 59.9300 |
| Average queue length | 469.2130 | 1.0213 |
| Mean waiting time (ms) | 782.2575 | 17.0029 |
| Mean residence time (ms) | 786.2581 | 26.9970 |

Node 6 represents a potential secondary bottleneck
because of its relatively high waiting and residence times.

These findings motivate resource allocation experiments
that prioritize additional processing capacity at Node 1
while considering alternative allocations to other nodes.

The optimal resource allocation will be determined
through subsequent simulation experiments and statistical
comparisons rather than baseline visualization alone.

### 30.10. Figure Verification

All six figures were visually reviewed.

The following file-level checks were performed:

- PNG and PDF files exist.
- All output files have nonzero file sizes.
- PNG files can be successfully decoded.
- PNG dimensions are positive.
- PDF files contain valid PDF headers.

| Figure | PNG Dimensions | File Checks |
|---|---|---|
| Network performance | 3634 x 1384 | PASS |
| Node utilization | 2734 x 1534 | PASS |
| Average queue length | 2734 x 1534 | PASS |
| Mean waiting time | 2734 x 1534 | PASS |
| Latency breakdown | 3334 x 1534 | PASS |
| Little's Law verification | 2995 x 1534 | PASS |

Total figures generated: 6

Total PNG files: 6

Total PDF files: 6

Total verified files: 12/12

All figure file checks passed.

### 30.11. Limitations

- Confidence intervals are pointwise intervals estimated
  from eight independent replications.
- Small confidence intervals may be partially obscured
  by markers on logarithmic axes.
- Logarithmic plots require strictly positive values
  and confidence interval bounds.
- Latency decomposition presents descriptive averages
  without component-level confidence intervals.
- Separate vertical axis scales prevent direct comparison
  of bar heights between latency decomposition panels.
- Little's Law plots summarize replication averages.
- Zero observed blocking does not establish that the
  true blocking probability is zero.
- PDF header verification does not establish complete
  PDF rendering quality.

### 30.12. Reproducibility

Input files:

- `results/tables/baseline_network.csv`
- `results/tables/baseline_network_ci.csv`
- `results/tables/baseline_nodes_ci.csv`
- `results/tables/baseline_littles_law.csv`

Execution command:

    python -m experiments.plot_baseline

Output directory:

`results/figures/`

Generated figures:

- `baseline_network_performance`
- `baseline_node_utilization`
- `baseline_node_queue_length`
- `baseline_node_waiting_time`
- `baseline_node_latency_breakdown`
- `baseline_littles_law_verification`

Each figure is exported in both PNG and PDF formats.

## 31. Bottleneck Identification and Resource Allocation Strategy

### 31.1. Objective

The objective of resource optimization is to improve network
performance by allocating exactly two additional processing
resources to the existing network.

The primary optimization metric is P99 end-to-end latency.

Mean latency, throughput, node utilization, queue length,
waiting time, and blocking probability are considered
secondary performance metrics.

### 31.2. Theoretical Bottleneck Identification

The nominal processing capacity of node i is defined as:

    C_i = c_i / E[S_i]

where:

- c_i: number of parallel servers at node i.
- E[S_i]: expected service time at node i.

To account for probabilistic routing, the effective
capacity relative to external network arrivals is:

    C_external_i = C_i / p_i

where p_i is the probability that an external packet
visits node i.

| Node | Servers | Visit Probability | Capacity (packets/s) | External Capacity (packets/s) |
|---|---:|---:|---:|---:|
| 1 | 3 | 1.00 | 750.00 | 750.00 |
| 2 | 2 | 1.00 | 1000.00 | 1000.00 |
| 3 | 4 | 0.90 | 1714.29 | 1904.76 |
| 4 | 5 | 0.54 | 923.11 | 1709.46 |
| 5 | 3 | 0.36 | 375.00 | 1041.67 |
| 6 | 1 | 0.10 | 100.00 | 1000.00 |
| 7 | 4 | 1.00 | 1142.86 | 1142.86 |

Node 1 has the lowest nominal external processing capacity.

### 31.3. Time-Varying Traffic Demand

The baseline arrival intensity during the observation
period is defined as:

    lambda(t) = 300 + 600 * sin^2(pi * t / 48)

where t is measured in seconds relative to the beginning
of the observation period.

The average arrival rate is 600 packets/s, while the
maximum arrival rate is 900 packets/s.

Node 1 has a nominal processing capacity of 750 packets/s.

The expected arrival intensity exceeds this capacity
between 16 and 32 seconds of the observation period.

This interval represents approximately 33.33% of the
48-second observation period.

Consequently, substantial queue accumulation can occur
during peak traffic despite average utilization below 100%.

### 31.4. Empirical Bottleneck Identification

The eight baseline replications provide the following
node-level performance estimates.

| Node | Utilization (%) | Average Queue Length | Mean Waiting Time (ms) | Mean Residence Time (ms) |
|---|---:|---:|---:|---:|
| 1 | 79.9862 | 469.2130 | 782.2575 | 786.2581 |
| 2 | 59.8211 | 0.5468 | 0.9116 | 2.9063 |
| 3 | 31.5132 | 0.0108 | 0.0200 | 2.3549 |
| 4 | 35.0262 | 0.0154 | 0.0475 | 5.4551 |
| 5 | 57.5555 | 0.4025 | 1.8631 | 9.8564 |
| 6 | 59.9300 | 1.0213 | 17.0029 | 26.9970 |
| 7 | 52.4913 | 0.1378 | 0.2297 | 3.7299 |

Node 1 exhibits:

- The lowest nominal external processing capacity.
- The highest average utilization.
- The largest average queue length.
- The longest mean waiting time.
- The longest mean residence time.

Approximately 99.49% of Node 1 residence time is
attributable to queueing delay.

Both theoretical and empirical evidence identify Node 1
as the primary bottleneck under baseline traffic conditions.

Node 6 is identified as a potential secondary bottleneck
because it exhibits the second-longest waiting and
residence times.

### 31.5. Resource Allocation Candidates

Four upgrade configurations are selected.

| Configuration | Additional Resources | Total Servers |
|---|---|---:|
| Baseline | None | 22 |
| A | Node 1: +2 | 24 |
| B | Node 1: +1, Node 6: +1 | 24 |
| C | Node 1: +1, Node 5: +1 | 24 |
| D | Node 1: +1, Node 2: +1 | 24 |

Configuration A is the initial proposed solution because
it allocates both resources to the primary bottleneck.

Configuration B distributes resources between the primary
bottleneck and the node with the second-longest waiting time.

Configuration C increases capacity at the ingress router
and GPU compute cluster.

Configuration D increases capacity at the ingress router
and DPI/firewall stage, both of which process every
external packet.

### 31.6. Expected Effects

| Node 1 Metric | Baseline | One Additional Server | Two Additional Servers |
|---|---:|---:|---:|
| Servers | 3 | 4 | 5 |
| Capacity (packets/s) | 750 | 1000 | 1250 |
| Average Offered Load Ratio (%) | 80 | 60 | 48 |
| Peak Offered Load Ratio (%) | 120 | 90 | 72 |

Adding one server to Node 1 is theoretically sufficient
to raise its nominal processing capacity above the
maximum expected external arrival intensity.

However, stochastic queueing delays may still occur.

Allocating the second resource to another processing node
may therefore produce greater network-wide improvements
than allocating both resources to Node 1.

This hypothesis will be evaluated through simulation.

### 31.7. Experimental Design

| Parameter | Value |
|---|---|
| Upgrade configurations | 4 |
| Replications per configuration | 8 |
| Additional simulation runs | 32 |
| Replication seeds | 2000-2007 |
| Warm-up duration | 3000 ms |
| Observation duration | 48000 ms |
| Minimum arrival rate | 0.3 packets/ms |
| Peak arrival rate | 0.9 packets/ms |
| Common Random Numbers | Enabled |
| Post-observation drainage | Enabled |
| Confidence level | 95% |
| Primary optimization metric | P99 latency |

The same replication seeds are used across configurations
to support paired statistical comparisons.

Different replication seeds are used within each
configuration to obtain independent replications.

The previously generated baseline results are reused
because they were obtained under the same experimental
conditions.

### 31.8. Limitations

The theoretical capacity calculations represent nominal
processing capacities and do not fully capture stochastic
variability, blocking, or transient queue accumulation.

The four selected upgrade configurations constitute
a targeted comparison rather than an exhaustive search
of all feasible resource allocations.

Configuration A is an initial proposed solution,
not a predetermined optimal solution.

The final recommendation will be based on simulation
results, paired statistical comparisons, and traffic
sensitivity analysis.

## 32. Resource Upgrade Experiment Results

### 32.1. Experimental Execution

Four resource upgrade configurations were evaluated
using eight independent replications per configuration.

The experiment was implemented in:

`experiments/run_upgrades.py`

A total of 32 additional simulation runs were completed.

All configurations used exactly 24 processing servers,
representing an increase of two resources relative to
the baseline network.

The total execution time was 175.98 seconds.

### 32.2. Experiment Verification

| Verification Item | Result |
|---|---|
| Resource allocation | PASS |
| Replication completeness | 32/32 PASS |
| Seed consistency | PASS |
| CRN configuration | PASS |
| Packet conservation | PASS |
| Latency completeness | PASS |
| Node occupancy consistency | PASS |
| Node population consistency | PASS |
| Corrected Little's Law L | 224/224 PASS |
| Corrected Little's Law Lq | 224/224 PASS |

All upgrade experiment verification checks passed.

### 32.3. Network Performance Results

| Configuration | Throughput (packets/s) | Mean Latency (ms) | P99 Latency (ms) |
|---|---:|---:|---:|
| Baseline | 599.8490 | 804.2105 | 2156.9126 |
| A | 599.8516 | 25.9941 | 106.4209 |
| B | 599.8516 | 24.1482 | 60.8383 |
| C | 599.8516 | 25.5330 | 105.3612 |
| D | 599.8542 | 24.4287 | 102.6087 |

| Configuration | Mean Latency Reduction (%) | P99 Latency Reduction (%) |
|---|---:|---:|
| A | 96.7677 | 95.0661 |
| B | 96.9973 | 97.1794 |
| C | 96.8251 | 95.1152 |
| D | 96.9624 | 95.2428 |

All four upgrades substantially reduced network latency
while maintaining approximately the same throughput.

No Node 3 blocking events were observed.

Configuration B achieved the lowest observed mean and
P99 latency.

Configuration B also achieved lower P99 latency than
each alternative in all eight replication pairs.

### 32.4. Node-Level Performance Analysis

#### Mean Waiting Time (ms)

| Node | Baseline | A | B | C | D |
|---|---:|---:|---:|---:|---:|
| 1 | 782.2575 | 0.2948 | 1.5032 | 1.5032 | 1.5032 |
| 2 | 0.9116 | 2.7073 | 2.2392 | 2.2392 | 0.1481 |
| 3 | 0.0200 | 0.0474 | 0.0433 | 0.0433 | 0.0246 |
| 4 | 0.0475 | 0.1110 | 0.1026 | 0.1026 | 0.0753 |
| 5 | 1.8631 | 3.9465 | 3.8286 | 0.5879 | 3.6852 |
| 6 | 17.0029 | 26.4289 | 1.1093 | 26.3415 | 26.2090 |
| 7 | 0.2297 | 0.4239 | 0.4268 | 0.4499 | 0.3658 |

#### Average Queue Length

| Node | Baseline | A | B | C | D |
|---|---:|---:|---:|---:|---:|
| 1 | 469.2130 | 0.1768 | 0.9017 | 0.9017 | 0.9017 |
| 2 | 0.5468 | 1.6239 | 1.3431 | 1.3431 | 0.0888 |
| 3 | 0.0108 | 0.0256 | 0.0234 | 0.0234 | 0.0133 |
| 4 | 0.0154 | 0.0360 | 0.0332 | 0.0332 | 0.0244 |
| 5 | 0.4025 | 0.8529 | 0.8275 | 0.1270 | 0.7964 |
| 6 | 1.0213 | 1.5891 | 0.0665 | 1.5837 | 1.5756 |
| 7 | 0.1378 | 0.2543 | 0.2560 | 0.2699 | 0.2195 |

### 32.5. Bottleneck Shifting

Configuration A substantially reduced congestion at
Node 1 by increasing its server count from three to five.

However, Node 6 mean waiting time increased from
17.0029 ms to 26.4289 ms, despite approximately unchanged
average utilization.

This observation indicates that the dominant queueing
delay shifted from Node 1 to Node 6.

One plausible explanation is that the limited capacity
of Node 1 in the baseline network partially smooths
downstream traffic during peak periods.

Increasing Node 1 capacity may allow peak traffic to
propagate more rapidly to downstream processing nodes.

This mechanism is consistent with the observed increases
in waiting times at Nodes 2, 5, and 6.

However, time-resolved downstream arrival intensities
were not directly measured in this experiment.

Therefore, traffic smoothing is presented as a plausible
explanation rather than a verified causal mechanism.

### 32.6. Effectiveness of Configuration B

Configuration B allocates one additional server to
Node 1 and one additional server to Node 6.

| Metric | Baseline | Configuration A | Configuration B |
|---|---:|---:|---:|
| Node 1 utilization (%) | 79.9862 | 47.9917 | 59.9896 |
| Node 1 mean waiting time (ms) | 782.2575 | 0.2948 | 1.5032 |
| Node 6 utilization (%) | 59.9300 | 59.9300 | 29.9636 |
| Node 6 mean waiting time (ms) | 17.0029 | 26.4289 | 1.1093 |
| Network mean latency (ms) | 804.2105 | 25.9941 | 24.1482 |
| Network P99 latency (ms) | 2156.9126 | 106.4209 | 60.8383 |

Compared with Configuration A, Configuration B slightly
increases waiting time at Node 1 but substantially
reduces waiting time at Node 6.

Node 6 mean waiting time decreases by approximately
95.80% relative to Configuration A.

Configuration B reduces network P99 latency by
approximately 42.83% relative to Configuration A.

These results suggest that distributing resources
between the primary and secondary congestion points
is more effective than concentrating both resources
at the primary bottleneck under baseline traffic.

Node 5 exhibits the longest remaining mean waiting
time under Configuration B, at 3.8286 ms.

However, its congestion is substantially smaller
than that observed at Node 1 in the baseline network.

### 32.7. Output Files

- `results/tables/upgrades_network.csv`
- `results/tables/upgrades_nodes.csv`
- `results/tables/upgrades_littles_law.csv`
- `results/tables/upgrades_verification.csv`

Execution command:

    python -m experiments.run_upgrades


## 33. Common Random Numbers Synchronization Verification

### 33.1. Objective

Common Random Numbers (CRN) are used to synchronize
exogenous stochastic inputs across resource configurations.

The verification module is implemented in:

`experiments/verify_upgrade_crn.py`

### 33.2. Saved Experiment Pairing

The saved baseline and upgrade results contain
40 simulation observations across five configurations.

All configurations use the same eight replication
seeds, ranging from 2000 to 2007.

| Seed | Observation Arrivals per Configuration |
|---|---:|
| 2000 | 28775 |
| 2001 | 28867 |
| 2002 | 28738 |
| 2003 | 28708 |
| 2004 | 28837 |
| 2005 | 28735 |
| 2006 | 28803 |
| 2007 | 28860 |

Seed pairing, experimental settings, and observation
arrival count consistency checks passed.

### 33.3. Packet-Level Synchronization

Detailed packet-level synchronization was verified
using representative seed 2000.

All five configurations were simulated using identical
traffic parameters and observation settings.

A total of 29,669 packets were processed in each
configuration, including 894 warm-up arrivals.

| Comparison | Matched Packets | Matched Paths | Matched Service Times |
|---|---:|---:|---:|
| Baseline vs. A | 29669 | 29669 | 145414 |
| Baseline vs. B | 29669 | 29669 | 145414 |
| Baseline vs. C | 29669 | 29669 | 145414 |
| Baseline vs. D | 29669 | 29669 | 145414 |

The maximum absolute service time difference was
approximately 7.276e-12 ms.

This difference is consistent with floating-point
arithmetic error and is below the verification
tolerance of 1e-8 ms.

All packet-level synchronization checks passed.

### 33.4. Endogenous Performance Differences

| Comparison | Packets with Different End-to-End Latency |
|---|---:|
| Baseline vs. A | 23739 |
| Baseline vs. B | 23928 |
| Baseline vs. C | 23875 |
| Baseline vs. D | 24314 |

The results demonstrate that exogenous packet
characteristics are synchronized while endogenous
performance outcomes can differ as resource
allocations change.

### 33.5. Limitations

Saved experiment pairing was verified for all
eight replication seeds.

Detailed packet-level synchronization was verified
for one representative seed rather than all seeds.

Successful synchronization does not guarantee
variance reduction for every performance metric
or configuration comparison.

### 33.6. Reproducibility

Execution command:

    python -m experiments.verify_upgrade_crn

Output file:

`results/tables/upgrade_crn_verification.csv`


## 34. Statistical Comparison of Resource Configurations

### 34.1. Objective

The objective is to determine whether differences
in network latency across upgrade configurations
are statistically significant.

P99 latency is the primary optimization metric.

Mean latency is evaluated as a secondary metric.

The statistical analysis is implemented in:

`experiments/analyze_upgrades.py`

### 34.2. Confidence Interval Estimation

Student's t-distribution is used to construct
95% confidence intervals from eight independent
replication-level observations per configuration.

The degrees of freedom are seven.

A total of 20 network-level and 315 node-level
confidence intervals were calculated.

#### P99 Latency

| Configuration | Mean (ms) | Standard Deviation | 95% CI |
|---|---:|---:|---|
| Baseline | 2156.912571 | 91.067252 | [2080.778443, 2233.046699] |
| A | 106.420868 | 15.746918 | [93.256115, 119.585621] |
| B | 60.838277 | 7.542654 | [54.532461, 67.144093] |
| C | 105.361166 | 17.478941 | [90.748406, 119.973926] |
| D | 102.608695 | 14.361123 | [90.602496, 114.614895] |

#### Mean Latency

| Configuration | Mean (ms) | Standard Deviation | 95% CI |
|---|---:|---:|---|
| Baseline | 804.210503 | 34.807118 | [775.111024, 833.309982] |
| A | 25.994131 | 0.498854 | [25.577079, 26.411184] |
| B | 24.148202 | 0.475594 | [23.750596, 24.545809] |
| C | 25.533040 | 0.522860 | [25.095918, 25.970162] |
| D | 24.428682 | 0.408931 | [24.086807, 24.770557] |

### 34.3. Paired t-test Methodology

Replication observations are paired by seed.

For configurations X and Y, the paired difference
is defined as:

    D_i = X_i - Y_i

The hypotheses are:

    H0: E[D] = 0
    H1: E[D] != 0

The paired t-statistic is:

    t = mean(D) / (std(D) / sqrt(n))

where n = 8 and df = 7.

Two-sided paired t-tests are performed at a
significance level of 0.05.

The unit of statistical analysis is the replication
pair rather than the individual packet.

### 34.4. Multiple Comparison Adjustment

Configuration A was initially proposed based on
the identification of Node 1 as the primary
bottleneck.

Configuration B subsequently exhibited the best
observed performance.

Because the preferred configuration was selected
after observing the experiment results, all six
pairwise comparisons among the four upgrade
configurations are evaluated.

Holm correction is applied separately to the
six comparisons for each latency metric.

P99 latency is treated as the primary family
of statistical comparisons.

Mean latency is treated as a secondary family.

This procedure controls the family-wise error rate
within each metric family, subject to the validity
of the individual hypothesis tests.

### 34.5. Paired t-test Results: P99 Latency

Differences are defined as the first configuration
minus the second configuration.

| Comparison | Mean Difference (ms) | t-statistic | Raw p-value | Holm p-value | Better Configuration |
|---|---:|---:|---:|---:|---|
| A - B | 45.582591 | 6.466032 | 0.000345 | 0.002070 | B |
| A - C | 1.059702 | 0.476806 | 0.648026 | 0.648026 | Not significant |
| A - D | 3.812173 | 4.553485 | 0.002625 | 0.007876 | D |
| B - C | -44.522889 | -5.438557 | 0.000968 | 0.003871 | B |
| B - D | -41.770418 | -6.208486 | 0.000442 | 0.002208 | B |
| C - D | 2.752470 | 1.289408 | 0.238224 | 0.476447 | Not significant |

Configuration B achieved significantly lower mean
replication-level P99 latency than all three
tested alternatives after Holm correction.

#### Improvement Relative to Configuration B

The differences below are reoriented as the
alternative configuration minus Configuration B.

| Comparison | Mean Improvement (ms) | Pointwise 95% CI |
|---|---:|---|
| A - B | 45.582591 | [28.913064, 62.252118] |
| C - B | 44.522889 | [25.164830, 63.880947] |
| D - B | 41.770418 | [25.861331, 57.679505] |

All three confidence intervals exclude zero.

These intervals are unadjusted pointwise confidence
intervals. Statistical significance is determined
using Holm-adjusted p-values.

### 34.6. Paired t-test Results: Mean Latency

| Comparison | Mean Difference (ms) | t-statistic | Raw p-value | Holm p-value | Better Configuration |
|---|---:|---:|---:|---:|---|
| A - B | 1.845929 | 8.022538 | 0.000090 | 0.000358 | B |
| A - C | 0.461091 | 6.348488 | 0.000386 | 0.001157 | C |
| A - D | 1.565449 | 17.366922 | 0.000001 | 0.000003 | D |
| B - C | -1.384838 | -5.106460 | 0.001389 | 0.002779 | B |
| B - D | -0.280480 | -1.163568 | 0.282722 | 0.282722 | Not significant |
| C - D | 1.104358 | 10.030312 | 0.000021 | 0.000105 | D |

Configuration B achieved significantly lower mean
latency than Configurations A and C.

However, the difference between Configurations B
and D was not statistically significant.

The pointwise 95% confidence interval for B - D
was [-0.850476, 0.289516] ms.

This result does not establish equivalence between
the two configurations.

Configuration B remains the preferred candidate
because P99 latency is the primary optimization metric.

### 34.7. Normality Diagnostics

The Shapiro-Wilk test is applied to the paired
differences rather than individual configuration
observations.

| Comparison | P99 Shapiro p-value | Mean Latency Shapiro p-value |
|---|---:|---:|
| A vs. B | 0.775850 | 0.148567 |
| A vs. C | 0.000110 | 0.101024 |
| A vs. D | 0.718908 | 0.688911 |
| B vs. C | 0.972135 | 0.312976 |
| B vs. D | 0.886108 | 0.111213 |
| C vs. D | 0.004386 | 0.746960 |

Normality was rejected for the P99 differences
between A and C and between C and D at the
nominal 0.05 significance level.

These comparisons should therefore be interpreted
with additional caution.

Normality was not rejected for any P99 comparison
involving Configuration B.

However, the small sample size limits the power
of the normality tests.

Failure to reject normality does not establish
that the paired differences are normally distributed.

### 34.8. CRN Variance Reduction Diagnostics

The variance of paired differences is defined as:

    Var(X - Y) = Var(X) + Var(Y) - 2 * Cov(X, Y)

The estimated variance reduction percentage is:

    VR = (1 - Var(D) / (Var(X) + Var(Y))) * 100

Positive values indicate estimated variance reduction
relative to an uncorrelated comparison.

Negative values indicate estimated variance increase.

#### P99 Latency

| Comparison | Paired Correlation | Estimated Variance Reduction (%) |
|---|---:|---:|
| A vs. B | -0.390288 | -30.411538 |
| A vs. C | 0.933665 | 92.860399 |
| A vs. D | 0.991849 | 98.765494 |
| B vs. C | -0.658950 | -47.943244 |
| B vs. D | -0.456927 | -37.619548 |
| C vs. D | 0.946749 | 92.876515 |

#### Mean Latency

| Comparison | Paired Correlation | Estimated Variance Reduction (%) |
|---|---:|---:|
| A vs. B | 0.108541 | 10.841724 |
| A vs. C | 0.920208 | 91.919205 |
| A vs. D | 0.860500 | 84.377682 |
| B vs. C | -0.178539 | -17.774032 |
| B vs. D | -0.183646 | -18.157170 |
| C vs. D | 0.803568 | 77.989539 |

CRN substantially reduced the estimated variance
of several configuration comparisons.

However, negative correlations were observed for
all P99 comparisons involving Configuration B.

Consequently, CRN did not provide estimated
variance reduction for these comparisons.

This does not indicate incorrect CRN implementation.

CRN synchronization and variance reduction
effectiveness are distinct properties.

The different resource allocation at Node 6 may
contribute to the different responses of
Configuration B to synchronized stochastic inputs.

This explanation remains a hypothesis.

The variance reduction estimates are based on
sample variances and covariances rather than
separate independent-random-number experiments.

### 34.9. Statistical Analysis Verification

| Verification Item | Result |
|---|---|
| Network confidence intervals | 20/20 PASS |
| Node confidence intervals | 315/315 PASS |
| Paired t-tests | 12/12 PASS |
| Paired difference records | 96/96 PASS |
| Manual t-statistic verification | PASS |
| Manual p-value verification | PASS |
| Holm adjustment consistency | PASS |

All statistical analysis implementation checks passed.

### 34.10. Provisional Recommendation

Configuration B is selected as the preferred
resource allocation under baseline traffic conditions.

The proposed allocation is:

- Node 1: one additional server.
- Node 6: one additional server.

The configuration achieves:

- Mean latency of 24.1482 ms.
- Mean replication-level P99 latency of 60.8383 ms.
- P99 latency reduction of 97.1794% relative to baseline.
- Mean latency reduction of 96.9973% relative to baseline.
- Throughput of approximately 599.85 packets/s.
- Significant P99 improvement over all three alternatives
  after Holm correction.

The recommendation remains provisional until its
robustness under alternative traffic conditions
has been evaluated.

### 34.11. Limitations

- Only four resource upgrade configurations were tested.
- Eight independent replications were used per configuration.
- Normality diagnostics have limited power at this sample size.
- Some secondary pairwise comparisons exhibit evidence
  of non-normal paired differences.
- Confidence intervals are pointwise rather than simultaneous.
- Holm correction is applied separately to each metric family.
- Configuration B was selected after observing the experiment
  results rather than through an independent confirmation study.
- CRN variance reduction is not guaranteed.
- Variance reduction estimates are based on sample covariance.
- No observed blocking does not establish zero true
  blocking probability.
- The current recommendation applies to the tested
  baseline traffic conditions.

### 34.12. Reproducibility

Execution command:

    python -m experiments.analyze_upgrades

Output files:

- `results/tables/upgrades_network_ci.csv`
- `results/tables/upgrades_nodes_ci.csv`
- `results/tables/upgrade_paired_tests.csv`
- `results/tables/upgrade_paired_differences.csv`
- `results/tables/upgrade_performance_summary.csv`

## 35. Traffic Sensitivity Analysis and Robustness Evaluation

### 35.1. Objective

The objective of the sensitivity analysis was to evaluate whether
the recommended resource allocation remained effective under
different traffic conditions.

Configuration B, which allocates one additional server to Node 1
and one additional server to Node 6, was evaluated against the
baseline and three alternative upgrade configurations.

The primary optimization metric was the mean of replication-level
P99 end-to-end latency. Mean latency, throughput, node utilization,
queue length, waiting time, and blocking probability were
considered supplementary performance measures.


### 35.2. Experimental Design

Five traffic scenarios were designed to evaluate the sensitivity
of network performance to changes in traffic intensity and
background arrival rates.

The squared-sine NHPP arrival function was retained across
all traffic scenarios:

lambda(t) = lambda_min + (lambda_peak - lambda_min)
            * sin^2(pi * t / T)

where T = 48,000 ms and t represents elapsed observation time.

The theoretical mean arrival rate over the observation period
is calculated as:

lambda_mean = (lambda_min + lambda_peak) / 2

The traffic parameters were defined as follows.

| Traffic Scenario | Minimum Rate (packets/ms) | Peak Rate (packets/ms) | Mean Rate (packets/s) | Warm-up (ms) |
|---|---:|---:|---:|---:|
| Low | 0.30 | 0.60 | 450 | 3000 |
| Normal | 0.30 | 0.90 | 600 | 3000 |
| Moderate-high | 0.30 | 1.05 | 675 | 3000 |
| High | 0.30 | 1.20 | 750 | 3000 |
| Elevated background | 0.45 | 0.90 | 675 | 5000 |

The moderate-high and elevated background scenarios have
the same theoretical mean arrival rate but different
minimum and peak arrival rates.

This design allows the analysis to examine the effects
of different traffic profiles rather than average traffic
intensity alone.

However, these two scenarios also use different warm-up
conditions, which should be considered when interpreting
their performance differences.

Each traffic scenario included five resource configurations:

| Configuration | Additional Resources | Total Servers |
|---|---|---:|
| Baseline | None | 22 |
| A | Node 1: +2 | 24 |
| B | Node 1: +1, Node 6: +1 | 24 |
| C | Node 1: +1, Node 5: +1 | 24 |
| D | Node 1: +1, Node 2: +1 | 24 |

Each traffic-configuration combination contained eight
replications, resulting in 200 simulation records.

The 40 previously completed normal-traffic replications
were reused, while 160 additional replications were
conducted for the remaining traffic scenarios.

The experimental settings included:

- Replication seeds: 2000-2007
- Replications per experimental condition: 8
- Observation duration: 48,000 ms
- Warm-up duration: 3,000 or 5,000 ms
- Common Random Numbers enabled
- Finite buffer enabled at Node 3
- Post-observation drainage enabled
- Confidence level: 95%

Service distributions, routing probabilities, queue
disciplines, and blocking policies were retained across
all traffic scenarios.

The same replication seeds were used across configurations
within each traffic scenario to support paired statistical
comparisons.

The 200 simulation records should not be interpreted as
200 independent statistical observations because common
seeds were shared across configurations and traffic scenarios.


### 35.3. Warm-up Validation

The previously selected warm-up duration of 3,000 ms was
re-evaluated across all five resource configurations and
two initial traffic rates:

- 300 packets per second
- 450 packets per second

A total of 200 pilot simulations were conducted, with
20 replications for each of the ten combinations of
resource configuration and initial traffic rate.

The pilot simulation settings were:

- Pilot replication seeds: 1000-1019
- Pilot simulation duration: 20,000 ms
- Sampling interval: 100 ms
- Welch smoothing window: 11 observations
- Reference interval: 10,000-20,000 ms

Welch-smoothed network and node population trajectories
were examined to assess initialization bias.

The descriptive evaluation criteria were:

- Network population difference: no greater than 2%.
- Mean node population difference: no greater than 5%.
- Maximum node population difference: no greater than 10%.

At an initial rate of 300 packets per second, all five
resource configurations satisfied the evaluation criteria
for the 3,000 ms warm-up period.

At an initial rate of 450 packets per second,
Configurations B and D exceeded the maximum node
population difference threshold during the
3,000-5,000 ms evaluation interval.

However, all configurations satisfied the evaluation
criteria during the 5,000-10,000 ms interval.

Consequently, the following warm-up durations were selected:

| Traffic Scenario | Warm-up Duration |
|---|---:|
| Low | 3,000 ms |
| Normal | 3,000 ms |
| Moderate-high | 3,000 ms |
| High | 3,000 ms |
| Elevated background | 5,000 ms |

Within each traffic scenario, the same warm-up duration
was applied to all resource configurations to maintain
consistent experimental conditions.

These warm-up durations were selected based on visual
inspection and descriptive evaluation criteria rather
than formal statistical proof of optimality.

This validation concerns the initial constant-rate period
and does not imply that the subsequent nonstationary
traffic process is in steady state.

The centered Welch smoothing procedure may produce
nonzero smoothed values at time zero. These values
reflect the smoothing window and do not indicate a
nonempty initial network state.


### 35.4. Simulation Verification

The sensitivity experiments generated:

| Output Category | Records |
|---|---:|
| Network-level performance | 200 |
| Node-level performance | 1400 |
| Little's Law verification | 1400 |
| Simulation verification | 200 |
| Performance summaries | 25 |

The simulation verification included:

- Replication completeness
- Seed consistency
- CRN configuration consistency
- Resource allocation consistency
- Observation boundary consistency
- Packet conservation
- Complete post-observation drainage
- Complete latency samples
- Node occupancy consistency
- Corrected Little's Law verification

All simulation verification checks passed.

No blocking events were observed at Node 3 across the
200 simulation records.

However, the absence of observed blocking events does
not establish that the underlying blocking probability
is exactly zero.


### 35.5. Statistical Methodology

The statistical analysis included:

- Student's t-based 95% confidence intervals
- Two-sided paired t-tests
- Within-traffic Holm correction
- Global Holm correction across traffic scenarios
- Shapiro-Wilk normality diagnostics
- CRN variance reduction diagnostics
- Supplementary exact paired sign tests

The replication was treated as the statistical unit
rather than the individual packet.

Each paired comparison used eight replication-level
differences with seven degrees of freedom.

Six pairwise upgrade comparisons were performed for
each traffic scenario and performance metric.

The two performance metrics used for hypothesis
testing were:

- Mean end-to-end latency
- P99 end-to-end latency

Within-traffic Holm correction controlled multiplicity
across six comparisons for each metric.

Global Holm correction controlled multiplicity across
30 comparisons separately for each performance metric.

The paired confidence intervals were individual 95%
intervals rather than simultaneous multiplicity-adjusted
confidence intervals.

The statistical analysis generated:

| Statistical Output | Records |
|---|---:|
| Network confidence intervals | 100 |
| Node confidence intervals | 1575 |
| Paired t-tests | 60 |
| Paired differences | 480 |
| Robustness summaries | 5 |

All statistical verification checks passed.


### 35.6. P99 Latency Results

Configuration B achieved the lowest observed mean
replication-level P99 latency under all five traffic
conditions.

| Traffic | Baseline (ms) | B (ms) | Reduction |
|---|---:|---:|---:|
| Low | 48.5060 | 37.4736 | 22.74% |
| Normal | 2156.9126 | 60.8383 | 97.18% |
| Moderate-high | 5460.1199 | 429.8551 | 92.13% |
| High | 9271.6910 | 2149.4800 | 76.82% |
| Elevated background | 2510.9831 | 61.2041 | 97.56% |

Configuration B also exhibited the lowest observed
standard deviation of replication-level P99 latency
among the four upgrade configurations in every
traffic scenario.

#### Configuration B Confidence Intervals

| Traffic | Mean P99 (ms) | Lower 95% CI | Upper 95% CI |
|---|---:|---:|---:|
| Low | 37.473606 | 37.117459 | 37.829753 |
| Normal | 60.838277 | 54.532461 | 67.144093 |
| Moderate-high | 429.855112 | 397.374537 | 462.335688 |
| High | 2149.479984 | 2079.665194 | 2219.294774 |
| Elevated background | 61.204142 | 56.046428 | 66.361856 |

These reductions relative to the baseline are descriptive
performance estimates rather than results of formal
baseline-versus-upgrade hypothesis tests.

Although Configuration B substantially reduced P99
latency relative to the baseline, its absolute latency
increased considerably under moderate-high and high
traffic.

Therefore, relative improvement should not be interpreted
as evidence that the upgraded network eliminates
congestion under every traffic condition.


### 35.7. Paired Statistical Comparisons

Configuration B achieved the following P99 comparison
results against Configurations A, C, and D:

| Traffic | Within-Traffic Significant Wins | Global Significant Wins |
|---|---:|---:|
| Low | 3/3 | 3/3 |
| Normal | 3/3 | 3/3 |
| Moderate-high | 0/3 | 0/3 |
| High | 0/3 | 0/3 |
| Elevated background | 3/3 | 0/3 |
| Total | 9/15 | 6/15 |

Configuration B demonstrated statistically significant
P99 improvements against all three alternatives under
low and normal traffic, even after global Holm correction.

Under elevated background traffic, all three comparisons
were significant after within-traffic correction but not
after global correction.

Under moderate-high traffic, the three unadjusted
comparisons involving Configuration B were significant,
but none remained significant after Holm correction.

Under high traffic, Configuration B achieved the lowest
observed P99 latency, although statistical superiority
was not established.

Therefore, the results support Configuration B as the
best observed configuration across the tested traffic
conditions, but do not establish statistically significant
superiority under every condition.

A nonsignificant comparison should not be interpreted
as proof that two configurations have equivalent
performance.


### 35.8. Bottleneck Migration

Bottleneck migration was evaluated using mean waiting
time, average queue length, and server utilization.

The following table identifies the node with the largest
mean waiting time in each experimental condition.

| Traffic | Baseline | A | B | C | D |
|---|---|---|---|---|---|
| Low | Node 6 | Node 6 | Node 5 | Node 6 | Node 6 |
| Normal | Node 1 | Node 6 | Node 5 | Node 6 | Node 6 |
| Moderate-high | Node 1 | Node 6 | Node 1 | Node 6 | Node 6 |
| High | Node 1 | Node 2 | Node 1 | Node 1 | Node 1 |
| Elevated background | Node 1 | Node 6 | Node 5 | Node 6 | Node 6 |

Node 1 was the dominant waiting-time bottleneck in
the baseline configuration except under low traffic.

Increasing Node 1 capacity alone frequently shifted
the largest waiting time to Node 6.

Configuration B substantially reduced waiting at Node 6.
However, Node 1 became the dominant waiting-time
bottleneck again under moderate-high and high traffic.

The nominal processing capacity of Node 1 was:

| Configuration | Node 1 Servers | Nominal Capacity (packets/s) |
|---|---:|---:|
| Baseline | 3 | 750 |
| A | 5 | 1250 |
| B | 4 | 1000 |
| C | 4 | 1000 |
| D | 4 | 1000 |

Under moderate-high and high traffic, the peak arrival
rate exceeded the nominal Node 1 capacity of
Configurations B, C, and D.

This provides a capacity-based explanation for the
reappearance of Node 1 congestion.

Configuration A provided sufficient nominal Node 1
capacity to exceed the tested peak external arrival
rates. Nevertheless, congestion remained at downstream
processing nodes.

The bottleneck classifications are based on
observation-period averages and do not necessarily
identify instantaneous congestion or the dominant
constraint on network throughput.


### 35.9. Security Quarantine Performance

Configuration B consistently reduced the mean waiting
time at Node 6 relative to Configuration A.

| Traffic | A Waiting Time (ms) | B Waiting Time (ms) |
|---|---:|---:|
| Low | 7.2475 | 0.4798 |
| Normal | 26.4289 | 1.1093 |
| Moderate-high | 139.7051 | 1.6297 |
| High | 224.7033 | 2.0043 |
| Elevated background | 31.4185 | 1.2132 |

The additional server at Node 6 reduced its observed
mean waiting time by more than 93% in every tested
traffic scenario relative to Configuration A.

The nominal processing capacity of Node 6 increased
from 100 to 200 packets per second.

Although only approximately 10% of packets are routed
through Node 6, excessive waiting at this node may
contribute disproportionately to end-to-end tail latency.

The observed node-level results provide a plausible
explanation for the P99 improvement of Configuration B.

However, route-specific tail latency was not directly
measured, so this explanation should not be interpreted
as a definitive causal decomposition.


### 35.10. Mean-Tail Latency Trade-off

Configuration B achieved the lowest observed mean
latency under low, normal, and elevated background
traffic.

Configuration A achieved the lowest observed mean
latency under moderate-high and high traffic.

| Traffic | A Mean (ms) | B Mean (ms) | A P99 (ms) | B P99 (ms) |
|---|---:|---:|---:|---:|
| Low | 20.1714 | 19.5949 | 47.2298 | 37.4736 |
| Normal | 25.9941 | 24.1482 | 106.4209 | 60.8383 |
| Moderate-high | 99.1564 | 114.9598 | 644.8667 | 429.8551 |
| High | 758.0249 | 805.8743 | 2303.0059 | 2149.4800 |
| Elevated background | 26.8440 | 24.5682 | 117.9281 | 61.2041 |

Under high traffic, Configuration A provided lower
mean latency, while Configuration B provided lower
P99 latency.

The mean latency advantage of Configuration A over
Configuration B under high traffic was significant
after within-traffic Holm correction but not after
global Holm correction.

#### High-Traffic Node-Level Comparison

| Node | A Waiting Time (ms) | B Waiting Time (ms) |
|---|---:|---:|
| Node 1 | 2.7772 | 745.4178 |
| Node 2 | 702.1771 | 31.5137 |
| Node 6 | 224.7033 | 2.0043 |

Configuration A substantially reduced waiting at Node 1
but exhibited considerable waiting at Nodes 2 and 6.

Configuration B substantially reduced waiting at
Nodes 2 and 6 relative to Configuration A but
experienced considerable waiting at Node 1.

These observations illustrate the trade-off between
concentrating additional resources at the ingress
router and distributing resources across multiple
congestion points.

Since P99 latency was the primary optimization metric,
Configuration B remained the preferred candidate.


### 35.11. Supplementary Paired Sign Tests

Exact paired sign tests were performed as a supplementary
nonparametric analysis of replication-level P99 differences.

The sign test evaluates whether positive and negative
paired differences are equally likely, excluding ties.

| Traffic | B Wins vs A | B Wins vs C | B Wins vs D |
|---|---:|---:|---:|
| Low | 8/8 | 8/8 | 8/8 |
| Normal | 8/8 | 8/8 | 8/8 |
| Moderate-high | 6/8 | 8/8 | 8/8 |
| High | 4/8 | 6/8 | 5/8 |
| Elevated background | 8/8 | 8/8 | 8/8 |

Configuration B achieved lower P99 latency in 109
of 120 paired comparisons, corresponding to a
descriptive win rate of 90.83%.

These comparisons are not mutually independent because
replication seeds and configurations are shared.

| Traffic | Significant Paired t-tests | Significant Sign Tests |
|---|---:|---:|
| Low | 3/3 | 3/3 |
| Normal | 3/3 | 3/3 |
| Moderate-high | 0/3 | 2/3 |
| High | 0/3 | 0/3 |
| Elevated background | 3/3 | 3/3 |
| Total | 9/15 | 11/15 |

The significance results in this table are based on
within-traffic Holm correction.

Under moderate-high traffic, Configuration B achieved
lower P99 latency than Configurations C and D in all
eight replications.

These two comparisons remained significant after
within-traffic Holm correction in the sign tests.

No supplementary sign test remained significant
after global Holm correction.

With eight nonzero paired differences, the smallest
possible two-sided exact sign test p-value is 0.0078125.

Consequently, the statistical power of the sign test
is limited when correcting for a large number of
comparisons.

The sign test evaluates the direction of paired
differences rather than their mean magnitude.

It supplements, rather than replaces, the paired t-test.


### 35.12. Normality Diagnostics

Shapiro-Wilk diagnostics identified seven comparisons
with p-values below 0.05 among the 60 paired t-tests.

| Metric | Comparisons | Normality Rejections |
|---|---:|---:|
| Mean latency | 30 | 1 |
| P99 latency | 30 | 6 |
| Total | 60 | 7 |

In particular, the P99 comparisons involving
Configuration B under elevated background traffic
raised concerns about the normality assumption.

The supplementary sign tests provided additional
directional evidence for these comparisons.

Given the small sample size of eight replications,
normality diagnostics should be interpreted cautiously.

Failure to reject the normality hypothesis does not
establish that the paired differences are normally
distributed.

The paired t-test results were retained as the primary
statistical analysis, while the supplementary sign
tests were used to assess directional robustness.


### 35.13. CRN Variance Reduction

CRN effectiveness was evaluated by comparing the
estimated variance of paired differences with the
variance expected from an uncorrelated comparison.

The estimated variance reduction percentage was
calculated as:

Variance reduction (%) =
    100 * [1 - Var(X - Y) / (Var(X) + Var(Y))]

where X and Y represent replication-level performance
measurements from two configurations.

| Metric | Positive Reduction | Negative Reduction | Mean Reduction |
|---|---:|---:|---:|
| Mean latency | 27/30 | 3/30 | 63.0852% |
| P99 latency | 21/30 | 9/30 | 45.6499% |

Overall, positive estimated variance reduction was
observed in 48 of 60 comparisons.

Negative variance reduction occurred in comparisons
where the observed performance correlation was negative.

These results demonstrate that successful CRN
synchronization does not guarantee variance reduction
for every performance metric and configuration pair.

The reported variance reductions are sample-based
estimates rather than direct measurements from
separate independent-random-number experiments.


### 35.14. Robustness Assessment

Configuration B demonstrated the following properties:

- Lowest observed P99 latency in all five traffic scenarios.
- Lowest observed mean latency in three traffic scenarios.
- Lowest observed P99 standard deviation among upgrades
  in all five traffic scenarios.
- Significant P99 improvements in 9 of 15 comparisons
  after within-traffic Holm correction.
- Significant P99 improvements in 6 of 15 comparisons
  after global Holm correction.
- Significant directional improvements in 11 of 15
  supplementary sign tests after within-traffic correction.
- Lower P99 latency in 109 of 120 paired comparisons.
- Substantial reductions in Node 6 waiting time.

The strength of the statistical evidence varied across
traffic conditions.

| Traffic | Robustness Assessment |
|---|---|
| Low | Strong statistical evidence supporting B |
| Normal | Strong statistical evidence supporting B |
| Moderate-high | Descriptive and supplementary directional evidence |
| High | Descriptive advantage with substantial statistical uncertainty |
| Elevated background | Within-traffic statistical evidence with normality concerns |

The results support Configuration B as a robust
resource allocation candidate when tail latency is
the primary optimization objective.

Nevertheless, its statistical superiority was not
established under every traffic condition.

Under moderate-high and high traffic, Configuration A
may be preferable when mean latency is prioritized.

Configuration B is therefore recommended as the best
observed allocation for the primary P99 optimization
objective among the evaluated alternatives.


### 35.15. Limitations

The following limitations should be considered:

1. Each experimental condition contains only eight
   independent replication seeds.

2. Statistical power is limited, particularly after
   multiple-comparison correction.

3. Some paired differences exhibit departures from
   normality.

4. CRN does not guarantee variance reduction.

5. Bottleneck identification is based on average
   node-level performance rather than instantaneous
   congestion or route-specific tail latency.

6. Only four upgrade configurations and five traffic
   scenarios were evaluated. The resource allocation
   search was not exhaustive.

7. Configuration B was selected using the normal-traffic
   experiments. The sensitivity analysis reuses the same
   seed set and includes the original normal-traffic
   condition. It is not an independent confirmation
   experiment.

8. The traffic arrival functions are modeling assumptions
   rather than parameters calibrated from real network
   traffic observations.

9. The moderate-high and elevated background scenarios
   share the same theoretical mean arrival rate but
   differ in peak rate, background rate, and warm-up
   conditions.

10. The supplementary sign tests evaluate directional
    differences rather than mean performance differences
    and therefore do not test exactly the same hypothesis
    as the paired t-tests.

11. The observed absence of blocking events does not
    establish that blocking is impossible under other
    traffic conditions.

Consequently, Configuration B should be described as
the best observed configuration among the evaluated
alternatives rather than a proven global optimum.


### 35.16. Reproducibility and Generated Files

#### Warm-up Validation

Execution command:

    python -m experiments.validate_sensitivity_warmup

Output tables:

- `results/tables/sensitivity_warmup_samples.csv`
- `results/tables/sensitivity_warmup_means.csv`
- `results/tables/sensitivity_warmup_smoothed.csv`
- `results/tables/sensitivity_warmup_evaluation.csv`
- `results/tables/sensitivity_warmup_summary.csv`

Output figures (PNG and PDF):

- `results/figures/sensitivity_warmup_network_population`
- `results/figures/sensitivity_warmup_nodes_300`
- `results/figures/sensitivity_warmup_nodes_450`

#### Sensitivity Simulation

Execution command:

    python -m experiments.run_sensitivity

Combined output tables:

- `results/tables/sensitivity_network.csv`
- `results/tables/sensitivity_nodes.csv`
- `results/tables/sensitivity_littles_law.csv`
- `results/tables/sensitivity_verification.csv`
- `results/tables/sensitivity_performance_summary.csv`

Individual traffic scenario outputs were also saved
for low, normal, moderate-high, high, and elevated
background traffic.

Each traffic scenario generated four output tables
containing network performance, node performance,
Little's Law verification, and simulation verification.

#### Statistical Analysis

Execution command:

    python -m experiments.analyze_sensitivity

Output tables:

- `results/tables/sensitivity_network_ci.csv`
- `results/tables/sensitivity_nodes_ci.csv`
- `results/tables/sensitivity_paired_tests.csv`
- `results/tables/sensitivity_paired_differences.csv`
- `results/tables/sensitivity_robustness_summary.csv`

#### Robustness Evaluation

Execution command:

    python -m experiments.evaluate_robustness

Output tables:

- `results/tables/sensitivity_node_summary.csv`
- `results/tables/sensitivity_bottleneck_summary.csv`
- `results/tables/sensitivity_ab_comparison.csv`
- `results/tables/sensitivity_latency_tradeoff.csv`
- `results/tables/sensitivity_sign_tests.csv`
- `results/tables/sensitivity_diagnostic_summary.csv`

All simulation, statistical analysis, and robustness
evaluation verification checks passed.

## 36. Optimization Results Visualization

### 36.1. Objective

The objective of the optimization visualization was to
communicate the experimental findings, statistical evidence,
bottleneck migration, and performance trade-offs associated
with the evaluated resource allocation configurations.

The visualization framework was designed to support the
interpretation of simulation results and the final resource
allocation recommendation.


### 36.2. Visualization Methodology

All figures were generated using previously collected
simulation results and statistical analysis outputs.

No additional simulation experiments were required.

The visualization framework was implemented using:

- Python
- NumPy
- Pandas
- Matplotlib

The implementation was consolidated into a single
reproducible Python module:

`experiments/plot_optimization.py`

All figures were exported in two formats:

- PNG at 300 DPI for general presentation.
- PDF for high-quality technical report integration.


### 36.3. Input Data Verification

Before generating the figures, the visualization module
validated the required input datasets.

| Dataset | Expected Records | Verification |
|---|---:|---|
| Network performance | 200 | PASS |
| Network confidence intervals | 100 | PASS |
| Node confidence intervals | 1575 | PASS |
| Paired t-tests | 60 | PASS |
| Paired differences | 480 | PASS |
| Bottleneck summaries | 25 | PASS |
| Node summaries | 175 | PASS |
| Latency trade-off summaries | 5 | PASS |
| Robustness summaries | 5 | PASS |

The verification included:

- Input file availability.
- Expected record counts.
- Traffic scenario completeness.
- Duplicate record detection for selected datasets.
- Finite confidence interval values.
- Confidence interval boundary consistency.
- Replication count consistency.

All input data verification checks passed.


### 36.4. Visualization Design Principles

A consistent visualization style was maintained across
the optimization figures.

The configuration colors were defined as follows:

| Configuration | Color | Hex Code |
|---|---|---|
| Baseline | Red | #C44E52 |
| A | Blue | #4C72B0 |
| B | Green | #16856B |
| C | Orange | #DD8452 |
| D | Purple | #8172B3 |

Configuration B was highlighted consistently to facilitate
interpretation of the recommended resource allocation.

Distinct marker shapes were also used to improve
configuration identification.

Additional visualization principles included:

- Explicit measurement units.
- Replication-level uncertainty representation.
- Consistent configuration ordering.
- Consistent traffic scenario ordering.
- Logarithmic scaling for large latency differences.
- Symmetric logarithmic scaling for node waiting times.
- Clear distinction between descriptive and inferential
  statistical results.

Traffic scenarios were treated as categorical conditions
rather than a continuous ordered traffic variable.

In particular, elevated background traffic was not
interpreted as a higher traffic intensity than the
high-traffic scenario.


### 36.5. Generated Figures

Ten optimization figures were generated.

| Figure | Description |
|---|---|
| 1 | Normal-traffic upgrade performance |
| 2 | Paired P99 latency differences |
| 3 | P99 latency sensitivity |
| 4 | Mean latency sensitivity |
| 5 | Statistical significance heatmap |
| 6 | Bottleneck migration heatmap |
| 7 | Node-level waiting time |
| 8 | Mean-tail latency trade-off |
| 9 | Throughput sensitivity |
| 10 | CRN variance reduction |

Each figure was generated in PNG and PDF formats,
resulting in 20 output files.


### 36.6. Normal-Traffic Upgrade Performance

The upgrade performance figure compares the baseline
and four resource allocation configurations under
normal traffic.

The displayed performance metrics include:

- Network throughput.
- Mean end-to-end latency.
- P99 end-to-end latency.

Individual replication observations are represented
using smaller markers.

Larger markers represent replication-level means
with Student's t-based 95% confidence intervals.

Logarithmic scales were used for latency metrics
because of the substantial differences between the
baseline and upgraded configurations.

The figure demonstrates that the upgrades substantially
reduced latency while maintaining similar throughput
under normal traffic.

Configuration B achieved the lowest observed mean
and P99 latency.


### 36.7. Paired Statistical Comparison

The paired difference figure compares Configuration B
against Configurations A, C, and D under normal traffic.

All paired differences were oriented as:

Difference = Alternative P99 - Configuration B P99

Positive differences therefore favor Configuration B.

| Comparison | Mean Difference (ms) | Holm-adjusted p-value |
|---|---:|---:|
| A minus B | 45.5826 | 0.0021 |
| C minus B | 44.5229 | 0.0039 |
| D minus B | 41.7704 | 0.0022 |

The figure includes individual 95% paired confidence
intervals and a reference line at zero.

All three comparisons demonstrated statistically
significant P99 improvements for Configuration B
after within-traffic Holm correction.

The displayed confidence intervals are individual
intervals rather than simultaneous multiplicity-adjusted
confidence intervals.


### 36.8. Traffic Sensitivity Visualization

Separate sensitivity figures were generated for mean
latency and P99 latency.

Each figure contains two panels:

1. Baseline and all upgrade configurations.
2. Upgrade configurations only.

The first panel demonstrates the overall performance
improvement relative to the baseline.

The second panel facilitates more detailed comparisons
among the four upgrade configurations.

The figures display replication-level means and
95% confidence intervals.

Configuration B achieved the lowest observed P99
latency across all five traffic scenarios.

However, Configuration A achieved lower observed mean
latency under moderate-high and high traffic.

These results illustrate the importance of selecting
a resource allocation according to the primary
optimization objective.

The two panels use independently determined vertical
axis limits. Their numerical scales should therefore
be considered when comparing visual distances.


### 36.9. Statistical Significance Heatmap

The statistical significance heatmap summarizes the
paired P99 comparisons between Configuration B and
the three alternative upgrade configurations.

Three significance categories were defined:

| Category | Interpretation |
|---|---|
| Green | Significant improvement after global Holm correction |
| Yellow | Significant improvement after within-traffic Holm correction only |
| Gray | Statistical superiority of B not established |

The displayed cell values represent within-traffic
Holm-adjusted p-values.

Very small p-values are displayed as:

p < 0.0001

This notation avoids incorrectly suggesting that
a small rounded p-value is exactly zero.

The heatmap distinguishes statistically supported
improvements from descriptive performance advantages.

Configuration B demonstrated the strongest statistical
evidence under low and normal traffic.

Under moderate-high and high traffic, statistical
superiority was not established after Holm correction.

A nonsignificant comparison does not establish
performance equivalence.


### 36.10. Bottleneck Migration Visualization

The bottleneck migration heatmap identifies the node
with the largest mean waiting time for each traffic
and resource configuration combination.

Each cell displays:

- The identified bottleneck node.
- Its mean waiting time in milliseconds.

Colors represent node identity rather than congestion
severity.

The visualization demonstrates that increasing ingress
capacity alone frequently shifts the waiting-time
bottleneck to the security quarantine node.

Configuration B reduces this downstream congestion
by distributing additional resources between
Nodes 1 and 6.

Under moderate-high and high traffic, Node 1 becomes
the dominant waiting-time bottleneck again in
Configuration B.

The identified bottlenecks are based on average
waiting times rather than instantaneous congestion
or formal throughput constraints.


### 36.11. Node-Level Waiting Time

Node-level waiting times were compared under normal
and high traffic for:

- Baseline.
- Configuration A.
- Configuration B.

A symmetric logarithmic scale was used to represent
both small and large waiting times while retaining
zero values.

The figure displays mean waiting times and individual
95% confidence intervals.

Under normal traffic, Configuration B substantially
reduces waiting at both the ingress router and the
security quarantine node relative to the baseline.

Under high traffic, Configuration A reduces waiting
at Node 1 more effectively but experiences substantial
waiting at Nodes 2 and 6.

Configuration B reduces downstream waiting relative
to Configuration A but experiences substantial
congestion at Node 1.

These results provide a plausible explanation for
the observed performance trade-offs.

However, the node-level results do not establish
a definitive causal decomposition of end-to-end
P99 latency.


### 36.12. Mean-Tail Latency Trade-off

The mean-tail latency trade-off figure compares
Configurations A, B, C, and D under moderate-high
and high traffic.

Mean latency is represented on the horizontal axis,
while P99 latency is represented on the vertical axis.

Lower values are preferable on both axes.

Configuration A achieves the lowest observed mean
latency under these two traffic conditions.

Configuration B achieves the lowest observed P99
latency.

The horizontal and vertical error bars represent
marginal 95% confidence intervals.

They should not be interpreted as joint confidence
regions.

The figure illustrates that minimizing average
latency and minimizing tail latency may require
different resource allocation decisions.

Configuration B remains the preferred candidate
because P99 latency is the primary optimization
metric.


### 36.13. Throughput Sensitivity

The throughput sensitivity figure compares observed
network throughput against the theoretical mean
external arrival rate.

The figure also presents the observation-window
departure-to-arrival count ratio.

The ratio was calculated as:

Count ratio (%) =
    100 * Observation departures / Observation arrivals

The ratio was calculated separately for each
replication and then averaged across replications.

Under high traffic, the baseline configuration
exhibited a substantial throughput shortfall
relative to the expected arrival rate.

The upgraded configurations processed traffic at
rates much closer to the expected arrival rate.

The observation-window count ratio is not a packet
delivery rate or packet loss metric.

The ratio can exceed 100% because packets present
at the beginning of the observation period may
depart during that period.

Similarly, a ratio below 100% may reflect packets
remaining in the network at the observation boundary
rather than packet loss.


### 36.14. CRN Variance Reduction Visualization

The CRN variance reduction figure displays the
estimated variance reduction for each upgrade pair
under all five traffic scenarios.

Separate panels were generated for:

- Mean latency.
- P99 latency.

Positive values indicate estimated variance reduction
relative to an uncorrelated comparison.

Negative values indicate estimated variance increases.

| Metric | Positive Reduction | Negative Reduction |
|---|---:|---:|
| Mean latency | 27 | 3 |
| P99 latency | 21 | 9 |
| Total | 48 | 12 |

The figure demonstrates that CRN was beneficial in
most evaluated comparisons but did not guarantee
variance reduction in every case.

The reported values are sample-based estimates
rather than direct comparisons against separately
executed independent-random-number experiments.


### 36.15. Figure Verification

The visualization module verified all generated
output files.

The automated verification included:

- File existence.
- Nonempty file contents.
- PNG file signatures.
- PDF file signatures.
- Expected output file count.

| Output Format | Expected | Verified |
|---|---:|---:|
| PNG | 10 | 10 |
| PDF | 10 | 10 |
| Total | 20 | 20 |

All automated figure output checks passed during
the initial visualization execution.

The ten initial figures were also visually reviewed
for:

- Consistency with previously reported results.
- Axis labels and measurement units.
- Confidence interval representation.
- Statistical comparison direction.
- Legend placement.
- Color consistency.
- Overall readability.

Two presentation improvements were identified:

1. Replace rounded zero p-values with threshold notation.
2. Move the throughput count-ratio legend outside
   the plotting area.

These presentation changes do not alter the
underlying simulation or statistical results.

The automated checks verify file availability and
basic format consistency but do not independently
establish statistical correctness.

The visual review was based on previously reported
analysis results rather than an independent
recalculation of all source datasets.


### 36.16. Reproducibility and Generated Files

Execution command:

    python -m experiments.plot_optimization

All figures are stored in:

`results/figures/`

Generated figure filenames:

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

Each filename is available with both `.png` and
`.pdf` extensions.

The visualization module can regenerate the figures
using the existing simulation and statistical
analysis output tables without rerunning the
simulation experiments.

## 37. Final Recommendation and Project Evaluation

### 37.1. Project Objective

The objective of this project was to develop and
evaluate a discrete-event simulation model of a
distributed cloud edge-to-core network pipeline.

The project investigated network performance,
processing bottlenecks, and resource allocation
strategies under time-varying traffic conditions.

The primary optimization objective was to minimize
end-to-end P99 latency subject to a budget of
exactly two additional processing resources.


### 37.2. Final Resource Allocation Recommendation

Configuration B is the recommended resource
allocation among the evaluated configurations.

| Node | Baseline Servers | Recommended Servers | Additional Resources |
|---|---:|---:|---:|
| Node 1 | 3 | 4 | 1 |
| Node 2 | 2 | 2 | 0 |
| Node 3 | 4 | 4 | 0 |
| Node 4 | 5 | 5 | 0 |
| Node 5 | 3 | 3 | 0 |
| Node 6 | 1 | 2 | 1 |
| Node 7 | 4 | 4 | 0 |
| Total | 22 | 24 | 2 |

The recommended configuration distributes additional
processing capacity between the ingress router
and the security quarantine node.

This allocation addresses both the primary ingress
bottleneck and potential downstream congestion.


### 37.3. Normal-Traffic Performance Improvement

The following results summarize the performance
of Configuration B relative to the baseline under
normal traffic.

| Metric | Baseline | Configuration B | Improvement |
|---|---:|---:|---:|
| Throughput (packets/s) | 599.85 | 599.85 | Approximately unchanged |
| Mean latency (ms) | 804.21 | 24.15 | 97.00% reduction |
| P99 latency (ms) | 2156.91 | 60.84 | 97.18% reduction |
| Node 3 blocking probability | 0 | 0 | No observed blocking |

Configuration B substantially reduced end-to-end
latency while maintaining approximately the same
network throughput.

The estimated P99 latency of Configuration B was
60.84 ms, with a 95% confidence interval of
[54.53, 67.14] ms.

The results demonstrate that latency improvements
can be substantial even when aggregate throughput
remains approximately unchanged.


### 37.4. Statistical Evidence

Common random numbers were used to synchronize
stochastic inputs across resource configurations
within each replication.

Paired t-tests were conducted to compare P99
latency among the four upgrade configurations.

Under normal traffic, Configuration B demonstrated
statistically significant improvements over all
three alternative upgrades.

| Alternative | Mean P99 Improvement (ms) | Holm-adjusted p-value |
|---|---:|---:|
| Configuration A | 45.5826 | 0.0021 |
| Configuration C | 44.5229 | 0.0039 |
| Configuration D | 41.7704 | 0.0022 |

All three comparisons remained statistically
significant at the 5% significance level after
within-traffic Holm correction.

These results provide statistical evidence supporting
Configuration B among the evaluated alternatives.


### 37.5. Bottleneck Migration

The initial capacity analysis identified Node 1
as the primary potential bottleneck under normal
traffic.

The baseline simulation confirmed substantial
transient congestion at Node 1.

However, increasing ingress processing capacity
alone shifted the dominant waiting-time bottleneck
toward downstream processing nodes.

| Configuration | Waiting-Time Bottleneck | Mean Waiting Time (ms) |
|---|---|---:|
| Baseline | Node 1 | 782.26 |
| Configuration A | Node 6 | 26.43 |
| Configuration B | Node 5 | 3.83 |

Configuration B reduced congestion at both
Node 1 and Node 6.

The findings demonstrate the importance of
considering interactions between processing nodes
rather than optimizing individual nodes in isolation.

Bottleneck identification in this analysis is based
on observed mean waiting times and should not be
interpreted as a formal proof of throughput
constraints.


### 37.6. Traffic Sensitivity and Robustness

The recommended resource allocation was evaluated
under five different traffic scenarios.

| Traffic Scenario | Baseline P99 (ms) | Configuration B P99 (ms) | Reduction |
|---|---:|---:|---:|
| Low | 48.51 | 37.47 | 22.74% |
| Normal | 2156.91 | 60.84 | 97.18% |
| Moderate-high | 5460.12 | 429.86 | 92.13% |
| High | 9271.69 | 2149.48 | 76.82% |
| Elevated background | 2510.98 | 61.20 | 97.56% |

Configuration B achieved the lowest observed
P99 latency across all five evaluated traffic
scenarios.

Among the 15 comparisons between Configuration B
and alternative upgrade configurations:

- Nine demonstrated statistically significant
  improvements after within-traffic Holm correction.
- Six demonstrated statistically significant
  improvements after global Holm correction.

Statistical superiority was not established under
moderate-high and high traffic after Holm correction.

Consequently, the results support the robustness
of Configuration B within the evaluated conditions,
but do not establish statistically significant
superiority under every traffic scenario.


### 37.7. Mean-Tail Latency Trade-off

Configuration B achieved the lowest observed mean
latency under low, normal, and elevated-background
traffic.

Configuration A achieved the lowest observed mean
latency under moderate-high and high traffic.

| Traffic Scenario | Lowest Mean Latency | Lowest P99 Latency |
|---|---|---|
| Low | B | B |
| Normal | B | B |
| Moderate-high | A | B |
| High | A | B |
| Elevated background | B | B |

These findings demonstrate that resource allocation
decisions depend on the selected performance
objective.

Configuration B remains the recommended allocation
because P99 latency is the primary optimization
metric.

If minimizing average latency under heavier traffic
were the primary objective, Configuration A could
be a preferable candidate.


### 37.8. Modeling Assumptions

The simulation incorporates the following assumptions:

- External arrivals follow a nonhomogeneous
  Poisson process.
- Traffic intensity follows a squared-sine function.
- Service times follow the specified probability
  distributions.
- Routing probabilities remain fixed.
- Queues follow a FIFO discipline.
- Transmission delays between nodes are zero.
- Node 3 capacity includes both waiting and
  in-service packets.
- Manufacturing blocking follows a
  blocking-after-service policy.
- Additional processing resources have equal
  unit costs for allocation purposes.

The log-normal service parameters were interpreted
as arithmetic mean and standard deviation.

Node 6 forwards packets directly to Node 7,
following the explicit routing specification.

These assumptions define the scope of the
implemented simulation model.


### 37.9. Experimental Limitations

#### 37.9.1. Synthetic Traffic

The arrival intensity functions were designed
to represent plausible compressed peak-hour
traffic patterns.

They were not calibrated using empirical cloud
network traffic data.

Abrupt traffic bursts, multiple daily peaks,
and more complex arrival dependencies were
not explicitly modeled.

Traffic sensitivity analysis was conducted to
reduce dependence on a single arrival parameter
configuration.


#### 37.9.2. Replication Count

Eight independent replications were used for
each experimental condition.

Although this replication count satisfies the
specified experimental requirement, it limits
statistical power and the precision of estimated
performance differences.

Additional independent replications could improve
the reliability of comparisons under heavier
traffic conditions.


#### 37.9.3. Warm-up Selection

Warm-up durations were selected using Welch's
method and empirical stabilization criteria.

The selected durations were:

- 3000 ms for a background arrival rate of
  0.30 packets/ms.
- 5000 ms for a background arrival rate of
  0.45 packets/ms.

These durations reduce initialization effects
but do not mathematically establish convergence
to an exact stationary distribution.

The main observation period contains time-varying
traffic and is therefore not treated as a
stationary queueing system.


#### 37.9.4. Finite Observation Period

Each main simulation used a 48-second observation
period following warm-up.

A drain period was used to complete packets
arriving during the observation window.

This approach avoids excluding unfinished
observation-cohort packets from latency
measurements.

However, finite-horizon performance does not
establish long-term network stability.


#### 37.9.5. Absence of Observed Blocking

No manufacturing blocking was observed in the
200 main experimental configuration runs.

Blocking functionality was verified separately
using controlled deterministic test scenarios.

Therefore, implementation correctness was
evaluated, but the performance impact of
blocking could not be meaningfully quantified
under the selected main experimental conditions.


### 37.10. Statistical Limitations

#### 37.10.1. Paired t-test Assumptions

Shapiro-Wilk diagnostics identified potential
departures from normality in seven of the
60 paired comparisons.

The small replication count also limits the
ability of normality tests to detect deviations.

Exact sign tests were conducted as supplementary
nonparametric robustness checks.

However, sign tests evaluate the direction of
paired differences rather than their mean
magnitude and therefore address a different
statistical hypothesis.


#### 37.10.2. Common Random Numbers

Estimated variance reduction was positive in
48 of the 60 evaluated paired comparisons.

Negative variance reduction was observed in
the remaining 12 comparisons.

CRN therefore improved estimated comparison
efficiency in most cases but did not guarantee
variance reduction.

The reported variance reduction estimates were
calculated from observed sample variances and
covariances rather than separately executed
independent-random-number experiments.


#### 37.10.3. Multiple Comparisons

Holm correction was applied to account for
multiple statistical comparisons.

Within-traffic and global corrections were
reported separately.

The global correction was applied across the
30 comparisons for each latency metric.

Individual confidence intervals were not
adjusted to provide simultaneous coverage.

Nonsignificant comparisons should not be
interpreted as evidence of equivalence.


#### 37.10.4. Post-selection Inference

Configuration B was selected after evaluating
the observed upgrade performance.

The same experimental dataset was used to
compare Configuration B with the alternatives.

Although multiple comparison corrections were
applied, an independent confirmatory experiment
using newly selected replication seeds was not
conducted.

The statistical findings should therefore be
interpreted as evidence within the evaluated
experimental design rather than independent
confirmatory validation.


### 37.11. Optimization Limitations

The resource allocation search was not exhaustive.

With seven processing nodes and two identical
additional resources, there are 28 possible
allocation combinations when repeated allocation
to the same node is permitted.

Four candidate allocations were evaluated.

The candidate configurations were selected
using theoretical capacity analysis and
observed network bottlenecks.

Configuration B is therefore recommended among
the evaluated candidates rather than established
as the globally optimal resource allocation.

The optimization also assumes equal unit costs
for additional processing resources.

Actual deployment costs, energy consumption,
hardware heterogeneity, and service-level
agreement violation rates were not explicitly
incorporated into the optimization objective.


### 37.12. Verification and Validation Scope

The project distinguishes implementation
verification from real-world model validation.

Implementation verification included:

- Automated unit tests.
- M/M/1 analytical comparisons.
- Routing probability verification.
- NHPP arrival diagnostics.
- Finite buffer verification.
- Manufacturing blocking verification.
- Packet conservation checks.
- Little's Law verification.
- CRN synchronization verification.
- Resource allocation constraint verification.
- Experimental output verification.

The model was not calibrated or validated
against empirical measurements from an actual
distributed cloud network.

Consequently, the findings describe performance
within the specified simulation model and
should not be interpreted as guaranteed
real-world deployment outcomes.


### 37.13. Final Repository Documentation

The repository README was completed to provide:

- Project objectives and background.
- Network architecture.
- Simulation methodology.
- Experimental design.
- Resource allocation configurations.
- Key performance findings.
- Statistical comparison results.
- Final resource allocation recommendation.
- Verification results.
- Repository structure.
- Installation instructions.
- Experiment reproduction commands.
- Modeling assumptions and limitations.
- Author and contribution information.

All nine local image and documentation links
in the README were verified successfully.


### 37.14. Final Repository Verification

The repository was evaluated using a final
verification procedure.

The verification covered:

- Python environment availability.
- Dependency consistency.
- Automated unit tests.
- Required project files.
- Core simulation modules.
- Experiment modules.
- Python syntax.
- Experimental output record counts.
- Optimization figure file signatures.
- Experimental design consistency.
- Replication seed consistency.
- Observation and warm-up durations.
- Resource allocation constraints.
- Duplicate experimental records.
- Unwanted tracked environment and cache files.

All reported final repository verification
checks passed.

The automated test suite contained 257 tests,
which passed during final verification.


### 37.15. Fresh Environment Verification

A temporary Python virtual environment was
created independently of the existing project
development environment.

The dependencies were installed using the
repository's requirements.txt file.

The verification procedure included:

1. Dependency installation.
2. Dependency consistency verification.
3. Automated unit test execution.
4. Baseline statistical analysis.
5. Upgrade statistical analysis.
6. Traffic sensitivity statistical analysis.
7. Robustness evaluation.
8. Optimization figure regeneration.

All reported execution checks completed
successfully.

The optimization visualization module generated
and verified all 20 expected figure files.

Following regeneration, Git reported no changes
to the tracked CSV result tables or PNG figures.

Changes were reported for the regenerated
optimization PDF files.

These PDF changes may reflect generation
metadata differences, although the internal
PDF contents were not independently compared.

The previously committed PDF versions were
retained to avoid unnecessary repository changes.

The fresh environment verification supports
dependency installation and analysis
reproducibility on the development platform.

It does not establish cross-platform compatibility
or complete end-to-end simulation reproducibility
from an empty results directory.


### 37.16. Future Research

Potential extensions of the project include:

- Increasing the number of independent
  replications.
- Conducting independent confirmatory experiments.
- Evaluating all 28 resource allocation
  combinations.
- Investigating alternative traffic intensity
  functions.
- Modeling bursty and correlated arrivals.
- Evaluating additional blocking-intensive
  traffic conditions.
- Incorporating dynamic routing policies.
- Incorporating heterogeneous resource costs.
- Evaluating energy consumption and SLA
  violation rates.
- Calibrating and validating the model using
  real-world network measurements.
- Investigating multi-objective resource
  allocation strategies.

These extensions could improve the generalizability
and practical applicability of the findings.


### 37.17. Final Conclusion

This project developed a modular discrete-event
simulation framework for evaluating a distributed
cloud edge-to-core network pipeline.

The baseline analysis identified substantial
transient congestion at the ingress router
under normal peak-hour traffic.

Resource allocation experiments demonstrated
that increasing capacity at the primary
bottleneck alone could shift congestion
toward downstream processing nodes.

Distributing additional resources between
Nodes 1 and 6 achieved a more effective
reduction in end-to-end P99 latency among
the evaluated configurations.

Under normal traffic, Configuration B reduced
P99 latency by approximately 97.18% and mean
latency by approximately 97.00%, while
maintaining approximately unchanged throughput.

Configuration B also achieved the lowest
observed P99 latency across all five evaluated
traffic scenarios.

The statistical analysis, sensitivity experiments,
and bottleneck migration analysis collectively
support the recommendation of Configuration B
within the scope of the implemented simulation
model and evaluated experimental conditions.

The project demonstrates the importance of
system-wide performance analysis, statistical
evaluation, and traffic sensitivity assessment
when making resource allocation decisions
in distributed network systems.