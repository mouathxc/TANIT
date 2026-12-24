"""Main CubeSat simulation script."""

from pathlib import Path

import yaml
import numpy as np
import matplotlib.pyplot as plt

from src.orbit import CircularOrbit


# Load configuration
ROOT = Path(__file__).resolve().parent

with open(ROOT / "config" / "baseline.yaml") as file:
    config = yaml.safe_load(file)


# Initialize orbit
orbit = CircularOrbit(
    altitude=config["orbit"]["altitude"],
    earth_radius=config["earth"]["radius"],
    mu=config["earth"]["gravitational_parameter"],
    inclination_deg=config["orbit"]["inclination_deg"],
)


# Display orbital characteristics
print("=" * 45)
print("CUBESAT ORBITAL ANALYSIS")
print("=" * 45)

print(f"Altitude: {orbit.altitude / 1000:.2f} km")
print(f"Orbital radius: {orbit.radius / 1000:.2f} km")
print(f"Orbital velocity: {orbit.velocity / 1000:.3f} km/s")
print(f"Orbital period: {orbit.period / 60:.2f} min")
print(f"Angular velocity: {orbit.angular_velocity:.6f} rad/s")
print(f"Orbits per day: {86400 / orbit.period:.2f}")


# Generate trajectory for one complete orbit
time = np.linspace(0, orbit.period, 1000)

position = orbit.position(time) / 1000


# Create 3D figure
fig = plt.figure(figsize=(10, 8))
ax = fig.add_subplot(111, projection="3d")


# Generate Earth sphere
u = np.linspace(0, 2 * np.pi, 60)
v = np.linspace(0, np.pi, 40)

radius = orbit.earth_radius / 1000

earth_x = radius * np.outer(np.cos(u), np.sin(v))
earth_y = radius * np.outer(np.sin(u), np.sin(v))
earth_z = radius * np.outer(np.ones_like(u), np.cos(v))

ax.plot_surface(
    earth_x, earth_y, earth_z,
    color="royalblue",
    alpha=0.65
)


# Plot spacecraft trajectory
ax.plot(
    position[:, 0],
    position[:, 1],
    position[:, 2],
    color="orange",
    linewidth=2,
    label="CubeSat orbit"
)

ax.scatter(*position[0], color="red", label="Initial position")

ax.set_xlabel("X [km]")
ax.set_ylabel("Y [km]")
ax.set_zlabel("Z [km]")
ax.set_title("3U CubeSat - Circular Low Earth Orbit")
ax.set_box_aspect([1, 1, 1])
ax.legend()

plt.tight_layout()


# Save figure
results = ROOT / "results"
results.mkdir(exist_ok=True)

plt.savefig(results / "orbit_3d.png", dpi=300)
plt.show()
