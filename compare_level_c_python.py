
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt


ROOT = Path(__file__).resolve().parent
RESULTS = ROOT / "results"
COMSOL = ROOT / "comsol"

OUTPUT = RESULTS / "level_c_comparison"
OUTPUT.mkdir(parents=True, exist_ok=True)

PERIOD = 5668.1443690612
TIME_TOL = 1e-6

COMPONENTS = {
    "battery": (0.0, 45.0),
    "electronics": (-20.0, 70.0),
    "payload": (-10.0, 50.0),
}

phase = np.linspace(0, 1, 2001)


# --------------------------------------------------
# 1. Load and validate data
# --------------------------------------------------

python_df = pd.read_csv(
    RESULTS / "multinode_temperature.csv"
)

python_time = python_df["time_s"].to_numpy()


def validate_time(t):
    if len(t) < 2:
        raise ValueError("Insufficient time samples.")

    if not np.all(np.isfinite(t)):
        raise ValueError("Nonfinite time values.")

    if not np.all(np.diff(t) > 0):
        raise ValueError("Time grid is not increasing.")


validate_time(python_time)


def load_comsol(component, metric):

    path = COMSOL / (
        f"level_c_{component}_{metric}.csv"
    )

    df = pd.read_csv(
        path,
        comment="%",
        header=None,
        names=["time_s", "temperature_K"],
    )

    df = df.apply(pd.to_numeric, errors="raise")

    t = df["time_s"].to_numpy()
    T = df["temperature_K"].to_numpy()

    validate_time(t)

    if not np.all(np.isfinite(T)) or np.any(T <= 0):
        raise ValueError(f"Invalid temperatures: {path}")

    return t, T - 273.15


comsol_data = {
    component: {
        metric: load_comsol(component, metric)
        for metric in ("average", "minimum", "maximum")
    }
    for component in COMPONENTS
}

python_orbits = int(
    np.floor((python_time[-1] + TIME_TOL) / PERIOD)
)

comsol_orbits = min(
    int(np.floor((t[-1] + TIME_TOL) / PERIOD))
    for component in comsol_data.values()
    for t, T in component.values()
)

common_orbit = min(python_orbits, comsol_orbits)

if common_orbit < 1:
    raise ValueError("No common complete orbit.")

print("\nMODEL COMPARISON")
print("-" * 60)
print(f"Python complete orbits: {python_orbits}")
print(f"COMSOL complete orbits: {comsol_orbits}")
print(f"Common comparison orbit: {common_orbit}")


# --------------------------------------------------
# 2. Phase-aligned interpolation
# --------------------------------------------------

def orbital_profile(t, T, orbit):

    target_time = (orbit - 1 + phase) * PERIOD

    if target_time[0] < t[0] - TIME_TOL:
        raise ValueError("Orbit starts outside dataset.")

    if target_time[-1] > t[-1] + TIME_TOL:
        raise ValueError("Orbit ends outside dataset.")

    if not np.all(np.isfinite(T)):
        raise ValueError("Nonfinite temperature values.")

    return np.interp(target_time, t, T)


# --------------------------------------------------
# 3. Compare temperature profiles
# --------------------------------------------------

