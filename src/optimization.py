
"""Passive thermal control design evaluation."""

from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from src.orbit import CircularOrbit
from src.attitude import FACE_NAMES
from src.environment import face_areas
from src.thermal_network import (
    MultiNodeThermalModel,
    build_conductance_matrix,
)


class ThermalOptimizer:
    """Evaluate candidate passive thermal designs."""

    def __init__(self, root):

        self.root = Path(root)

        self.config = self.load_yaml("baseline.yaml")
        self.materials = self.load_yaml("materials.yaml")
        self.network = self.load_yaml("thermal_network.yaml")
        self.settings = self.load_yaml("optimization.yaml")

        self.variables = self.settings["design_variables"]
        self.variable_names = list(self.variables)

        self.nodes = self.network["nodes"]
        self.names = list(self.nodes)
        self.index = {
            name: i for i, name in enumerate(self.names)
        }

        self.n = len(self.names)

        self.masses = np.array([
            self.nodes[name]["mass"]
            for name in self.names
        ], dtype=float)

        self.specific_heats = np.array([
            self.nodes[name]["specific_heat"]
            for name in self.names
        ], dtype=float)

        self.internal_powers = np.array([
            self.nodes[name]["internal_power"]
            for name in self.names
        ], dtype=float)

        orbit_config = self.config["orbit"]
        earth = self.config["earth"]

        self.orbit = CircularOrbit(
            altitude=float(orbit_config["altitude"]),
            earth_radius=float(earth["radius"]),
            mu=float(earth["gravitational_parameter"]),
            inclination_deg=float(
                orbit_config["inclination_deg"]
            ),
        )

        self.period = self.orbit.period

        dimensions = self.config["spacecraft"]["dimensions"]

        external_areas = face_areas(
            float(dimensions["x"]),
            float(dimensions["y"]),
            float(dimensions["z"]),
        )

        self.areas = np.zeros(self.n)
        self.alpha_base = np.zeros(self.n)
        self.epsilon_base = np.zeros(self.n)

        for j, face in enumerate(FACE_NAMES):

            i = self.index[face]

            self.areas[i] = external_areas[j]

            self.alpha_base[i] = float(
                self.materials["faces"][face]["absorptivity"]
            )

            self.epsilon_base[i] = float(
                self.materials["faces"][face]["emissivity"]
            )

        self.simulation = self.settings["simulation"]

        self.dt = float(self.simulation["time_step"])

        self.local_time = np.linspace(
            0,
            self.period,
            int(np.ceil(self.period / self.dt)) + 1,
        )

        self.load_environment()


    def load_yaml(self, filename):

        with open(
            self.root / "config" / filename,
            encoding="utf-8",
        ) as file:

            return yaml.safe_load(file)


    @property
    def baseline_design(self):

        return {
            name: float(values["baseline"])
            for name, values in self.variables.items()
        }


    @property
    def bounds(self):

        return [
            (
                float(self.variables[name]["minimum"]),
                float(self.variables[name]["maximum"]),
            )
            for name in self.variable_names
        ]


    def load_environment(self):
        """Recover incident loads from absorbed baseline power."""

        loads = pd.read_csv(
            self.root / "results" / "environmental_loads.csv"
        )

        source_time = loads["time_s"].to_numpy(dtype=float)

        if not np.all(np.isfinite(source_time)):
            raise ValueError("Invalid environmental time data.")

        if not np.all(np.diff(source_time) > 0):
            raise ValueError("Environmental time must increase.")

        if source_time[0] > 0 or source_time[-1] < self.period:
            raise ValueError("Environmental data must cover one orbit.")

        mask = source_time < self.period

        self.orbital_time = np.append(
            source_time[mask],
            self.period,
        )

        shape = (len(self.orbital_time), self.n)

        self.incident_shortwave = np.zeros(shape)
        self.incident_infrared = np.zeros(shape)

        for face in FACE_NAMES:

            i = self.index[face]

            solar = loads[f"solar_{face}_W"].to_numpy()
            albedo = loads[f"albedo_{face}_W"].to_numpy()
            infrared = loads[f"ir_{face}_W"].to_numpy()

            if self.alpha_base[i] <= 0:
                raise ValueError("Baseline absorptivity must be positive.")

            if self.epsilon_base[i] <= 0:
                raise ValueError("Baseline emissivity must be positive.")

            self.incident_shortwave[:, i] = np.interp(
                self.orbital_time,
                source_time,
                (solar + albedo) / self.alpha_base[i],
            )

            self.incident_infrared[:, i] = np.interp(
                self.orbital_time,
                source_time,
                infrared / self.epsilon_base[i],
            )

        for values in (
            self.incident_shortwave,
            self.incident_infrared,
        ):

            if not np.all(np.isfinite(values)):
                raise ValueError("Invalid environmental power.")

            if np.any(values < -1e-10):
                raise ValueError("Negative incident radiation.")


    def validate_design(self, design):

        if set(design) != set(self.variable_names):
            raise ValueError("Invalid design variables.")

        for name, value in design.items():

            lower = float(self.variables[name]["minimum"])
            upper = float(self.variables[name]["maximum"])

            if not np.isfinite(value):
                raise ValueError(f"Invalid value: {name}")

            if not lower <= value <= upper:
                raise ValueError(f"Outside bounds: {name}")


    def build_model(self, design, uncertainty=None):
        """Construct a candidate thermal network."""

        self.validate_design(design)
        uncertainty = {} if uncertainty is None else uncertainty

        battery_power_factor = float(
            uncertainty.get("battery_power_factor", 1.0)
        )

        environmental_power_factor = float(
            uncertainty.get("environmental_power_factor", 1.0)
        )

        battery_conductance_factor = float(
            uncertainty.get("battery_conductance_factor", 1.0)
        )

        factors = np.array([
            battery_power_factor,
            environmental_power_factor,
            battery_conductance_factor,
        ])

        if not np.all(np.isfinite(factors)) or np.any(factors <= 0):
            raise ValueError("Invalid uncertainty factors.")

        internal_powers = self.internal_powers.copy()

        internal_powers[self.index["battery"]] *= battery_power_factor

        alpha = self.alpha_base.copy()
        epsilon = self.epsilon_base.copy()

        for face in ("+X", "-X", "+Y", "-Y"):

            epsilon[self.index[face]] = design["side_emissivity"]

        for face in ("+Z", "-Z"):

            i = self.index[face]

            alpha[i] = design["end_absorptivity"]
            epsilon[i] = design["end_emissivity"]

        connections = []

        for first, second, conductance in self.network["connections"]:

            for component in ("battery", "electronics", "payload"):

                if {first, second} == {component, "structure"}:

                    conductance = design[f"{component}_conductance"]

                    if component == "battery":
                        conductance *= battery_conductance_factor

            connections.append(
                (first, second, conductance)
            )

        matrix = build_conductance_matrix(
            self.names,
            connections,
        )

        model = MultiNodeThermalModel(
            names=self.names,
            masses=self.masses.copy(),
            specific_heats=self.specific_heats.copy(),
            areas=self.areas.copy(),
            emissivities=epsilon,
            internal_powers=internal_powers,
            conductance=matrix,
            sigma=float(
                self.config["environment"]["stefan_boltzmann"]
            ),
            space_temperature=float(
                self.config["environment"]["space_temperature"]
            ),
        )

        orbital_power = environmental_power_factor * (
        self.incident_shortwave * alpha
        + self.incident_infrared * epsilon
        )

        def environmental_power(t):

            phase = np.asarray(t) % self.period

            return np.stack([
                np.interp(
                    phase,
                    self.orbital_time,
                    orbital_power[:, i],
                )
                for i in range(self.n)
            ], axis=-1)

        return model, environmental_power


    def evaluate(self, design, uncertainty=None):
        """Simulate a candidate until periodic convergence."""

        model, environmental_power = self.build_model(
        design,
        uncertainty=uncertainty,
        )

        initial_temperature = float(
            self.config["spacecraft"]["initial_temperature"]
        )

        current = np.full(
            self.n,
            initial_temperature,
        )

        minimum_orbits = int(
            self.simulation["minimum_orbits"]
        )

        maximum_orbits = int(
            self.simulation["maximum_orbits"]
        )

        tolerance = float(
            self.simulation["periodic_tolerance"]
        )

        rtol = float(
            self.simulation["relative_tolerance"]
        )

        atol = float(
            self.simulation["absolute_tolerance"]
        )

        previous = None
        converged = False
        error = np.inf

        for k in range(maximum_orbits):

            absolute_time = self.local_time + k * self.period

            profile = model.solve(
                time=absolute_time,
                initial_temperature=current,
                environmental_power=environmental_power,
                rtol=rtol,
                atol=atol,
                max_step=self.dt,
            )

            current = profile[-1].copy()

            if previous is not None:

                error = float(
                    np.max(np.abs(profile - previous))
                )

                if k + 1 >= minimum_orbits and error < tolerance:

                    converged = True
                    break

            previous = profile.copy()

        temperature_c = profile - 273.15

        result = dict(design)

        result["simulated_orbits"] = k + 1
        result["periodic_convergence"] = converged
        result["periodic_error_K"] = error

        total_violation = 0.0

        for component, limits in self.settings["constraints"].items():

            i = self.index[component]

            T = temperature_c[:, i]

            minimum = float(np.min(T))
            maximum = float(np.max(T))

            mean = float(
                np.trapezoid(T, self.local_time) / self.period
            )

            lower = float(limits["minimum"])
            upper = float(limits["maximum"])

            violation = (
                max(0.0, lower - minimum)
                + max(0.0, maximum - upper)
            )

            result[f"{component}_minimum_C"] = minimum
            result[f"{component}_maximum_C"] = maximum
            result[f"{component}_mean_C"] = mean
            result[f"{component}_swing_K"] = maximum - minimum
            result[f"{component}_violation_K"] = violation

            total_violation += violation

        result["total_violation_K"] = total_violation

        result["feasible"] = (
            converged and total_violation <= 1e-8
        )

        target = float(
            self.settings["objectives"]["battery_target_minimum_C"]
        )

        result["battery_target_met"] = (
            result["feasible"]
            and result["battery_minimum_C"] >= target
        )

        # Final-orbit global energy balance

        q_environment = environmental_power(absolute_time)

        q_net = (
            q_environment
            + model.internal_powers
            + model.conductive_power(profile)
            - model.radiative_power(profile)
        )

        integrated_energy = np.trapezoid(
            q_net.sum(axis=1),
            self.local_time,
        )

        stored_energy = np.sum(
            model.capacitances
            * (profile[-1] - profile[0])
        )

        incoming_energy = np.trapezoid(
            q_environment.sum(axis=1)
            + model.internal_powers.sum(),
            self.local_time,
        )

        result["energy_residual_J"] = float(
            integrated_energy - stored_energy
        )

        result["relative_energy_error_percent"] = float(
            abs(integrated_energy - stored_energy)
            / max(incoming_energy, 1e-12)
            * 100
        )

        return result, temperature_c
