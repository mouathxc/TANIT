"""Multi-node spacecraft thermal network."""

from dataclasses import dataclass

import numpy as np
from scipy.integrate import solve_ivp


def build_conductance_matrix(names, connections):
    """Construct a symmetric conductance matrix."""

    names = list(names)

    if len(set(names)) != len(names):
        raise ValueError("Node names must be unique.")

    index = {
        name: i
        for i, name in enumerate(names)
    }

    matrix = np.zeros(
        (len(names), len(names))
    )

    for first, second, conductance in connections:

        i = index[first]
        j = index[second]

        conductance = float(conductance)

        if i == j:
            raise ValueError("Self-connections are invalid.")

        if not np.isfinite(conductance) or conductance < 0:
            raise ValueError("Invalid conductance.")

        matrix[i, j] += conductance
        matrix[j, i] += conductance

    return matrix


@dataclass
class MultiNodeThermalModel:
    """Nonlinear conductive-radiative thermal network."""

    names: list
    masses: np.ndarray
    specific_heats: np.ndarray
    areas: np.ndarray
    emissivities: np.ndarray
    internal_powers: np.ndarray
    conductance: np.ndarray

    sigma: float = 5.670374419e-8
    space_temperature: float = 3.0

    def __post_init__(self):

        self.names = list(self.names)

        n = len(self.names)

        if n == 0 or len(set(self.names)) != n:
            raise ValueError("Invalid node names.")

        for field in [
            "masses",
            "specific_heats",
            "areas",
            "emissivities",
            "internal_powers"
        ]:

            values = np.asarray(
                getattr(self, field),
                dtype=float
            )

            if values.shape != (n,):
                raise ValueError(
                    f"Invalid shape for {field}."
                )

            if not np.all(np.isfinite(values)):
                raise ValueError(
                    f"Non-finite values in {field}."
                )

            setattr(self, field, values)

        self.conductance = np.asarray(
            self.conductance,
            dtype=float
        )

        if self.conductance.shape != (n, n):
            raise ValueError(
                "Invalid conductance matrix shape."
            )

        if not np.all(np.isfinite(self.conductance)):
            raise ValueError("Invalid conductance matrix.")

        if np.any(self.masses <= 0):
            raise ValueError("Masses must be positive.")

        if np.any(self.specific_heats <= 0):
            raise ValueError(
                "Specific heats must be positive."
            )

        if np.any(self.areas < 0):
            raise ValueError(
                "Areas must be non-negative."
            )

        if np.any(
            (self.emissivities < 0)
            | (self.emissivities > 1)
        ):
            raise ValueError("Invalid emissivity.")

        if np.any(self.conductance < 0):
            raise ValueError(
                "Conductance must be non-negative."
            )

        if not np.allclose(
            self.conductance,
            self.conductance.T
        ):
            raise ValueError(
                "Conductance matrix must be symmetric."
            )

        if not np.allclose(
            np.diag(self.conductance), 0
        ):
            raise ValueError(
                "Conductance diagonal must be zero."
            )

        # Conductive graph Laplacian

        self.laplacian = (
            np.diag(
                self.conductance.sum(axis=1)
            )
            - self.conductance
        )

    @property
    def capacitances(self):
        """Individual thermal capacitances in J/K."""

        return self.masses * self.specific_heats

    @property
    def total_mass(self):

        return self.masses.sum()

    @property
    def total_capacitance(self):

        return self.capacitances.sum()

    def conductive_power(self, temperature):
        """Net conductive power entering each node."""

        temperature = np.asarray(
            temperature, dtype=float
        )

        return -temperature @ self.laplacian.T

    def radiative_power(self, temperature):
        """Outward radiative power from each node."""

        temperature = np.asarray(
            temperature, dtype=float
        )

        return (
            self.sigma
            * self.areas
            * self.emissivities
            * (
                temperature**4
                - self.space_temperature**4
            )
        )

    def temperature_rate(
        self,
        temperature,
        environmental_power
    ):

        net_power = (
            environmental_power
            + self.internal_powers
            + self.conductive_power(temperature)
            - self.radiative_power(temperature)
        )

        return net_power / self.capacitances

    def solve(
        self,
        time,
        initial_temperature,
        environmental_power,
        rtol=1e-6,
        atol=1e-8,
        max_step=10.0
    ):
        """Solve coupled thermal ODEs using RK45."""

        time = np.asarray(time, dtype=float)

        initial_temperature = np.asarray(
            initial_temperature,
            dtype=float
        )

        if initial_temperature.ndim == 0:

            initial_temperature = np.full(
                len(self.names),
                float(initial_temperature)
            )

        if initial_temperature.shape != (
            len(self.names),
        ):
            raise ValueError(
                "Invalid initial temperature shape."
            )

        if np.any(initial_temperature <= 0):
            raise ValueError(
                "Temperatures must be positive in Kelvin."
            )

        def rhs(t, temperature):

            return self.temperature_rate(
                temperature,
                environmental_power(t)
            )

        solution = solve_ivp(
            rhs,
            (time[0], time[-1]),
            initial_temperature,
            t_eval=time,
            method="RK45",
            rtol=rtol,
            atol=atol,
            max_step=max_step
        )

        if not solution.success:
            raise RuntimeError(solution.message)

        # Rows represent time; columns represent nodes.

        return solution.y.T
