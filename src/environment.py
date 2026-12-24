"""Environmental radiation loads for a CubeSat."""

from dataclasses import dataclass

import numpy as np

from src.attitude import FACE_NORMALS


@dataclass
class ThermalEnvironment:
    """Environmental parameters in SI units."""

    solar_irradiance: float = 1361.0
    earth_albedo: float = 0.30
    earth_ir_flux: float = 237.0
    stefan_boltzmann: float = 5.670374419e-8
    space_temperature: float = 3.0

def face_areas(
    x: float,
    y: float,
    z: float
) -> np.ndarray:
    """Areas ordered as +X, -X, +Y, -Y, +Z, -Z."""

    return np.array([
        y * z,
        y * z,
        x * z,
        x * z,
        x * y,
        x * y
    ])


def direct_solar_power(
    incidence: np.ndarray,
    areas: np.ndarray,
    absorptivity: np.ndarray,
    solar_irradiance: float = 1361.0
) -> np.ndarray:
    """Absorbed direct solar power in watts."""

    return (
        solar_irradiance
        * areas
        * absorptivity
        * incidence
    )


class EarthRadiation:
    """Numerical integration over the visible Earth disk.

    Assumptions:
    - Spherical Earth
    - Lambertian infrared emission
    - Lambertian solar reflection
    - Uniform albedo and infrared emission
    - Fixed nadir-pointing attitude
    """

    def __init__(
        self,
        earth_radius: float,
        orbital_radius: float,
        n_radial: int = 40,
        n_azimuth: int = 120
    ):

        self.earth_radius = earth_radius
        self.orbital_radius = orbital_radius

        # Angular radius of Earth as seen by satellite
        theta_max = np.arcsin(
            earth_radius / orbital_radius
        )

        # Integrate uniformly in cos(theta)
        # so each sample has equal solid-angle weight
        u_min = np.cos(theta_max)

        du = (1.0 - u_min) / n_radial

        u = u_min + (
            np.arange(n_radial) + 0.5
        ) * du

        phi = (
            np.arange(n_azimuth) + 0.5
        ) * 2 * np.pi / n_azimuth

        U, PHI = np.meshgrid(
            u, phi, indexing="ij"
        )

        sin_theta = np.sqrt(1.0 - U**2)

        # Directions from satellite toward Earth
        # expressed in body coordinates.
        # +Z points toward Earth's center.
        self.directions = np.stack([
            sin_theta * np.cos(PHI),
            sin_theta * np.sin(PHI),
            U
        ], axis=-1).reshape(-1, 3)

        self.solid_angle = (
            du * 2 * np.pi / n_azimuth
        )

        # Projected solid angle for each spacecraft face
        incidence = np.maximum(
            FACE_NORMALS @ self.directions.T,
            0.0
        )

        self.weights = (
            incidence * self.solid_angle / np.pi
        )

        # View factors for all six faces
        self.view_factors = np.sum(
            self.weights, axis=1
        )

        # Ray-sphere intersection
        # Earth center in spacecraft body coordinates
        center = np.array([
            0.0, 0.0, orbital_radius
        ])

        projection = self.directions @ center

        discriminant = (
            projection**2
            - orbital_radius**2
            + earth_radius**2
        )

        distance = projection - np.sqrt(
            np.maximum(discriminant, 0.0)
        )

        surface_points = (
            distance[:, None] * self.directions
        )

        # Outward normal at each Earth surface point
        self.earth_normals = (
            surface_points - center
        ) / earth_radius

    def infrared_flux(
        self,
        earth_ir_flux: float = 237.0
    ) -> np.ndarray:
        """Incident Earth infrared flux in W/m²."""

        return earth_ir_flux * self.view_factors

    def albedo_flux(
        self,
        sun_body: np.ndarray,
        solar_irradiance: float = 1361.0,
        albedo: float = 0.30
    ) -> np.ndarray:
        """Incident reflected solar flux in W/m²."""

        # Only sunlit Earth surface elements reflect light
        solar_cosine = np.maximum(
            self.earth_normals @ sun_body,
            0.0
        )

        return (
            albedo
            * solar_irradiance
            * (self.weights @ solar_cosine)
        )


def emitted_radiation(
    temperature: np.ndarray,
    areas: np.ndarray,
    emissivity: np.ndarray,
    sigma: float = 5.670374419e-8,
    space_temperature: float = 3.0
) -> np.ndarray:
    """Net outward radiation relative to deep space."""

    temperature = np.asarray(
        temperature, dtype=float
    )

    return (
        emissivity
        * sigma
        * areas
        * (temperature**4 - space_temperature**4)
    )
