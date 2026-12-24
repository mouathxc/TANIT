"""Calculate time-dependent CubeSat environmental loads."""

from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import yaml

from src.orbit import CircularOrbit

from src.solar import (
    sun_direction,
    is_eclipsed
)

from src.attitude import (
    nadir_attitude,
    solar_incidence,
    FACE_NAMES
)

from src.environment import (
    ThermalEnvironment,
    EarthRadiation,
    face_areas,
    direct_solar_power
)


ROOT = Path(__file__).resolve().parent

with open(ROOT / "config" / "baseline.yaml") as file:
    config = yaml.safe_load(file)

with open(ROOT / "config" / "materials.yaml") as file:
    materials = yaml.safe_load(file)


# Initialize orbit

orbit = CircularOrbit(
    altitude=float(config["orbit"]["altitude"]),
    earth_radius=float(config["earth"]["radius"]),
    mu=float(config["earth"]["gravitational_parameter"]),
    inclination_deg=float(config["orbit"]["inclination_deg"])
)

beta = float(config["orbit"]["beta_angle_deg"])

sun = sun_direction(orbit, beta)


# Environmental properties

env = ThermalEnvironment(
    solar_irradiance=float(
        config["environment"]["solar_irradiance"]
    ),
    earth_albedo=float(config["earth"]["albedo"]),
    earth_ir_flux=float(config["earth"]["infrared_flux"])
)


# Surface geometry and optical properties

dimensions = config["spacecraft"]["dimensions"]

areas = face_areas(
    float(dimensions["x"]),
    float(dimensions["y"]),
    float(dimensions["z"])
)

alpha = np.array([
    materials["faces"][face]["absorptivity"]
    for face in FACE_NAMES
], dtype=float)

epsilon = np.array([
    materials["faces"][face]["emissivity"]
    for face in FACE_NAMES
], dtype=float)


# Initialize Earth radiation model

earth = EarthRadiation(
    earth_radius=orbit.earth_radius,
    orbital_radius=orbit.radius
)


# Simulate three orbital periods

n_orbits = 3

time = np.linspace(
    0,
    n_orbits * orbit.period,
    1801
)

positions = orbit.position(time)

eclipse = is_eclipsed(
    positions,
    sun,
    orbit.earth_radius
)


# Initialize absorbed power arrays

q_solar = np.zeros((len(time), 6))
q_albedo = np.zeros_like(q_solar)
q_ir = np.zeros_like(q_solar)


# Constant infrared flux for nadir-pointing orbit

ir_flux = earth.infrared_flux(
    env.earth_ir_flux
)


# Calculate thermal loads

for k, position in enumerate(positions):

    rotation = nadir_attitude(
        position,
        orbit.inclination_deg
    )

    sun_body = rotation.T @ sun

    incidence = solar_incidence(
        rotation,
        sun,
        eclipse[k]
    )

    q_solar[k] = direct_solar_power(
        incidence,
        areas,
        alpha,
        env.solar_irradiance
    )

    reflected_flux = earth.albedo_flux(
        sun_body,
        env.solar_irradiance,
        env.earth_albedo
    )

    q_albedo[k] = (
        alpha * areas * reflected_flux
    )

    q_ir[k] = (
        epsilon * areas * ir_flux
    )


q_total = q_solar + q_albedo + q_ir


# Display engineering results

print("=" * 55)
print("CUBESAT ENVIRONMENTAL THERMAL ANALYSIS")
print("=" * 55)

print(f"Altitude: {orbit.altitude / 1000:.1f} km")
print(f"Beta angle: {beta:.1f} degrees")
print(f"Total surface area: {areas.sum():.4f} m²")

print("\nEARTH VIEW FACTORS")

for face, factor in zip(
    FACE_NAMES,
    earth.view_factors
):
    print(f"{face}: {factor:.5f}")


print("\nMEAN ABSORBED POWER")

for name, power in [
    ("Direct solar", q_solar),
    ("Earth albedo", q_albedo),
    ("Earth infrared", q_ir),
    ("Total environmental", q_total)
]:
    mean_power = (
        np.trapezoid(power.sum(axis=1), time)
        / (time[-1] - time[0])
    )

    print(f"{name}: {mean_power:.3f} W")


# Export results

results = ROOT / "results"
results.mkdir(exist_ok=True)

df = pd.DataFrame({
    "time_s": time,
    "eclipse": eclipse
})

for j, face in enumerate(FACE_NAMES):

    df[f"solar_{face}_W"] = q_solar[:, j]
    df[f"albedo_{face}_W"] = q_albedo[:, j]
    df[f"ir_{face}_W"] = q_ir[:, j]
    df[f"total_{face}_W"] = q_total[:, j]

df["solar_total_W"] = q_solar.sum(axis=1)
df["albedo_total_W"] = q_albedo.sum(axis=1)
df["ir_total_W"] = q_ir.sum(axis=1)
df["environment_total_W"] = q_total.sum(axis=1)

df.to_csv(
    results / "environmental_loads.csv",
    index=False
)


# Plot total absorbed environmental power

hours = time / 3600

fig, ax = plt.subplots(figsize=(12, 6))

ax.plot(
    hours,
    q_solar.sum(axis=1),
    label="Direct solar"
)

ax.plot(
    hours,
    q_albedo.sum(axis=1),
    label="Earth albedo"
)

ax.plot(
    hours,
    q_ir.sum(axis=1),
    label="Earth infrared"
)

ax.plot(
    hours,
    q_total.sum(axis=1),
    label="Total environmental",
    color="black",
    linewidth=2
)

ax.fill_between(
    hours,
    0,
    1,
    where=eclipse,
    transform=ax.get_xaxis_transform(),
    color="gray",
    alpha=0.15,
    label="Eclipse"
)

ax.set_xlabel("Time [h]")
ax.set_ylabel("Absorbed power [W]")
ax.set_title("CubeSat Environmental Thermal Loads")
ax.legend()
ax.grid(alpha=0.3)

fig.tight_layout()

fig.savefig(
    results / "environmental_power.png",
    dpi=300
)


# Plot individual face heat loads

fig2, axes = plt.subplots(
    3, 2,
    figsize=(13, 10),
    sharex=True
)

for j, ax in enumerate(axes.flat):

    ax.plot(
        hours, q_solar[:, j],
        label="Solar"
    )

    ax.plot(
        hours, q_albedo[:, j],
        label="Albedo"
    )

    ax.plot(
        hours, q_ir[:, j],
        label="Earth IR"
    )

    ax.plot(
        hours, q_total[:, j],
        label="Total",
        color="black",
        linewidth=1.5
    )

    ax.set_title(f"Face {FACE_NAMES[j]}")
    ax.set_ylabel("Power [W]")
    ax.set_xlabel("Time [h]")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8)

fig2.suptitle(
    "Environmental Loads on Individual CubeSat Faces"
)

fig2.tight_layout()

fig2.savefig(
    results / "face_thermal_loads.png",
    dpi=300
)

plt.show()