def compare_models(
    python_orbit,
    comsol_orbit,
    comparison_name,
):

    rows = []

    profiles = pd.DataFrame({
        "orbital_phase": phase,
        "time_in_orbit_min": phase * PERIOD / 60,
    })

    for component, (lower, upper) in COMPONENTS.items():

        python_T = python_df[
            f"T_{component}_C"
        ].to_numpy()

        py = orbital_profile(
            python_time,
            python_T,
            python_orbit,
        )

        co = {}

        for metric in ("average", "minimum", "maximum"):

            t, T = comsol_data[component][metric]

            co[metric] = orbital_profile(
                t, T, comsol_orbit
            )

        if np.any(co["minimum"] > co["average"] + 1e-6):
            raise ValueError("Invalid COMSOL minimum.")

        if np.any(co["average"] > co["maximum"] + 1e-6):
            raise ValueError("Invalid COMSOL maximum.")

        avg = co["average"]

        error = avg - py

        rmse = np.sqrt(
            np.trapezoid(error**2, phase)
        )

        mae = np.trapezoid(
            np.abs(error), phase
        )

        bias = np.trapezoid(error, phase)

        max_error = np.max(np.abs(error))

        python_mean = np.trapezoid(py, phase)
        comsol_mean = np.trapezoid(avg, phase)

        python_swing = np.ptp(py)
        comsol_swing = np.ptp(avg)

        python_pass = (
            np.min(py) >= lower
            and np.max(py) <= upper
        )

        comsol_pass = (
            np.min(co["minimum"]) >= lower
            and np.max(co["maximum"]) <= upper
        )

        rows.append({
            "component": component,
            "python_orbit": python_orbit,
            "comsol_orbit": comsol_orbit,
            "python_mean_C": python_mean,
            "comsol_mean_C": comsol_mean,
            "mean_bias_K": bias,
            "rmse_K": rmse,
            "mae_K": mae,
            "maximum_absolute_error_K": max_error,
            "python_minimum_C": np.min(py),
            "python_maximum_C": np.max(py),
            "comsol_minimum_average_C": np.min(avg),
            "comsol_maximum_average_C": np.max(avg),
            "comsol_coldest_point_C": np.min(co["minimum"]),
            "comsol_hottest_point_C": np.max(co["maximum"]),
            "python_swing_K": python_swing,
            "comsol_swing_K": comsol_swing,
            "swing_difference_K": comsol_swing - python_swing,
            "python_thermal_pass": python_pass,
            "comsol_thermal_pass": comsol_pass,
            "thermal_status_agreement": python_pass == comsol_pass,
        })

        profiles[f"python_{component}_C"] = py

        for metric in co:
            profiles[f"comsol_{component}_{metric}_C"] = co[metric]

        profiles[f"{component}_difference_K"] = error

        # Component comparison plot

        fig, ax = plt.subplots(figsize=(10, 5))

        x = phase * PERIOD / 60

        ax.fill_between(
            x,
            co["minimum"],
            co["maximum"],
            alpha=0.18,
            label="COMSOL spatial envelope",
        )

        ax.plot(
            x, avg,
            linewidth=2,
            label=f"COMSOL orbit {comsol_orbit}",
        )

        ax.plot(
            x, py,
            linestyle="--",
            linewidth=2,
            label=f"Python orbit {python_orbit}",
        )

        ax.axhline(
            lower,
            linestyle=":",
            color="tab:blue",
            label="Lower operating limit",
        )

        ax.axhline(
            upper,
            linestyle=":",
            color="tab:red",
            label="Upper operating limit",
        )

        ax.set_xlabel("Time within orbit (min)")
        ax.set_ylabel("Temperature (°C)")

        ax.set_title(
            f"{component.capitalize()} — Python vs COMSOL"
        )

        ax.legend()
        ax.grid(alpha=0.25)

        fig.tight_layout()

        fig.savefig(
            OUTPUT / f"{comparison_name}_{component}.png",
            dpi=300,
        )

        plt.close(fig)

    summary = pd.DataFrame(rows)

    summary.to_csv(
        OUTPUT / f"{comparison_name}_summary.csv",
        index=False,
    )

    profiles.to_csv(
        OUTPUT / f"{comparison_name}_profiles.csv",
        index=False,
    )

    print(f"\n{comparison_name.upper()}")
    print("-" * 60)

    print(
        summary.set_index("component").T.round(6)
    )

    return summary


# --------------------------------------------------
# 4. Matched-orbit comparison
# --------------------------------------------------

matched = compare_models(
    common_orbit,
    common_orbit,
    "matched_orbit",
)


# --------------------------------------------------
# 5. Final-orbit comparison
# --------------------------------------------------

final = compare_models(
    python_orbits,
    comsol_orbits,
    "final_orbit",
)


# --------------------------------------------------
# 6. Comparison error visualization
# --------------------------------------------------

x = np.arange(len(COMPONENTS))
width = 0.25

fig, ax = plt.subplots(figsize=(10, 5))

for i, (column, label) in enumerate([
    ("rmse_K", "RMSE"),
    ("mae_K", "MAE"),
    ("maximum_absolute_error_K", "Maximum error"),
]):

    ax.bar(
        x + (i - 1) * width,
        matched[column],
        width,
        label=label,
    )

ax.set_xticks(x)

ax.set_xticklabels([
    name.capitalize() for name in COMPONENTS
])

ax.set_ylabel("Temperature difference (K)")
ax.set_title("Matched-orbit model discrepancies")
ax.legend()
ax.grid(axis="y", alpha=0.25)

fig.tight_layout()

fig.savefig(
    OUTPUT / "comparison_errors.png",
    dpi=300,
)

plt.close(fig)

print(f"\nResults saved to: {OUTPUT}")
print("Model comparison completed.")
