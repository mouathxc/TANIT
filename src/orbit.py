"""Circular orbital mechanics for a CubeSat."""

from dataclasses import dataclass

import numpy as np


@dataclass
class CircularOrbit:
    """Circular Earth orbit using SI units."""

    altitude: float = 500_000.0
    earth_radius: float = 6_371_000.0
    mu: float = 3.986004418e14
    inclination_deg: float = 51.6

    def __post_init__(self):
        if self.altitude < 0:
            raise ValueError("Altitude must be non-negative.")

    @property
    def radius(self) -> float:
        """Orbital radius in metres."""
        return self.earth_radius + self.altitude

    @property
    def velocity(self) -> float:
        """Orbital velocity in m/s."""
        return np.sqrt(self.mu / self.radius)

    @property
    def period(self) -> float:
        """Orbital period in seconds."""
        return 2 * np.pi * np.sqrt(
            self.radius**3 / self.mu
        )

    @property
    def angular_velocity(self) -> float:
        """Orbital angular velocity in rad/s."""
        return np.sqrt(self.mu / self.radius**3)

    def position(self, time) -> np.ndarray:
        """Calculate spacecraft position in metres.

        The ascending node is aligned with the X-axis.
        """
        time = np.asarray(time, dtype=float)

        theta = self.angular_velocity * time
        inclination = np.deg2rad(self.inclination_deg)

        x = self.radius * np.cos(theta)
        y = self.radius * np.sin(theta) * np.cos(inclination)
        z = self.radius * np.sin(theta) * np.sin(inclination)

        return np.stack((x, y, z), axis=-1)
