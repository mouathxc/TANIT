
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import yaml


ROOT = Path(__file__).resolve().parent
COMSOL = ROOT / "comsol"
RESULTS = ROOT / "results" / "level_ab_20orbits"
RESULTS.mkdir(parents=True, exist_ok=True)
with open(ROOT / "config" / "baseline.yaml") as f:
    config = yaml.safe_load(f)

R = float(config["earth"]["radius"])
mu = float(config["earth"]["gravitational_parameter"])
altitude = float(config["orbit"]["altitude"])

period = 2 * np.pi * np.sqrt((R + altitude)**3 / mu)

PERIODIC_TOLERANCE = 0.01  # K


def load_table(filename):
    path = COMSOL / filename

    df = pd.read_csv(
        path,
        comment="%",
        header=None,
        sep=None,
        engine="python"
    )

    df = df.iloc[:, :2].copy()
    df.columns = ["time_s", "temperature_K"]
    df = df.apply(pd.to_numeric, errors="coerce")
    df = df.dropna().sort_values("time_s")
    df = df.drop_duplicates("time_s")

    if len(df) < 2:
        raise ValueError(f"Insufficient data: {filename}")

    return df


def load_model(level):
    avg = load_table(f"level_{level}_20orbits_temperature.csv")
    maximum = load_table(f"level_{level}_20orbits_maximum.csv")
    minimum = load_table(f"level_{level}_20orbits_minimum.csv")

    t = avg["time_s"].to_numpy()

    for table in [maximum, minimum]:
        other_t = table["time_s"].to_numpy()

        if len(t) != len(other_t) or not np.allclose(
            t, other_t, rtol=0, atol=1e-6
        ):
            raise ValueError(
                f"Time grids differ for Level {level.upper()}"
            )

    T_avg = avg["temperature_K"].to_numpy()
    T_max = maximum["temperature_K"].to_numpy()
    T_min = minimum["temperature_K"].to_numpy()

    if np.any(T_max < T_min - 1e-8):
        raise ValueError("Invalid temperature extrema.")

    if np.any(T_avg > T_max + 1e-6) or np.any(
        T_avg < T_min - 1e-6
    ):
        raise ValueError("Average outside temperature extrema.")

    return {
        "time": t,
        "avg": T_avg,
        "max": T_max,
        "min": T_min,
        "spread": T_max - T_min
    }


A = load_model("a")
B = load_model("b")

# Identify the final complete common orbital cycle.
end_time = min(A["time"][-1], B["time"][-1])

n_orbits = int(np.floor(end_time / period + 1e-7))

if n_orbits < 2:
    raise ValueError("At least two complete orbits are required.")

phase = np.linspace(0, 1, 1001)

t_final = (n_orbits - 1 + phase) * period
t_previous = (n_orbits - 2 + phase) * period

if any(
    model["time"][0] > t_previous[0] + 1e-6
    or model["time"][-1] < t_final[-1] - 1e-3
    for model in [A, B]
):
    raise ValueError("Incomplete orbital time coverage.")


def orbital_profile(model, key, time_grid):
    return np.interp(
        time_grid,
        model["time"],
        model[key]
    )


def summarize(model, label):
    avg = orbital_profile(model, "avg", t_final)
    maximum = orbital_profile(model, "max", t_final)
    minimum = orbital_profile(model, "min", t_final)

    previous_avg = orbital_profile(
        model, "avg", t_previous
    )

    # Compare all three temperature profiles.
    periodic_error = max(
        np.max(np.abs(
            orbital_profile(model, key, t_final)
            - orbital_profile(model, key, t_previous)
        ))
        for key in ["avg", "max", "min"]
    )

    return {
        "model": label,
        "compared_orbit": n_orbits,
        "minimum_average_C": np.min(avg) - 273.15,
        "maximum_average_C": np.max(avg) - 273.15,
        "mean_temperature_C": (
            np.trapezoid(avg, t_final) / period - 273.15
        ),
        "average_temperature_swing_K": np.ptp(avg),
        "coldest_point_C": np.min(minimum) - 273.15,
        "hottest_point_C": np.max(maximum) - 273.15,
        "final_orbit_max_spread_K": np.max(maximum - minimum),
        "overall_max_spread_K": np.max(model["spread"]),
        "periodic_error_K": periodic_error,
        "periodic_convergence": (
            periodic_error < PERIODIC_TOLERANCE
        )
    }


summary = pd.DataFrame([
    summarize(A, "Level A"),
    summarize(B, "Level B")
])

summary.to_csv(
    RESULTS / "level_ab_summary.csv",
    index=False
)

print("\nLEVEL A vs LEVEL B")
print("=" * 60)
print(f"Orbital period: {period / 60:.3f} min")
print(f"Final common complete orbit: {n_orbits}")

print(
    summary.set_index("model")
    .T.to_string()
)

# Final orbital profiles
profiles = pd.DataFrame({
    "orbital_phase": phase,
    "orbital_time_min": phase * period / 60
})

for label, model in [("A", A), ("B", B)]:
    for key in ["avg", "max", "min"]:
        profiles[f"T_{label}_{key}_C"] = (
            orbital_profile(model, key, t_final) - 273.15
        )

    profiles[f"spread_{label}_K"] = (
        profiles[f"T_{label}_max_C"]
        - profiles[f"T_{label}_min_C"]
    )

profiles.to_csv(
    RESULTS / "level_ab_orbital_profiles.csv",
    index=False
)


