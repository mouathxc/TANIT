"""Single-node transient spacecraft thermal model."""

from dataclasses import dataclass

import numpy as np
from scipy.integrate import solve_ivp


@dataclass
class SingleNodeThermalModel:
    """Lumped-capacitance spacecraft model in SI units."""

    mass: float
    specific_heat: float
    areas: np.ndarray
    emissivities: np.ndarray

    internal_power: float = 5.0
    sigma: float = 5.670374419e-8
    space_temperature: float = 3.0

    def __post_init__(self):

        self.areas = np.asarray(
            self.areas, dtype=float
        )

        self.emissivities = np.asarray(
            self.emissivities, dtype=float
        )

        if self.mass <= 0:
            raise ValueError("Mass must be positive.")

        if self.specific_heat <= 0:
            raise ValueError(
                "Specific heat must be positive."
            )

        if self.areas.shape != self.emissivities.shape:
            raise ValueError(
                "Areas and emissivities must have matching shapes."
            )

        if np.any(self.areas <= 0):
            raise ValueError("Areas must be positive.")

        if np.any(
            (self.emissivities < 0)
            | (self.emissivities > 1)
        ):
            raise ValueError(
                "Emissivity must be between zero and one."
            )

    @property
    def thermal_capacitance(self):
        """Total thermal capacitance in J/K."""

        return self.mass * self.specific_heat

    @property
    def effective_radiating_area(self):
        """Emissivity-weighted external area in m²."""

        return np.sum(
            self.areas * self.emissivities
        )

    def radiative_power(self, temperature):
        """Net outward radiative power in watts."""

        temperature = np.asarray(
            temperature, dtype=float
        )

        return (
            self.sigma
            * self.effective_radiating_area
            * (
                temperature**4
                - self.space_temperature**4
            )
        )

    def equilibrium_temperature(
        self,
        environmental_power
    ):
        """Equilibrium temperature for constant heating."""

        coefficient = (
            self.sigma
            * self.effective_radiating_area
        )

        if coefficient <= 0:
            raise ValueError(
                "Radiating area must be positive."
            )

        total_power = (
            environmental_power
            + self.internal_power
        )

        return (
            total_power / coefficient
            + self.space_temperature**4
        )**0.25

    def temperature_rate(
        self,
        temperature,
        environmental_power
    ):
        """Temperature derivative in K/s."""

        net_power = (
            environmental_power
            + self.internal_power
            - self.radiative_power(temperature)
        )

        return (
            net_power / self.thermal_capacitance
        )

    def solve(
        self,
        time,
        initial_temperature,
        environmental_power,
        rtol=1e-6,
        atol=1e-8,
        max_step=10.0
    ):
        """Integrate the nonlinear thermal ODE.

        environmental_power must be a callable
        accepting time in seconds and returning watts.
        """

        time = np.asarray(time, dtype=float)

        if initial_temperature <= 0:
            raise ValueError(
                "Initial temperature must be positive."
            )

        def rhs(t, state):

            temperature = state[0]

            power = environmental_power(t)

            return [
                self.temperature_rate(
                    temperature, power
                )
            ]

        solution = solve_ivp(
            rhs,
            (time[0], time[-1]),
            [initial_temperature],
            t_eval=time,
            method="RK45",
            rtol=rtol,
            atol=atol,
            max_step=max_step
        )

        if not solution.success:
            raise RuntimeError(solution.message)

        return solution.y[0]
