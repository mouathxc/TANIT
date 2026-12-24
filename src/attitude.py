"""Nadir-pointing attitude and face illumination."""

import numpy as np


FACE_NORMALS = np.array([
    [1, 0, 0],    # +X
    [-1, 0, 0],   # -X
    [0, 1, 0],    # +Y
    [0, -1, 0],   # -Y
    [0, 0, 1],    # +Z
    [0, 0, -1],   # -Z
], dtype=float)

FACE_NAMES = ["+X", "-X", "+Y", "-Y", "+Z", "-Z"]


def nadir_attitude(
    position: np.ndarray,
    inclination_deg: float
) -> np.ndarray:
    """Return body-to-inertial rotation matrix.

    +X: Along-track
    +Y: Opposite orbit normal
    +Z: Nadir
    """

    position = np.asarray(position, dtype=float)

    radial = position / np.linalg.norm(position)

    inclination = np.deg2rad(inclination_deg)

    orbit_normal = np.array([
        0.0,
        -np.sin(inclination),
        np.cos(inclination)
    ])

    z_body = -radial
    y_body = -orbit_normal
    x_body = np.cross(y_body, z_body)

    return np.column_stack([
        x_body,
        y_body,
        z_body
    ])


def solar_incidence(
    rotation: np.ndarray,
    sun_vector: np.ndarray,
    eclipse: bool = False
) -> np.ndarray:
    """Return non-negative solar incidence cosines."""

    if eclipse:
        return np.zeros(6)

    sun_body = rotation.T @ sun_vector

    incidence = FACE_NORMALS @ sun_body

    return np.clip(incidence, 0.0, 1.0)
