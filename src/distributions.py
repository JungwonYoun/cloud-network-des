"""
Random variate generation for the cloud network simulation.

Provides distribution parameter conversion, separate random
number streams, and service time sampling.

All service times are expressed in milliseconds.
"""

import math

import numpy as np


# ==================================================
# 1. LOG-NORMAL PARAMETER CONVERSION
# ==================================================

def lognormal_parameters(mean, std):
    """Convert arithmetic mean and SD to log-space parameters."""

    if not math.isfinite(mean) or mean <= 0:
        raise ValueError("Mean must be positive and finite.")

    if not math.isfinite(std) or std < 0:
        raise ValueError("Standard deviation must be non-negative and finite.")

    sigma_squared = math.log1p((std / mean) ** 2)

    sigma = math.sqrt(sigma_squared)

    mu = math.log(mean) - sigma_squared / 2

    return mu, sigma


# ==================================================
# 2. RANDOM NUMBER STREAMS
# ==================================================

class RandomStreams:
    """Manage separate random number generators."""

    def __init__(self, seed):

        self.seed = seed

        seed_sequence = np.random.SeedSequence(seed)

        child_seeds = seed_sequence.spawn(10)

        # External arrival process
        self.arrival = np.random.default_rng(
            child_seeds[0]
        )

        # Routing decisions at Nodes 2 and 3
        self.routing = {
            2: np.random.default_rng(child_seeds[1]),
            3: np.random.default_rng(child_seeds[2])
        }

        # Service times at Nodes 1 through 7
        self.service = {
            node_id: np.random.default_rng(
                child_seeds[node_id + 2]
            )
            for node_id in range(1, 8)
        }

    def packet_rng(self, packet_id, node_id, purpose):
        """Create a reproducible packet-level random generator."""
        
        purpose_codes = {
            "routing": 1,
            "service": 2
        }
    
        seed_sequence = np.random.SeedSequence(
            self.seed,
            spawn_key=(
                100,
                purpose_codes[purpose],
                node_id,
                packet_id
            )
        )
    
        return np.random.default_rng(seed_sequence)


# ==================================================
# 3. DISTRIBUTION SAMPLING
# ==================================================

def sample_distribution(
    rng,
    distribution,
    parameters,
    size=None
):
    """
    Generate random variates from a specified distribution.

    Parameters
    ----------
    rng : numpy.random.Generator
        Random number generator.
    distribution : str
        Distribution name.
    parameters : dict
        Distribution parameters.
    size : int or None
        Number of samples. If None, return one sample.
    """

    distribution = distribution.lower()

    if distribution == "lognormal":

        mu, sigma = lognormal_parameters(
            parameters["mean"],
            parameters["std"]
        )

        return rng.lognormal(
            mean=mu,
            sigma=sigma,
            size=size
        )

    elif distribution == "exponential":

        rate = parameters["rate"]

        if not math.isfinite(rate) or rate <= 0:
            raise ValueError("Rate must be positive and finite.")

        return rng.exponential(
            scale=1 / rate,
            size=size
        )

    elif distribution == "triangular":

        return rng.triangular(
            left=parameters["min"],
            mode=parameters["mode"],
            right=parameters["max"],
            size=size
        )

    elif distribution == "weibull":

        shape = parameters["shape"]
        scale = parameters["scale"]

        if not math.isfinite(shape) or shape <= 0:
            raise ValueError("Shape must be positive and finite.")

        if not math.isfinite(scale) or scale <= 0:
            raise ValueError("Scale must be positive and finite.")

        return scale * rng.weibull(
            a=shape,
            size=size
        )

    elif distribution == "erlang":

        shape = parameters["shape"]
        mean = parameters["mean"]

        if (
            not math.isfinite(shape)
            or shape <= 0
            or int(shape) != shape
        ):
            raise ValueError(
                "Erlang shape must be a positive integer."
            )

        if not math.isfinite(mean) or mean <= 0:
            raise ValueError("Mean must be positive and finite.")

        return rng.gamma(
            shape=shape,
            scale=mean / shape,
            size=size
        )

    elif distribution == "gamma":

        return rng.gamma(
            shape=parameters["shape"],
            scale=parameters["scale"],
            size=size
        )

    elif distribution == "uniform":

        return rng.uniform(
            low=parameters["min"],
            high=parameters["max"],
            size=size
        )

    else:

        raise ValueError(
            f"Unsupported distribution: {distribution}"
        )


# ==================================================
# 4. NODE SERVICE TIME SAMPLING
# ==================================================

def sample_service_time(
    node_id,
    node_config,
    random_streams
):
    """Generate one service time for a processing node."""

    service_time = sample_distribution(
        rng=random_streams.service[node_id],
        distribution=node_config["distribution"],
        parameters=node_config["parameters"]
    )

    if not math.isfinite(service_time) or service_time < 0:
        raise ValueError("Invalid service time generated.")

    return float(service_time)