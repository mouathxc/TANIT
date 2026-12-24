
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt


ROOT = Path(__file__).resolve().parent
COMSOL = ROOT / "comsol"
RESULTS = ROOT / "results"
RESULTS.mkdir(exist_ok=True)

THRESHOLD = 0.1  # K


def load_comsol_table(path):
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
        raise ValueError(f"Insufficient numerical data: {path}")

    return df


maximum = load_comsol_table(
    COMSOL / "level_a_maximum.csv"
)

minimum = load_comsol_table(
    COMSOL / "level_a_minimum.csv"
)

# Verify that both tables use the same time grid.
t = maximum["time_s"].to_numpy()
t_min = minimum["time_s"].to_numpy()

if len(t) != len(t_min) or not np.allclose(
    t, t_min, rtol=0, atol=1e-6
):
    raise ValueError("Maximum and minimum time grids differ.")

T_max = maximum["temperature_K"].to_numpy()
T_min = minimum["temperature_K"].to_numpy()

delta_T = T_max - T_min

if np.any(delta_T < -1e-8):
    raise ValueError("Maximum temperature is below minimum.")

max_spread = np.max(delta_T)
mean_spread = np.trapezoid(delta_T, t) / (t[-1] - t[0])
rms_spread = np.sqrt(
    np.trapezoid(delta_T**2, t) / (t[-1] - t[0])
)

peak_time = t[np.argmax(delta_T)]
passed = max_spread < THRESHOLD

print("\nCOMSOL LEVEL A — SPATIAL VERIFICATION")
print("=" * 45)
print(f"Duration: {(t[-1] - t[0])/3600:.3f} h")
print(f"Maximum spatial spread: {max_spread:.6f} K")
print(f"Mean spatial spread: {mean_spread:.6f} K")
print(f"RMS spatial spread: {rms_spread:.6f} K")
print(f"Peak spread time: {peak_time:.2f} s")
print(f"Acceptance threshold: {THRESHOLD:.3f} K")
print(f"Verification: {'PASS' if passed else 'FAIL'}")

# Export time-dependent results.
pd.DataFrame({
    "time_s": t,
    "maximum_temperature_K": T_max,
    "minimum_temperature_K": T_min,
    "spatial_spread_K": delta_T
}).to_csv(
    RESULTS / "comsol_spatial_verification.csv",
    index=False
)

# Export verification summary.
pd.DataFrame([{
    "maximum_spread_K": max_spread,
    "mean_spread_K": mean_spread,
    "rms_spread_K": rms_spread,
    "peak_time_s": peak_time,
    "threshold_K": THRESHOLD,
    "passed": passed
}]).to_csv(
    RESULTS / "comsol_spatial_summary.csv",
    index=False
)

# Generate verification figure.
fig, ax = plt.subplots(figsize=(11, 5))

ax.plot(
    t / 3600,
    delta_T,
    color="steelblue",
    linewidth=1.2,
    label="Spatial temperature spread"
)

ax.axhline(
    THRESHOLD,
    color="red",
    linestyle="--",
    label="Acceptance threshold"
)

ax.scatter(
    peak_time / 3600,
    max_spread,
    color="darkorange",
    zorder=5,
    label=f"Maximum: {max_spread:.6f} K"
)

ax.set_xlabel("Simulation time (h)")
ax.set_ylabel("Temperature difference (K)")
ax.set_title("COMSOL Level A — Isothermal Assumption Verification")
ax.grid(alpha=0.25)
ax.legend()

fig.tight_layout()
fig.savefig(
    RESULTS / "comsol_spatial_verification.png",
    dpi=300
)

plt.show()
