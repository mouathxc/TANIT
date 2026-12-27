
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt


ROOT = Path(__file__).resolve().parent
COMSOL = ROOT / "comsol"
RESULTS = ROOT / "results" / "level_c"
RESULTS.mkdir(parents=True, exist_ok=True)

PERIOD = 5668.1443690612
PERIODIC_TOL = 0.01
TIME_TOL = 1e-6

COMPONENTS = {
    "battery": (0.0, 45.0),
    "electronics": (-20.0, 70.0),
    "payload": (-10.0, 50.0),
}

METRICS = ("average", "maximum", "minimum")


def load_comsol(component, metric):
    path = COMSOL / f"level_c_{component}_{metric}.csv"

    df = pd.read_csv(
        path,
        comment="%",
        header=None,
        names=["time_s", "temperature_K"],
    )

    df = df.apply(pd.to_numeric, errors="raise")

    t = df["time_s"].to_numpy()
    T = df["temperature_K"].to_numpy()

    if len(t) < 2:
        raise ValueError(f"Insufficient data: {path.name}")

    if not np.all(np.isfinite(t)) or not np.all(np.isfinite(T)):
        raise ValueError(f"Nonfinite data: {path.name}")

    if not np.all(np.diff(t) > 0):
        raise ValueError(f"Invalid time grid: {path.name}")

    if np.any(T <= 0):
        raise ValueError(f"Invalid absolute temperature: {path.name}")

    return t, T


# --------------------------------------------------
# 1. Load and verify all exported datasets
# --------------------------------------------------

data = {}
reference_time = None

for component in COMPONENTS:
    data[component] = {}

    for metric in METRICS:
        t, T = load_comsol(component, metric)

        if reference_time is None:
            reference_time = t

        if t.shape != reference_time.shape:
            raise ValueError("Inconsistent time grid lengths.")

        np.testing.assert_allclose(
            t,
            reference_time,
            rtol=0,
            atol=TIME_TOL,
        )

        data[component][metric] = T

    avg = data[component]["average"]
    maximum = data[component]["maximum"]
    minimum = data[component]["minimum"]

    if np.any(minimum > avg + 1e-6):
        raise ValueError(f"{component}: minimum exceeds average.")

    if np.any(avg > maximum + 1e-6):
        raise ValueError(f"{component}: average exceeds maximum.")

t = reference_time

n_orbits = int(np.floor((t[-1] + TIME_TOL) / PERIOD))

if n_orbits < 2:
    raise ValueError("At least two complete orbits are required.")

if t[0] > (n_orbits - 2) * PERIOD + TIME_TOL:
    raise ValueError("Final two complete orbits are unavailable.")

phase = np.linspace(0, 1, 2001)

previous_time = (n_orbits - 2 + phase) * PERIOD
final_time = (n_orbits - 1 + phase) * PERIOD

if final_time[-1] > t[-1] + TIME_TOL:
    raise ValueError("Final orbit endpoint is unavailable.")

print("\nLEVEL C DATA VERIFICATION")
print("-" * 55)
print(f"Data points:       {len(t)}")
print(f"Initial time:      {t[0]:.6f} s")
print(f"Final time:        {t[-1]:.6f} s")
print(f"Complete orbits:   {n_orbits}")
print(f"Duration:          {t[-1] / 3600:.4f} h")


# --------------------------------------------------
# 2. Periodic convergence and thermal performance
# --------------------------------------------------

summary = []
profiles = pd.DataFrame({
    "orbital_phase": phase,
    "time_in_orbit_min": phase * PERIOD / 60,
})

for component, (lower, upper) in COMPONENTS.items():

    previous = {}
    final = {}
    errors = {}

    for metric in METRICS:

        T = data[component][metric]

        previous[metric] = np.interp(
            previous_time, t, T
        ) - 273.15

        final[metric] = np.interp(
            final_time, t, T
        ) - 273.15

        errors[metric] = np.max(
            np.abs(final[metric] - previous[metric])
        )

        profiles[f"{component}_{metric}_C"] = final[metric]

    avg = final["average"]
    minimum = final["minimum"]
    maximum = final["maximum"]

    coldest = np.min(minimum)
    hottest = np.max(maximum)

    spread = maximum - minimum

    periodic_error = max(errors.values())

    converged = periodic_error < PERIODIC_TOL

    cold_violation = max(0.0, lower - coldest)
    hot_violation = max(0.0, hottest - upper)

    cold_fraction = np.trapezoid(
        (minimum < lower).astype(float), phase
    )

    hot_fraction = np.trapezoid(
        (maximum > upper).astype(float), phase
    )

    status = (
        "PASS"
        if cold_violation == 0 and hot_violation == 0
        else "FAIL"
    )

    summary.append({
        "component": component,
        "orbit": n_orbits,
        "minimum_average_C": np.min(avg),
        "maximum_average_C": np.max(avg),
        "mean_temperature_C": np.trapezoid(avg, phase),
        "temperature_swing_K": np.ptp(avg),
        "coldest_point_C": coldest,
        "hottest_point_C": hottest,
        "maximum_spatial_spread_K": np.max(spread),
        "average_periodic_error_K": errors["average"],
        "maximum_periodic_error_K": errors["maximum"],
        "minimum_periodic_error_K": errors["minimum"],
        "periodic_error_K": periodic_error,
        "periodic_convergence": converged,
        "lower_limit_C": lower,
        "upper_limit_C": upper,
        "cold_violation_K": cold_violation,
        "hot_violation_K": hot_violation,
        "cold_exposure_percent": 100 * cold_fraction,
        "hot_exposure_percent": 100 * hot_fraction,
        "thermal_status": status,
    })

