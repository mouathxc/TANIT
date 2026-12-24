"""Solar geometry and cylindrical Earth eclipse model."""

import numpy as np

from src.orbit import CircularOrbit


def sun_direction(
    orbit: CircularOrbit,
    beta_angle_deg: float = 0.0
) -> np.ndarray:
    """Return the Earth-to-Sun unit vector.

    Beta is measured relative to the orbital plane.
    The projected Sun direction is aligned with +X.
    """
    if not -90 <= beta_angle_deg <= 90:
        raise ValueError("Beta must be between -90 and 90 degrees.")

    beta = np.deg2rad(beta_angle_deg)
    inclination = np.deg2rad(orbit.inclination_deg)

    p = np.array([1.0, 0.0, 0.0])

    normal = np.array([
        0.0,
        -np.sin(inclination),
        np.cos(inclination)
    ])

    return np.cos(beta) * p + np.sin(beta) * normal


def is_eclipsed(
    position: np.ndarray,
    sun_vector: np.ndarray,
    earth_radius: float
) -> np.ndarray:
    """Detect eclipse using a cylindrical Earth shadow."""

    position = np.asarray(position, dtype=float)

    projection = position @ sun_vector

    perpendicular = (
        position
        - projection[..., None] * sun_vector
    )

    distance = np.linalg.norm(
        perpendicular, axis=-1
    )

    behind_earth = projection < 0

    inside_shadow = distance < earth_radius

    return behind_earth & inside_shadow


def eclipse_duration(
    orbit: CircularOrbit,
    beta_angle_deg: float = 0.0
) -> float:
    """Analytical eclipse duration in seconds."""

    beta = np.deg2rad(beta_angle_deg)

    ratio = orbit.earth_radius / orbit.radius

    critical_beta = np.arcsin(ratio)

    if abs(beta) >= critical_beta:
        return 0.0

    argument = (
        np.sqrt(1 - ratio**2) / np.cos(beta)
    )

    half_angle = np.arccos(
        np.clip(argument, -1.0, 1.0)
    )

    return orbit.period * half_angle / np.pi
