"""Compare single-node and multi-node thermal models."""

from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt


ROOT = Path(__file__).resolve().parent
RESULTS = ROOT / "results"

single = pd.read_csv(
    RESULTS / "single_node_temperature.csv"
)

multi = pd.read_csv(
    RESULTS / "multinode_temperature.csv"
)


# Extract final orbit from each simulation

def final_orbit(data):

    last_orbit = data["orbit"].iloc[-1]

    result = data[
        data["orbit"] >= last_orbit - 1 - 1e-9
    ].copy()

    result["phase"] = (
        result["orbit"] - last_orbit + 1
    )

    return result


single_final = final_orbit(single)
multi_final = final_orbit(multi)


# Interpolate both models onto the same orbital phase

phase = np.linspace(0, 1, 1001)

single_temperature = np.interp(
    phase,
    single_final["phase"],
    single_final["temperature_C"]
)

multi_temperature = np.interp(
    phase,
    multi_final["phase"],
    multi_final["weighted_temperature_C"]
)

node_columns = [
    column
    for column in multi_final.columns
    if column.startswith("T_")
    and column.endswith("_C")
]

node_temperatures = np.column_stack([
    np.interp(
        phase,
        multi_final["phase"],
        multi_final[column]
    )
    for column in node_columns
])

difference = (
    multi_temperature
    - single_temperature
)

rmse = np.sqrt(
    np.mean(difference**2)
)

maximum_difference = np.max(
    np.abs(difference)
)

maximum_gradient = np.max(
    np.ptp(node_temperatures, axis=1)
)


print("=" * 55)
print("THERMAL MODEL COMPARISON")
print("=" * 55)

print(
    f"Single vs multi-node RMSE: "
    f"{rmse:.3f} K"
)

print(
    f"Maximum average temperature difference: "
    f"{maximum_difference:.3f} K"
)

print(
    f"Maximum node-to-node temperature spread: "
    f"{maximum_gradient:.3f} K"
)


fig, ax = plt.subplots(figsize=(12, 6))

ax.fill_between(
    phase,
    node_temperatures.min(axis=1),
    node_temperatures.max(axis=1),
    alpha=0.2,
    label="Multi-node temperature envelope"
)

ax.plot(
    phase,
    single_temperature,
    linewidth=2,
    label="Single-node model"
)

ax.plot(
    phase,
    multi_temperature,
    linewidth=2,
    linestyle="--",
    label="Multi-node weighted temperature"
)

ax.set_xlabel("Normalized orbital phase")
ax.set_ylabel("Temperature [C]")
ax.set_title("Single-node vs Multi-node Thermal Model")
ax.grid(alpha=0.3)
ax.legend()

fig.tight_layout()

fig.savefig(
    RESULTS / "thermal_model_comparison.png",
    dpi=300
)

pd.DataFrame([{
    "rmse_K": rmse,
    "maximum_average_difference_K": maximum_difference,
    "maximum_node_spread_K": maximum_gradient
}]).to_csv(
    RESULTS / "thermal_model_comparison.csv",
    index=False
)

plt.show()
