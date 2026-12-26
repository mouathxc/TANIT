"""Prepare time-dependent thermal boundary loads for COMSOL."""

from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from src.orbit import CircularOrbit
from src.attitude import FACE_NAMES
from src.environment import face_areas


ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "comsol" / "inputs"

OUTPUT.mkdir(parents=True, exist_ok=True)


# Load baseline configuration

with open(ROOT / "config" / "baseline.yaml") as file:
    config = yaml.safe_load(file)


orbit = CircularOrbit(
    altitude=float(config["orbit"]["altitude"]),
    earth_radius=float(config["earth"]["radius"]),
    mu=float(config["earth"]["gravitational_parameter"]),
    inclination_deg=float(config["orbit"]["inclination_deg"])
)

period = orbit.period


# Spacecraft dimensions and face areas

dimensions = config["spacecraft"]["dimensions"]

x = float(dimensions["x"])
y = float(dimensions["y"])
z = float(dimensions["z"])

areas = face_areas(x, y, z)


# Read environmental loads

loads = pd.read_csv(
    ROOT / "results" / "environmental_loads.csv"
)

source_time = loads["time_s"].to_numpy()

if source_time[-1] < period:
    raise ValueError(
        "Environmental data must cover one full orbit."
    )

mask = source_time < period

orbital_time = np.append(
    source_time[mask],
    period
)


# Match the single-node simulation duration

# Extended simulation for periodic convergence

number_of_orbits = 20

end_time = number_of_orbits * period

# Preserve original environmental sampling points

time = np.concatenate([
    orbital_time[:-1] + k * period
    for k in range(number_of_orbits)
] + [np.array([end_time])])

# Construct orbital phase explicitly to avoid
# floating-point errors at orbital boundaries.

phase = np.concatenate([
    np.tile(
        orbital_time[:-1],
        number_of_orbits
    ),
    np.array([0.0])
])

assert len(time) == len(phase)
assert np.all(np.diff(time) > 0)


face_ids = [
    "px", "nx",
    "py", "ny",
    "pz", "nz"
]

combined = pd.DataFrame({
    "time_s": time
})

total_power = np.zeros(len(time))


# Export one interpolation file per face

for i, face in enumerate(FACE_NAMES):

    power = loads[
        f"total_{face}_W"
    ].to_numpy()

    orbital_power = np.interp(
        orbital_time,
        source_time,
        power
    )

    repeated_power = np.interp(
        phase,
        orbital_time,
        orbital_power
    )

    flux = repeated_power / areas[i]
    # Verify that every orbit receives identical loads.

    samples_per_orbit = len(orbital_time) - 1

    cycles = flux[:-1].reshape(
        number_of_orbits,
        samples_per_orbit
    )

    np.testing.assert_allclose(
        cycles,
        np.broadcast_to(cycles[0], cycles.shape),
        rtol=0,
        atol=1e-10
    )

    np.testing.assert_allclose(
        flux[-1],
        flux[0],
        rtol=0,
        atol=1e-10
    )

    total_power += flux * areas[i]

    combined[f"q_{face_ids[i]}_W_m2"] = flux

    data = np.column_stack([
        time, flux
    ])

    np.savetxt(
        OUTPUT / f"heatflux_{face_ids[i]}.txt",
        data,
        fmt="%.10e",
        delimiter="\t"
    )

    print(
        f"{face:3s} | "
        f"Area = {areas[i]:.4f} m2 | "
        f"Flux range = "
        f"{flux.min():.3f} to "
        f"{flux.max():.3f} W/m2"
    )


# Verify conservation of imported environmental power

reference_power = np.interp(
    phase,
    orbital_time,
    np.interp(
        orbital_time,
        source_time,
        loads["environment_total_W"].to_numpy()
    )
)

maximum_error = np.max(
    np.abs(total_power - reference_power)
)

np.testing.assert_allclose(
    total_power,
    reference_power,
    rtol=1e-10,
    atol=1e-9
)

combined["total_environmental_power_W"] = (
    total_power
)

combined.to_csv(
    OUTPUT / "comsol_boundary_loads.csv",
    index=False
)


# Equivalent homogeneous solid properties

mass = float(config["spacecraft"]["mass"])

volume = x * y * z

density = mass / volume

internal_power = float(
    config["spacecraft"]["internal_power"]
)

volumetric_heat = internal_power / volume


parameters = {
    "orbital_period_s": period,
    "simulation_end_time_s": end_time,
    "number_of_orbits": number_of_orbits,
    "volume_m3": volume,
    "equivalent_density_kg_m3": density,
    "volumetric_heat_source_W_m3": volumetric_heat,
    "maximum_power_mapping_error_W": maximum_error
}

pd.DataFrame([parameters]).to_csv(
    OUTPUT / "comsol_parameters.csv",
    index=False
)


print("\nCOMSOL INPUT PREPARATION")
print("=" * 50)

for name, value in parameters.items():
    print(f"{name}: {value}")

print(f"\nFiles saved to: {OUTPUT}")
