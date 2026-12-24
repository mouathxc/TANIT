"""Run the 10-node CubeSat thermal simulation."""

from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import yaml

from src.orbit import CircularOrbit
from src.attitude import FACE_NAMES
from src.environment import face_areas

from src.thermal_network import (
    MultiNodeThermalModel,
    build_conductance_matrix
)


ROOT = Path(__file__).resolve().parent
RESULTS = ROOT / "results"

RESULTS.mkdir(exist_ok=True)


def load_yaml(filename):

    with open(ROOT / "config" / filename) as file:
        return yaml.safe_load(file)


config = load_yaml("baseline.yaml")
materials = load_yaml("materials.yaml")
network = load_yaml("thermal_network.yaml")


# Initialize orbital model

orbit = CircularOrbit(
    altitude=float(config["orbit"]["altitude"]),
    earth_radius=float(config["earth"]["radius"]),
    mu=float(config["earth"]["gravitational_parameter"]),
    inclination_deg=float(config["orbit"]["inclination_deg"])
)

period = orbit.period


# Initialize thermal nodes

nodes = network["nodes"]
names = list(nodes.keys())

n = len(names)

index = {
    name: i
    for i, name in enumerate(names)
}

masses = np.array([
    nodes[name]["mass"]
    for name in names
], dtype=float)

specific_heats = np.array([
    nodes[name]["specific_heat"]
    for name in names
], dtype=float)

internal_powers = np.array([
    nodes[name]["internal_power"]
    for name in names
], dtype=float)


# Assign external areas and emissivities

dimensions = config["spacecraft"]["dimensions"]

external_areas = face_areas(
    float(dimensions["x"]),
    float(dimensions["y"]),
    float(dimensions["z"])
)

areas = np.zeros(n)
emissivities = np.zeros(n)

for j, face in enumerate(FACE_NAMES):

    i = index[face]

    areas[i] = external_areas[j]

    emissivities[i] = float(
        materials["faces"][face]["emissivity"]
    )


# Construct conductance matrix

conductance = build_conductance_matrix(
    names,
    network["connections"]
)


model = MultiNodeThermalModel(
    names=names,
    masses=masses,
    specific_heats=specific_heats,
    areas=areas,
    emissivities=emissivities,
    internal_powers=internal_powers,
    conductance=conductance,
    sigma=float(
        config["environment"]["stefan_boltzmann"]
    ),
    space_temperature=float(
        config["environment"]["space_temperature"]
    )
)


# Check consistency with baseline configuration

if not np.isclose(
    model.total_mass,
    float(config["spacecraft"]["mass"])
):
    raise ValueError("Spacecraft mass mismatch.")

if not np.isclose(
    internal_powers.sum(),
    float(config["spacecraft"]["internal_power"])
):
    raise ValueError("Internal power mismatch.")


# Load environmental heat loads

load_file = RESULTS / "environmental_loads.csv"

if not load_file.exists():
    raise FileNotFoundError(
        "Run run_environment.py first."
    )

loads = pd.read_csv(load_file)

source_time = loads["time_s"].to_numpy()

if source_time[-1] < period:
    raise ValueError(
        "Environmental data must cover one orbit."
    )

mask = source_time < period

orbital_time = np.append(
    source_time[mask],
    period
)

orbital_power = np.zeros(
    (len(orbital_time), n)
)

for face in FACE_NAMES:

    source_power = loads[
        f"total_{face}_W"
    ].to_numpy()

    orbital_power[:, index[face]] = np.interp(
        orbital_time,
        source_time,
        source_power
    )


def environmental_power(t):
    """Periodic environmental heating for every node."""

    phase = np.asarray(t) % period

    return np.stack([
        np.interp(
            phase,
            orbital_time,
            orbital_power[:, i]
        )
        for i in range(n)
    ], axis=-1)


# Simulation parameters

simulation = config["simulation"]

dt = float(simulation["time_step"])

minimum_orbits = int(
    simulation["number_of_orbits"]
)

maximum_orbits = int(
    simulation["maximum_orbits"]
)

tolerance = float(
    simulation["periodic_tolerance"]
)

rtol = float(
    simulation["relative_tolerance"]
)

atol = float(
    simulation["absolute_tolerance"]
)

initial_temperature = float(
    config["spacecraft"]["initial_temperature"]
)

local_time = np.linspace(
    0,
    period,
    int(np.ceil(period / dt)) + 1
)


# Initialize transient solution

current_temperature = np.full(
    n, initial_temperature
)

all_time = []
all_temperature = []

convergence_history = []

previous_profile = None
converged = False


print("=" * 60)
print("MULTI-NODE CUBESAT THERMAL SIMULATION")
print("=" * 60)

print(f"Thermal nodes: {n}")
print(f"Total mass: {model.total_mass:.3f} kg")

