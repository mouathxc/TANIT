"""Compare COMSOL Level A against the Python single-node model."""

from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt


ROOT = Path(__file__).resolve().parent

RESULTS = ROOT / "results"

python_data = pd.read_csv(
    RESULTS / "single_node_temperature.csv"
)


# COMSOL table export:
# First column = time in seconds
# Second column = average temperature in Kelvin
# Metadata lines beginning with % are ignored.

comsol_data = pd.read_csv(
    ROOT / "comsol" / "level_a_temperature.csv",
    comment="%",
    header=None
)

comsol_data = comsol_data.iloc[:, :2]

comsol_data.columns = [
    "time_s",
    "temperature_K"
]

comsol_data = comsol_data.apply(
    pd.to_numeric,
    errors="coerce"
).dropna()

comsol_data = (
    comsol_data
    .sort_values("time_s")
    .drop_duplicates("time_s")
)


# Check the comparison interval

t_start = max(
    python_data["time_s"].min(),
    comsol_data["time_s"].min()
)

t_end = min(
    python_data["time_s"].max(),
    comsol_data["time_s"].max()
)

if t_end <= t_start:
    raise ValueError(
        "No overlapping simulation interval."
    )


# Compare on the COMSOL time grid

mask = (
    (comsol_data["time_s"] >= t_start)
    & (comsol_data["time_s"] <= t_end)
)

time = comsol_data.loc[
    mask, "time_s"
].to_numpy()

t_comsol = comsol_data.loc[
    mask, "temperature_K"
].to_numpy()

t_python = np.interp(
    time,
    python_data["time_s"],
    python_data["temperature_K"]
)

difference = t_comsol - t_python


# Quantitative comparison

rmse = np.sqrt(
    np.trapezoid(
        difference**2, time
    ) / (time[-1] - time[0])
)

mae = (
    np.trapezoid(
        np.abs(difference), time
    ) / (time[-1] - time[0])
)

maximum_error = np.max(
    np.abs(difference)
)


print("=" * 55)
print("COMSOL VS PYTHON - LEVEL A")
print("=" * 55)

print(f"Compared duration: {time[-1] / 3600:.3f} h")
print(f"RMSE: {rmse:.6f} K")
print(f"MAE: {mae:.6f} K")
print(f"Maximum absolute error: {maximum_error:.6f} K")


# Export comparison results

pd.DataFrame({
    "time_s": time,
    "python_temperature_K": t_python,
    "comsol_temperature_K": t_comsol,
    "difference_K": difference
}).to_csv(
    RESULTS / "comsol_python_comparison.csv",
    index=False
)

pd.DataFrame([{
    "rmse_K": rmse,
    "mae_K": mae,
    "maximum_absolute_error_K": maximum_error
}]).to_csv(
    RESULTS / "comsol_comparison_metrics.csv",
    index=False
)


# Plot temperature and numerical difference

fig, axes = plt.subplots(
    2, 1,
    figsize=(12, 9),
    sharex=True
)

axes[0].plot(
    time / 3600,
    t_python - 273.15,
    linewidth=2,
    label="Python single-node"
)

axes[0].plot(
    time / 3600,
    t_comsol - 273.15,
    linestyle="--",
    linewidth=1.5,
    label="COMSOL finite element"
)

axes[0].set_ylabel("Temperature [C]")
axes[0].set_title("Python vs COMSOL Thermal Response")
axes[0].legend()
axes[0].grid(alpha=0.3)

axes[1].plot(
    time / 3600,
    difference,
    color="tab:red"
)

axes[1].axhline(
    0,
    color="gray",
    linestyle="--"
)

axes[1].set_xlabel("Time [h]")
axes[1].set_ylabel("Temperature difference [K]")
axes[1].grid(alpha=0.3)

fig.tight_layout()

fig.savefig(
    RESULTS / "comsol_python_comparison.png",
    dpi=300
)

plt.show()
