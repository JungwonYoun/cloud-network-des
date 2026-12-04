"""Reusable statistical analysis for simulation experiments."""

import numpy as np
from scipy import stats

from src.config import CONFIDENCE_LEVEL


def calculate_confidence_interval(
    values,
    confidence_level=CONFIDENCE_LEVEL
):
    """Calculate a Student's t confidence interval."""

    values = np.asarray(values, dtype=float)

    # Input validation
    if values.ndim != 1:
        raise ValueError(
            "Input must be a one-dimensional array."
        )

    if len(values) < 2:
        raise ValueError(
            "At least two observations are required."
        )

    if not np.isfinite(values).all():
        raise ValueError(
            "Observations must contain finite values."
        )

    if not 0 < confidence_level < 1:
        raise ValueError(
            "Confidence level must be between 0 and 1."
        )

    # Sample statistics
    n = len(values)

    mean = float(np.mean(values))

    std = float(np.std(values, ddof=1))

    standard_error = std / np.sqrt(n)

    degrees_of_freedom = n - 1

    # Student's t critical value
    alpha = 1 - confidence_level

    t_critical = stats.t.ppf(
        1 - alpha / 2,
        df=degrees_of_freedom
    )

    # Confidence interval
    half_width = t_critical * standard_error

    ci_lower = mean - half_width
    ci_upper = mean + half_width

    # Relative precision
    relative_half_width_pct = (
        half_width / abs(mean) * 100
        if mean != 0
        else None
    )

    # Identify zero-variance samples
    zero_variance = bool(np.all(values == values[0]))

    return {
        "n": n,
        "mean": mean,
        "std": std,
        "standard_error": float(standard_error),
        "degrees_of_freedom": degrees_of_freedom,
        "confidence_level": confidence_level,
        "t_critical": float(t_critical),
        "ci_lower": float(ci_lower),
        "ci_upper": float(ci_upper),
        "half_width": float(half_width),
        "relative_half_width_pct": (
            relative_half_width_pct
        ),
        "minimum": float(np.min(values)),
        "maximum": float(np.max(values)),
        "zero_variance": zero_variance
    }