def save_figure(fig, filename):
    fig.tight_layout()
    fig.savefig(RESULTS / filename, dpi=300)


# Figure 1: Full transient temperature histories
fig, ax = plt.subplots(figsize=(12, 5))

for label, model in [("Level A", A), ("Level B", B)]:
    ax.plot(
        model["time"] / 3600,
        model["avg"] - 273.15,
        label=label,
        linewidth=1.3
    )

ax.set_xlabel("Simulation time (h)")
ax.set_ylabel("Volume-average temperature (°C)")
ax.set_title("Transient Thermal Response — Level A vs Level B")
ax.grid(alpha=0.25)
ax.legend()

save_figure(fig, "level_ab_temperature_history.png")


# Figure 2: Final orbital cycle
fig, ax = plt.subplots(figsize=(10, 5))

for label in ["A", "B"]:
    ax.plot(
        phase,
        profiles[f"T_{label}_avg_C"],
        linewidth=2,
        label=f"Level {label}"
    )

ax.set_xlabel("Orbital phase")
ax.set_ylabel("Volume-average temperature (°C)")
ax.set_title("Final Common Complete Orbital Cycle")
ax.grid(alpha=0.25)
ax.legend()

save_figure(fig, "level_ab_final_orbit.png")


# Figure 3: Spatial temperature spread
fig, ax = plt.subplots(figsize=(12, 5))

for label, model in [("Level A", A), ("Level B", B)]:
    ax.plot(
        model["time"] / 3600,
        model["spread"],
        label=label,
        linewidth=1.3
    )

ax.set_xlabel("Simulation time (h)")
ax.set_ylabel("Spatial temperature spread (K)")
ax.set_title("Spatial Temperature Nonuniformity")
ax.grid(alpha=0.25)
ax.legend()

save_figure(fig, "level_ab_spatial_spread.png")


# Figure 4: Level B temperature envelope
fig, ax = plt.subplots(figsize=(10, 5))

ax.fill_between(
    phase,
    profiles["T_B_min_C"],
    profiles["T_B_max_C"],
    alpha=0.25,
    label="Spatial temperature envelope"
)

ax.plot(
    phase,
    profiles["T_B_avg_C"],
    linewidth=2,
    label="Volume-average temperature"
)

ax.set_xlabel("Orbital phase")
ax.set_ylabel("Temperature (°C)")
ax.set_title("Level B — Orbital Temperature Envelope")
ax.grid(alpha=0.25)
ax.legend()

save_figure(fig, "level_b_temperature_envelope.png")

print("\nComparison completed.")
print(f"Results saved in: {RESULTS}")


# Figure 5: Orbit-by-orbit periodic convergence

convergence_records = []

for label, model in [("A", A), ("B", B)]:

    for n in range(2, n_orbits + 1):

        current_time = (n - 1 + phase) * period
        previous_time = (n - 2 + phase) * period

        errors = {}

        for key in ["avg", "max", "min"]:

            current = orbital_profile(
                model, key, current_time
            )

            previous = orbital_profile(
                model, key, previous_time
            )

            errors[key] = np.max(
                np.abs(current - previous)
            )

        maximum_error = max(errors.values())

        convergence_records.append({
            "model": f"Level {label}",
            "orbit": n,
            "average_error_K": errors["avg"],
            "maximum_error_K": errors["max"],
            "minimum_error_K": errors["min"],
            "periodic_error_K": maximum_error,
            "converged": (
                maximum_error < PERIODIC_TOLERANCE
            )
        })


convergence = pd.DataFrame(convergence_records)

convergence.to_csv(
    RESULTS / "level_ab_periodic_convergence.csv",
    index=False
)

fig, ax = plt.subplots(figsize=(10, 6))

for label in ["Level A", "Level B"]:

    subset = convergence[
        convergence["model"] == label
    ]

    ax.semilogy(
        subset["orbit"],
        np.maximum(
            subset["periodic_error_K"], 1e-12
        ),
        marker="o",
        markersize=4,
        linewidth=1.8,
        label=label
    )

ax.axhline(
    PERIODIC_TOLERANCE,
    color="red",
    linestyle="--",
    label="Convergence tolerance (0.01 K)"
)

ax.set_xlabel("Orbit number")
ax.set_ylabel("Periodic convergence error (K)")
ax.set_title("Orbital Thermal Periodic Convergence")
ax.set_xticks(range(2, n_orbits + 1))
ax.grid(True, which="both", alpha=0.25)
ax.legend()

save_figure(
    fig,
    "level_ab_periodic_convergence.png"
)


print("\nPERIODIC CONVERGENCE ANALYSIS")
print("=" * 60)

for label in ["Level A", "Level B"]:

    subset = convergence[
        convergence["model"] == label
    ]

    final_error = subset[
        "periodic_error_K"
    ].iloc[-1]

    # Find the first orbit after which every
    # subsequent orbit remains below tolerance.

    stable_orbit = None

    for i in range(len(subset)):

        if subset["converged"].iloc[i:].all():

            stable_orbit = int(
                subset["orbit"].iloc[i]
            )

            break

    print(f"\n{label}")
    print(f"Final periodic error: {final_error:.8f} K")

    if stable_orbit is not None:

        print("Status: PASS")
        print(
            f"Stable convergence from orbit "
            f"{stable_orbit}"
        )

    else:

        print("Status: NOT CONVERGED")

print("\nExtended comparison completed.")

plt.show()