print(
    f"Total thermal capacitance: "
    f"{model.total_capacitance:.2f} J/K"
)

print(
    f"Total internal power: "
    f"{internal_powers.sum():.2f} W"
)

print("\nPERIODIC CONVERGENCE")


# Integrate successive orbital periods

for k in range(maximum_orbits):

    absolute_time = (
        local_time + k * period
    )

    profile = model.solve(
        time=absolute_time,
        initial_temperature=current_temperature,
        environmental_power=environmental_power,
        rtol=rtol,
        atol=atol,
        max_step=dt
    )

    current_temperature = profile[-1].copy()

    start = 0 if k == 0 else 1

    all_time.append(
        absolute_time[start:]
    )

    all_temperature.append(
        profile[start:]
    )

    if previous_profile is not None:

        error = np.max(
            np.abs(
                profile - previous_profile
            )
        )

        convergence_history.append({
            "orbit": k + 1,
            "periodic_error_K": error
        })

        print(
            f"Orbit {k + 1:3d}: "
            f"periodic error = {error:.6f} K"
        )

        if (
            k + 1 >= minimum_orbits
            and error < tolerance
        ):

            converged = True
            break

    previous_profile = profile.copy()


time = np.concatenate(all_time)

temperature = np.concatenate(
    all_temperature,
    axis=0
)

temperature_c = temperature - 273.15

final_temperature = profile

final_temperature_c = (
    final_temperature - 273.15
)

number_of_orbits = k + 1


# Energy balance

q_environment = environmental_power(time)

q_conduction = model.conductive_power(
    temperature
)

q_radiation = model.radiative_power(
    temperature
)

q_net = (
    q_environment
    + internal_powers
    + q_conduction
    - q_radiation
)

integrated_energy = np.trapezoid(
    q_net,
    time,
    axis=0
)

stored_energy = (
    model.capacitances
    * (
        temperature[-1]
        - temperature[0]
    )
)

node_residual = (
    integrated_energy - stored_energy
)

energy_residual = node_residual.sum()

energy_input = np.trapezoid(
    q_environment.sum(axis=1)
    + internal_powers.sum(),
    time
)

relative_energy_error = (
    abs(energy_residual)
    / max(energy_input, 1e-12)
    * 100
)


# Final orbital temperature statistics

mean_temperature = (
    np.trapezoid(
        final_temperature_c,
        local_time,
        axis=0
    ) / period
)

summary_rows = []

limits = network["temperature_limits"]


print("\nFINAL ORBIT TEMPERATURES")
print("-" * 65)

print(
    f"{'Node':15s}"
    f"{'Min [C]':>12s}"
    f"{'Max [C]':>12s}"
    f"{'Mean [C]':>12s}"
    f"{'Status':>14s}"
)


for i, name in enumerate(names):

    t_min = final_temperature_c[:, i].min()
    t_max = final_temperature_c[:, i].max()

    status = "Not assessed"

    if name in limits:

        lower = limits[name]["minimum"]
        upper = limits[name]["maximum"]

        if not converged:
            status = "Unconverged"

        elif t_min < lower or t_max > upper:
            status = "Outside limits"

        else:
            status = "Within limits"

    summary_rows.append({
        "node": name,
        "minimum_C": t_min,
        "maximum_C": t_max,
        "mean_C": mean_temperature[i],
        "temperature_swing_K": t_max - t_min,
        "energy_residual_J": node_residual[i],
        "status": status
    })

    print(
        f"{name:15s}"
        f"{t_min:12.3f}"
        f"{t_max:12.3f}"
        f"{mean_temperature[i]:12.3f}"
        f"{status:>14s}"
    )


print("\nENERGY BALANCE")

print(f"Simulated orbits: {number_of_orbits}")
print(f"Periodic convergence: {converged}")

print(
    f"Total energy residual: "
    f"{energy_residual:.4f} J"
)

print(
    f"Relative energy error: "
    f"{relative_energy_error:.6f}%"
)

print(
    f"Maximum node energy residual: "
    f"{np.max(np.abs(node_residual)):.4f} J"
)

print(
    f"Maximum conduction imbalance: "
    f"{np.max(np.abs(q_conduction.sum(axis=1))):.3e} W"
)


# Export results

df = pd.DataFrame({
    "time_s": time,
    "orbit": time / period
})

for i, name in enumerate(names):

    df[f"T_{name}_K"] = temperature[:, i]
    df[f"T_{name}_C"] = temperature_c[:, i]

    df[f"Qenv_{name}_W"] = q_environment[:, i]
    df[f"Qcond_{name}_W"] = q_conduction[:, i]
    df[f"Qrad_{name}_W"] = q_radiation[:, i]
    df[f"Qnet_{name}_W"] = q_net[:, i]


