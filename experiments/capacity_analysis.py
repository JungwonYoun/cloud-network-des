"""
Theoretical capacity analysis of the cloud network.

This module estimates processing capacities and
identifies potential bottlenecks before simulation.
"""

import math
import pandas as pd

from src.config import NODE_CONFIG, ROUTING

#확률분포와 파라미터를 입력받아 평균 서비스 시간을 계산
def expected_service_time(node):
    """Calculate the expected service time in ms."""

    distribution = node["distribution"]
    params = node["parameters"]

    if distribution == "lognormal":
        return params["mean"]

    elif distribution == "exponential":
        return 1 / params["rate"]

    elif distribution == "triangular":
        return (
            params["min"]
            + params["mode"]
            + params["max"]
        ) / 3

    elif distribution == "weibull":
        return params["scale"] * math.gamma(
            1 + 1 / params["shape"]
        )

    elif distribution == "erlang":
        return params["mean"]

    elif distribution == "gamma":
        return params["shape"] * params["scale"]

    elif distribution == "uniform":
        return (params["min"] + params["max"]) / 2

    raise ValueError(
        f"Unsupported distribution: {distribution}"
    )

#Routing 정보를 이용해 각 Node의 방문 확률을 계산
def calculate_visit_probabilities():
    """Calculate visit probabilities for the acyclic network."""

    probabilities = {
        node_id: 0.0 for node_id in NODE_CONFIG
    }

    probabilities[1] = 1.0

    # Topological order of the current network.
    for source in [1, 2, 3, 4, 5, 6, 7, 8]:
        for destination, probability in ROUTING[source].items():

            probabilities[destination] += (
                probabilities[source] * probability
            )

    return probabilities

#앞의 두 함수 결과를 이용해 처리 용량과 외부 도착률 기준을 계산
def analyze_capacity():
    """Calculate node capacities and external arrival thresholds."""

    visit_probabilities = calculate_visit_probabilities()
    results = []

    for node_id, node in NODE_CONFIG.items():

        # Exclude the sink.
        if node["servers"] == 0:
            continue

        mean_service = expected_service_time(node)

        capacity = (
            node["servers"] / mean_service
        ) * 1000

        visit_probability = visit_probabilities[node_id]

        threshold = capacity / visit_probability

        results.append({
            "Node": node_id,
            "Servers": node["servers"],
            "Mean Service (ms)": mean_service,
            "Capacity (pkt/s)": capacity,
            "Visit Probability": visit_probability,
            "Arrival Threshold (pkt/s)": threshold
        })

    return pd.DataFrame(results)


if __name__ == "__main__":

    results = analyze_capacity()

    print("\nTHEORETICAL CAPACITY ANALYSIS\n")

    print(
        results.round(3).to_string(index=False)
    )

    bottleneck = results.loc[
        results["Arrival Threshold (pkt/s)"].idxmin()
    ]

    print("\nPredicted Bottleneck:")
    print(f"Node {int(bottleneck['Node'])}")

    print(
        "External Arrival Threshold: "
        f"{bottleneck['Arrival Threshold (pkt/s)']:.2f} "
        "packets/sec"
    )

    results.to_csv(
        "results/tables/theoretical_capacity.csv",
        index=False
    )
