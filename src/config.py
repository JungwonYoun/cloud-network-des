"""
Simulation configuration for CSC 546 Project Option B.

All time values are expressed in milliseconds unless
otherwise specified.

Modeling assumptions are documented in docs/assumptions.md.
"""


# ==================================================
# 1. SIMULATION SETTINGS
# ==================================================

TIME_UNIT = "ms"

OBSERVATION_TIME = 48000.0
WARMUP_TIME = 3000.0  # milliseconds

NUM_REPLICATIONS = 8
CONFIDENCE_LEVEL = 0.95

INITIAL_NODE = 1
SINK_NODE = 8


# ==================================================
# 2. NODE CONFIGURATION
# ==================================================

NODE_CONFIG = {

    # Node 1: Ingress Edge Router
    1: {
        "name": "Ingress Edge Router",
        "servers": 3,
        "distribution": "lognormal",
        "parameters": {
            "mean": 4.0,
            "std": 1.2
        },
        "capacity": None
    },

    # Node 2: Deep Packet Inspection and Firewall
    2: {
        "name": "DPI and Firewall",
        "servers": 2,
        "distribution": "exponential",
        "parameters": {
            "rate": 0.5
        },
        "capacity": None
    },

    # Node 3: Central Load Balancer
    3: {
        "name": "Central Load Balancer",
        "servers": 4,
        "distribution": "triangular",
        "parameters": {
            "min": 1.0,
            "mode": 2.0,
            "max": 4.0
        },
        "capacity": 15
    },

    # Node 4: Compute Cluster A
    4: {
        "name": "Compute Cluster A",
        "servers": 5,
        "distribution": "weibull",
        "parameters": {
            "shape": 1.5,
            "scale": 6.0
        },
        "capacity": None
    },

    # Node 5: Compute Cluster B
    5: {
        "name": "Compute Cluster B",
        "servers": 3,
        "distribution": "erlang",
        "parameters": {
            "shape": 3,
            "mean": 8.0
        },
        "capacity": None
    },

    # Node 6: Security Quarantine
    6: {
        "name": "Security Quarantine",
        "servers": 1,
        "distribution": "gamma",
        "parameters": {
            "shape": 2.0,
            "scale": 5.0
        },
        "capacity": None
    },

    # Node 7: Database Ingestion
    7: {
        "name": "Database Ingestion",
        "servers": 4,
        "distribution": "uniform",
        "parameters": {
            "min": 2.0,
            "max": 5.0
        },
        "capacity": None
    },

    # Node 8: Sink
    8: {
        "name": "Sink",
        "servers": 0,
        "distribution": None,
        "parameters": {},
        "capacity": None
    }
}


# ==================================================
# 3. ROUTING CONFIGURATION
# ==================================================

ROUTING = {
    1: {2: 1.0},
    2: {3: 0.9, 6: 0.1},
    3: {4: 0.6, 5: 0.4},
    4: {7: 1.0},
    5: {7: 1.0},
    6: {7: 1.0},
    7: {8: 1.0},
    8: {}
}


# ==================================================
# 4. MODELING ASSUMPTIONS
# ==================================================

QUEUE_DISCIPLINE = "FIFO"

TRANSMISSION_DELAY = 0.0

BLOCKING_POLICY = "blocking_after_service"

# Provisional interpretation of Node 3 capacity.
# Alternatives: "total_system", "waiting_buffer"
BUFFER_CAPACITY_MODE = "total_system"

# Provisional interpretation of Node 1 parameters.
LOGNORMAL_PARAMETER_MODE = "arithmetic"

DRAIN_AFTER_OBSERVATION = True


# ==================================================
# 5. TRAFFIC CONFIGURATION
# ==================================================

ARRIVAL_CONFIG = {
    "process": "NHPP",
    "function": "squared_sine",
    "rate_unit": "packets/ms",

    # Initial baseline rates based on theoretical capacity.
    # Minimum: 40% of Node 1 capacity.
    # Peak: 120% of Node 1 capacity.
    "min_rate": 0.3,
    "peak_rate": 0.9,

    "warmup_pattern": "constant_modest"
}


# ==================================================
# 6. EXPERIMENTAL SETTINGS
# ==================================================

BASE_SEED = 42

ADDITIONAL_RESOURCES = 2

NUM_ALTERNATIVE_CONFIGURATIONS = 3

OPTIMIZATION_METRIC = "p99_latency"