# Capacitance-weighted spacecraft temperature

weighted_temperature = (
    temperature @ model.capacitances
    / model.total_capacitance
)

df["weighted_temperature_C"] = (
    weighted_temperature - 273.15
)

df.to_csv(
    RESULTS / "multinode_temperature.csv",
    index=False
)

summary = pd.DataFrame(summary_rows)

summary.to_csv(
    RESULTS / "multinode_summary.csv",
    index=False
)

pd.DataFrame(
    convergence_history
).to_csv(
    RESULTS / "multinode_convergence.csv",
    index=False
)

pd.DataFrame([{
    "simulated_orbits": number_of_orbits,
    "periodic_convergence": converged,
    "energy_residual_J": energy_residual,
    "relative_energy_error_percent": relative_energy_error
}]).to_csv(
    RESULTS / "multinode_verification.csv",
    index=False
)


# Plot 1: External panel temperatures

fig, ax = plt.subplots(figsize=(12, 6))

for face in FACE_NAMES:

    ax.plot(
        local_time / 60,
        final_temperature_c[:, index[face]],
        label=face
    )

ax.set_xlabel("Orbital time [min]")
ax.set_ylabel("Temperature [C]")
ax.set_title("External Panel Thermal Cycles")
ax.legend(ncol=3)
ax.grid(alpha=0.3)

fig.tight_layout()

fig.savefig(
    RESULTS / "multinode_panels.png",
    dpi=300
)


# Plot 2: Internal component temperatures

fig2, axes = plt.subplots(
    3, 1,
    figsize=(12, 10),
    sharex=True
)

for ax, name in zip(
    axes,
    ["battery", "electronics", "payload"]
):

    ax.plot(
        local_time / 60,
        final_temperature_c[:, index[name]],
        label=name.capitalize()
    )

    lower = limits[name]["minimum"]
    upper = limits[name]["maximum"]

    ax.axhspan(
        lower,
        upper,
        color="green",
        alpha=0.08,
        label="Assumed operating range"
    )

    ax.axhline(
        lower,
        color="gray",
        linestyle="--"
    )

    ax.axhline(
        upper,
        color="gray",
        linestyle="--"
    )

    ax.set_ylabel("Temperature [C]")
    ax.set_title(name.capitalize())
    ax.grid(alpha=0.3)
    ax.legend()

axes[-1].set_xlabel("Orbital time [min]")

fig2.tight_layout()

fig2.savefig(
    RESULTS / "multinode_components.png",
    dpi=300
)


# Plot 3: Temperature envelope

fig3, ax3 = plt.subplots(figsize=(12, 6))

ax3.fill_between(
    time / 3600,
    temperature_c.min(axis=1),
    temperature_c.max(axis=1),
    alpha=0.2,
    label="Node temperature envelope"
)

ax3.plot(
    time / 3600,
    weighted_temperature - 273.15,
    color="black",
    label="Capacitance-weighted temperature"
)

ax3.set_xlabel("Time [h]")
ax3.set_ylabel("Temperature [C]")
ax3.set_title("Spacecraft Temperature Envelope")
ax3.legend()
ax3.grid(alpha=0.3)

fig3.tight_layout()

fig3.savefig(
    RESULTS / "multinode_envelope.png",
    dpi=300
)


# Plot 4: Conductance matrix

fig4, ax4 = plt.subplots(figsize=(9, 8))

image = ax4.imshow(
    conductance,
    cmap="viridis"
)

ax4.set_xticks(range(n))
ax4.set_yticks(range(n))

ax4.set_xticklabels(
    names,
    rotation=45,
    ha="right"
)

ax4.set_yticklabels(names)

fig4.colorbar(
    image,
    ax=ax4,
    label="Conductance [W/K]"
)

ax4.set_title("Thermal Conductance Matrix")

fig4.tight_layout()

fig4.savefig(
    RESULTS / "thermal_conductance_matrix.png",
    dpi=300
)


# Plot 5: Periodic convergence

if convergence_history:

    convergence = pd.DataFrame(
        convergence_history
    )

    fig5, ax5 = plt.subplots(figsize=(10, 5))

    ax5.semilogy(
        convergence["orbit"],
        np.maximum(
            convergence["periodic_error_K"],
            1e-15
        ),
        marker="o"
    )

    ax5.axhline(
        tolerance,
        color="red",
        linestyle="--",
        label="Tolerance"
    )

    ax5.set_xlabel("Orbit number")
    ax5.set_ylabel("Periodic error [K]")
    ax5.set_title("Multi-node Periodic Convergence")
    ax5.grid(alpha=0.3)
    ax5.legend()

    fig5.tight_layout()

    fig5.savefig(
        RESULTS / "multinode_convergence.png",
        dpi=300
    )


plt.show()
