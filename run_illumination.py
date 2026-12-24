"""Simulate orbital eclipse and face illumination."""

from pathlib import Path

import yaml
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from src.orbit import CircularOrbit
from src.solar import (
    sun_direction,
    is_eclipsed,
    eclipse_duration
)
from src.attitude import (
    nadir_attitude,
    solar_incidence,
    FACE_NAMES
)


ROOT = Path(__file__).resolve().parent

with open(ROOT / "config" / "baseline.yaml") as file:
    config = yaml.safe_load(file)


orbit = CircularOrbit(
    altitude=float(config["orbit"]["altitude"]),
    earth_radius=float(config["earth"]["radius"]),
    mu=float(config["earth"]["gravitational_parameter"]),
    inclination_deg=float(config["orbit"]["inclination_deg"])
)

beta = float(config["orbit"]["beta_angle_deg"])

sun = sun_direction(orbit, beta)

time = np.linspace(0, orbit.period, 2000)

positions = orbit.position(time)

eclipse = is_eclipsed(
    positions,
    sun,
    orbit.earth_radius
)

incidence = np.array([
    solar_incidence(
        nadir_attitude(
            position,
            orbit.inclination_deg
        ),
        sun,
        shadow
    )
    for position, shadow in zip(positions, eclipse)
])


duration = eclipse_duration(orbit, beta)

print("=" * 45)
print("ORBITAL ILLUMINATION ANALYSIS")
print("=" * 45)

print(f"Beta angle: {beta:.2f} degrees")
print(f"Orbital period: {orbit.period / 60:.2f} min")
print(f"Eclipse duration: {duration / 60:.2f} min")
print(f"Sunlight duration: {(orbit.period-duration)/60:.2f} min")
print(f"Eclipse fraction: {100*duration/orbit.period:.2f}%")


# Export simulation data

results = ROOT / "results"
results.mkdir(exist_ok=True)

df = pd.DataFrame({
    "time_s": time,
    "eclipse": eclipse
})

for i, face in enumerate(FACE_NAMES):
    df[f"incidence_{face}"] = incidence[:, i]

df.to_csv(
    results / "orbital_illumination.csv",
    index=False
)


# Generate plots

fig, axes = plt.subplots(
    2, 1,
    figsize=(12, 8),
    sharex=True
)

minutes = time / 60

axes[0].fill_between(
    minutes,
    0,
    eclipse.astype(int),
    step="mid",
    color="gray",
    alpha=0.7
)

axes[0].set_ylabel("Eclipse state")
axes[0].set_yticks([0, 1])
axes[0].set_yticklabels(["Sunlight", "Eclipse"])
axes[0].set_title("CubeSat Orbital Illumination")
axes[0].grid(alpha=0.3)

for i, face in enumerate(FACE_NAMES):
    axes[1].plot(
        minutes,
        incidence[:, i],
        label=face
    )

axes[1].set_xlabel("Time [min]")
axes[1].set_ylabel("Solar incidence factor")
axes[1].legend(ncol=3)
axes[1].grid(alpha=0.3)

plt.tight_layout()

plt.savefig(
    results / "orbital_illumination.png",
    dpi=300
)

plt.show()