summary_df = pd.DataFrame(summary)

summary_df.to_csv(
    RESULTS / "level_c_summary.csv",
    index=False,
)

profiles.to_csv(
    RESULTS / "level_c_orbital_profiles.csv",
    index=False,
)

print("\nLEVEL C THERMAL SUMMARY")
print("-" * 55)
print(summary_df.set_index("component").T.round(6))

overall_convergence = summary_df[
    "periodic_convergence"
].all()

print("\nOverall periodic convergence:",
      "PASS" if overall_convergence else "FAIL")


# --------------------------------------------------
# 3. Full simulation temperature history
# --------------------------------------------------

fig, ax = plt.subplots(figsize=(12, 6))

for component in COMPONENTS:

    ax.plot(
        t / 3600,
        data[component]["average"] - 273.15,
        label=component.capitalize(),
        linewidth=1.5,
    )

ax.set_xlabel("Simulation time (h)")
ax.set_ylabel("Volume-average temperature (°C)")
ax.set_title("Level C — Component thermal history")
ax.legend()
ax.grid(alpha=0.25)

fig.tight_layout()
fig.savefig(
    RESULTS / "level_c_temperature_history.png",
    dpi=300,
)
plt.close(fig)


# --------------------------------------------------
# 4. Final orbit component temperature envelopes
# --------------------------------------------------

for component, (lower, upper) in COMPONENTS.items():

    x = profiles["time_in_orbit_min"]

    avg = profiles[f"{component}_average_C"]
    minimum = profiles[f"{component}_minimum_C"]
    maximum = profiles[f"{component}_maximum_C"]

    fig, ax = plt.subplots(figsize=(10, 5))

    ax.fill_between(
        x, minimum, maximum,
        alpha=0.2,
        label="Spatial temperature envelope",
    )

    ax.plot(
        x, avg,
        linewidth=2,
        label="Volume average",
    )

    ax.axhline(
        lower,
        color="tab:blue",
        linestyle="--",
        label="Lower operating limit",
    )

    ax.axhline(
        upper,
        color="tab:red",
        linestyle="--",
        label="Upper operating limit",
    )

    ax.set_xlabel("Time within orbit (min)")
    ax.set_ylabel("Temperature (°C)")
    ax.set_title(
        f"Level C — {component.capitalize()}, "
        f"orbit {n_orbits}"
    )

    ax.grid(alpha=0.25)
    ax.legend()

    fig.tight_layout()
    fig.savefig(
        RESULTS / f"level_c_{component}_envelope.png",
        dpi=300,
    )
    plt.close(fig)


# --------------------------------------------------
# 5. Periodic convergence comparison
# --------------------------------------------------

fig, ax = plt.subplots(figsize=(10, 5))

for component in COMPONENTS:

    errors = []

    for metric in METRICS:

        T = data[component][metric]

        prev = np.interp(previous_time, t, T)
        last = np.interp(final_time, t, T)

        errors.append(np.abs(last - prev))

    envelope = np.max(errors, axis=0)

    ax.semilogy(
        phase,
        np.maximum(envelope, 1e-12),
        label=component.capitalize(),
    )

ax.axhline(
    PERIODIC_TOL,
    color="red",
    linestyle="--",
    label="Convergence threshold",
)

ax.set_xlabel("Orbital phase")
ax.set_ylabel("Maximum profile difference (K)")
ax.set_title("Level C — Periodic thermal convergence")
ax.grid(alpha=0.25)
ax.legend()

fig.tight_layout()
fig.savefig(
    RESULTS / "level_c_periodic_convergence.png",
    dpi=300,
)
plt.close(fig)

print(f"\nResults saved to: {RESULTS}")
print("Level C verification completed.")
