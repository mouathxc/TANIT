"""Run the single-node CubeSat thermal simulation."""

from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import yaml

from src.orbit import CircularOrbit
from src.attitude import FACE_NAMES
from src.environment import face_areas
from src.thermal import SingleNodeThermalModel


ROOT = Path(__file__).resolve().parent
RESULTS = ROOT / "results"

RESULTS.mkdir(exist_ok=True)


# Load configuration

with open(ROOT / "config" / "baseline.yaml") as file:
    config = yaml.safe_load(file)

with open(ROOT / "config" / "materials.yaml") as file:
    materials = yaml.safe_load(file)


# Initialize orbital model

orbit = CircularOrbit(
    altitude=float(config["orbit"]["altitude"]),
    earth_radius=float(config["earth"]["radius"]),
    mu=float(config["earth"]["gravitational_parameter"]),
    inclination_deg=float(config["orbit"]["inclination_deg"])
)

period = orbit.period


# Load spacecraft properties

spacecraft = config["spacecraft"]
simulation = config["simulation"]

dimensions = spacecraft["dimensions"]

areas = face_areas(
    float(dimensions["x"]),
    float(dimensions["y"]),
    float(dimensions["z"])
)

epsilon = np.array([
    materials["faces"][face]["emissivity"]
    for face in FACE_NAMES
], dtype=float)


# Initialize thermal model

model = SingleNodeThermalModel(
    mass=float(spacecraft["mass"]),
    specific_heat=float(
        materials["bulk"]["specific_heat"]
    ),
    areas=areas,
    emissivities=epsilon,
    internal_power=float(
        spacecraft["internal_power"]
    ),
    sigma=float(
        config["environment"]["stefan_boltzmann"]
    ),
    space_temperature=float(
        config["environment"]["space_temperature"]
    )
)


# Load environmental power from Step 4

load_file = RESULTS / "environmental_loads.csv"

if not load_file.exists():
    raise FileNotFoundError(
        "Run run_environment.py before run_thermal.py."
    )

loads = pd.read_csv(load_file)

source_time = loads["time_s"].to_numpy()
source_power = loads[
    "environment_total_W"
].to_numpy()

if source_time[-1] < period:
    raise ValueError(
        "Environmental data must cover one full orbit."
    )


# Extract one complete orbital period

mask = source_time < period

orbital_time = np.append(
    source_time[mask],
    period
)

orbital_power = np.append(
    source_power[mask],
    np.interp(
        period,
        source_time,
        source_power
    )
)


# Periodic environmental power function

def environmental_power(t):

    phase = np.asarray(t) % period

    return np.interp(
        phase,
        orbital_time,
        orbital_power
    )


# Simulation parameters

dt = float(simulation["time_step"])

minimum_orbits = int(
    simulation["number_of_orbits"]
)

maximum_orbits = int(
    simulation["maximum_orbits"]
)

periodic_tolerance = float(
    simulation["periodic_tolerance"]
)

rtol = float(
    simulation["relative_tolerance"]
)

atol = float(
    simulation["absolute_tolerance"]
)

initial_temperature = float(
    spacecraft["initial_temperature"]
)

steps_per_orbit = int(
    np.ceil(period / dt)
)

local_time = np.linspace(
    0,
    period,
    steps_per_orbit + 1
)


# Solve one orbit at a time

all_time = []
all_temperature = []
convergence_history = []

previous_profile = None
current_temperature = initial_temperature
converged = False


print("=" * 60)
print("SINGLE-NODE CUBESAT THERMAL SIMULATION")
print("=" * 60)

print(
    f"Thermal capacitance: "
    f"{model.thermal_capacitance:.2f} J/K"
)

print(
    f"Effective radiating area: "
    f"{model.effective_radiating_area:.5f} m²"
)

print(
    f"Initial temperature: "
    f"{initial_temperature - 273.15:.2f} °C"
)

print("\nPERIODIC CONVERGENCE")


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

    current_temperature = profile[-1]

    # Avoid duplicate timestamps between orbits

    start = 0 if k == 0 else 1

    all_time.extend(
        absolute_time[start:]
    )

    all_temperature.extend(
        profile[start:]
    )

    if previous_profile is not None:

        error = np.max(
            np.abs(profile - previous_profile)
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
            and error < periodic_tolerance
        ):

            converged = True
            break

    previous_profile = profile.copy()


number_of_orbits = k + 1

time = np.asarray(all_time)
temperature = np.asarray(all_temperature)

temperature_c = temperature - 273.15


# Final orbit results

final_temperature = profile
final_temperature_c = profile - 273.15

mean_temperature = (
    np.trapezoid(
        final_temperature,
        local_time
    ) / period
)

temperature_swing = (
    final_temperature.max()
    - final_temperature.min()
)


# Energy balance verification

q_environment = environmental_power(time)

q_internal = np.full(
    len(time),
    model.internal_power
)

q_radiation = model.radiative_power(
    temperature
)

q_net = (
    q_environment
    + q_internal
    - q_radiation
)

energy_integrated = np.trapezoid(
    q_net, time
)

energy_stored = (
    model.thermal_capacitance
    * (
        temperature[-1]
        - temperature[0]
    )
)

energy_residual = (
    energy_integrated - energy_stored
)

energy_throughput = np.trapezoid(
    q_environment + q_internal,
    time
)

relative_energy_error = (
    abs(energy_residual)
    / max(energy_throughput, 1e-12)
    * 100
)


# Print thermal results

print("\nTHERMAL RESULTS")

print(f"Simulated orbits: {number_of_orbits}")

print(f"Periodic convergence: {converged}")

print(
    f"Final orbit minimum: "
    f"{final_temperature_c.min():.3f} °C"
)

print(
    f"Final orbit maximum: "
    f"{final_temperature_c.max():.3f} °C"
)

print(
    f"Final orbit mean: "
    f"{mean_temperature - 273.15:.3f} °C"
)

print(
    f"Orbital temperature swing: "
    f"{temperature_swing:.3f} K"
)

print(
    f"Overall minimum: "
    f"{temperature_c.min():.3f} °C"
)

print(
    f"Overall maximum: "
    f"{temperature_c.max():.3f} °C"
)

print("\nENERGY BALANCE")

print(
    f"Stored thermal energy change: "
    f"{energy_stored:.3f} J"
)

print(
    f"Integrated net energy: "
    f"{energy_integrated:.3f} J"
)

print(
    f"Energy residual: "
    f"{energy_residual:.3f} J"
)

print(
    f"Relative energy error: "
    f"{relative_energy_error:.6f}%"
)

if not converged:
    print(
        "WARNING: Periodic convergence was not reached."
    )


# Export transient results

df = pd.DataFrame({
    "time_s": time,
    "orbit": time / period,
    "temperature_K": temperature,
    "temperature_C": temperature_c,
    "environmental_power_W": q_environment,
    "internal_power_W": q_internal,
    "radiated_power_W": q_radiation,
    "net_power_W": q_net
})

df.to_csv(
    RESULTS / "single_node_temperature.csv",
    index=False
)

pd.DataFrame(
    convergence_history
).to_csv(
    RESULTS / "thermal_convergence.csv",
    index=False
)

summary = {
    "simulated_orbits": number_of_orbits,
    "periodic_convergence": converged,
    "minimum_temperature_C": final_temperature_c.min(),
    "maximum_temperature_C": final_temperature_c.max(),
    "mean_temperature_C": mean_temperature - 273.15,
    "temperature_swing_K": temperature_swing,
    "energy_residual_J": energy_residual,
    "relative_energy_error_percent": relative_energy_error
}

pd.DataFrame([summary]).to_csv(
    RESULTS / "thermal_summary.csv",
    index=False
)


# Plot 1: Complete temperature history

fig, ax = plt.subplots(figsize=(12, 6))

ax.plot(
    time / 3600,
    temperature_c,
    color="tab:red",
    linewidth=1.8,
    label="CubeSat temperature"
)

ax.axhline(
    initial_temperature - 273.15,
    color="gray",
    linestyle="--",
    label="Initial temperature"
)

ax.set_xlabel("Time [h]")
ax.set_ylabel("Temperature [°C]")
ax.set_title("CubeSat Transient Thermal Response")
ax.grid(alpha=0.3)
ax.legend()

fig.tight_layout()

fig.savefig(
    RESULTS / "single_node_temperature.png",
    dpi=300
)


# Plot 2: Final orbital temperature cycle

fig2, ax2 = plt.subplots(figsize=(12, 6))

ax2.plot(
    local_time / 60,
    final_temperature_c,
    color="tab:red",
    linewidth=2
)

ax2.axhline(
    mean_temperature - 273.15,
    color="gray",
    linestyle="--",
    label="Orbital mean"
)

# Recover eclipse state for the final orbit

from src.solar import sun_direction, is_eclipsed

sun = sun_direction(
    orbit,
    float(config["orbit"]["beta_angle_deg"])
)

shadow = is_eclipsed(
    orbit.position(local_time),
    sun,
    orbit.earth_radius
)

ax2.fill_between(
    local_time / 60,
    0,
    1,
    where=shadow,
    transform=ax2.get_xaxis_transform(),
    color="gray",
    alpha=0.2,
    label="Eclipse"
)

ax2.set_xlabel("Orbital time [min]")
ax2.set_ylabel("Temperature [°C]")
ax2.set_title("Final Orbital Thermal Cycle")
ax2.legend()
ax2.grid(alpha=0.3)

fig2.tight_layout()

fig2.savefig(
    RESULTS / "final_orbit_temperature.png",
    dpi=300
)


# Plot 3: Thermal power balance

fig3, ax3 = plt.subplots(figsize=(12, 6))

ax3.plot(
    local_time / 60,
    environmental_power(local_time)
    + model.internal_power,
    label="Total incoming power"
)

ax3.plot(
    local_time / 60,
    model.radiative_power(final_temperature),
    label="Radiative cooling"
)

ax3.plot(
    local_time / 60,
    environmental_power(local_time)
    + model.internal_power
    - model.radiative_power(final_temperature),
    linestyle="--",
    label="Net thermal power"
)

ax3.axhline(0, color="gray", linewidth=0.8)

ax3.set_xlabel("Orbital time [min]")
ax3.set_ylabel("Power [W]")
ax3.set_title("Final Orbit Thermal Power Balance")
ax3.grid(alpha=0.3)
ax3.legend()

fig3.tight_layout()

fig3.savefig(
    RESULTS / "thermal_power_balance.png",
    dpi=300
)


# Plot 4: Periodic convergence

if convergence_history:

    convergence = pd.DataFrame(
        convergence_history
    )

    fig4, ax4 = plt.subplots(figsize=(10, 5))

    ax4.semilogy(
        convergence["orbit"],
        np.maximum(
            convergence["periodic_error_K"],
            1e-15
        ),
        marker="o"
    )

    ax4.axhline(
        periodic_tolerance,
        color="tab:red",
        linestyle="--",
        label="Convergence tolerance"
    )

    ax4.set_xlabel("Orbit number")
    ax4.set_ylabel("Periodic error [K]")
    ax4.set_title("Orbital Thermal Convergence")
    ax4.grid(alpha=0.3)
    ax4.legend()

    fig4.tight_layout()

    fig4.savefig(
        RESULTS / "thermal_convergence.png",
        dpi=300
    )


plt.show()
