
"""Two-dimensional passive thermal design-space exploration."""

import argparse
from pathlib import Path
from time import perf_counter

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from src.optimization import ThermalOptimizer


# Command-line options

parser = argparse.ArgumentParser(
    description="Passive thermal design-space exploration."
)

parser.add_argument(
    "--recompute",
    action="store_true",
    help="Recompute all design-space simulations.",
)

args = parser.parse_args()


# Configuration

ROOT = Path(__file__).resolve().parent

OUTPUT = ROOT / "results" / "optimization" / "design_space"
OUTPUT.mkdir(parents=True, exist_ok=True)

RESULTS_FILE = OUTPUT / "design_space_results.csv"

optimizer = ThermalOptimizer(ROOT)

settings = optimizer.settings["design_space"]
selection = settings["selection"]

baseline = optimizer.baseline_design

n = int(settings["samples_per_variable"])

target = float(selection["battery_target_minimum_C"])

energy_limit = float(
    selection["maximum_relative_energy_error_percent"]
)

g_settings = optimizer.variables["battery_conductance"]
e_settings = optimizer.variables["side_emissivity"]

conductances = np.linspace(
    float(g_settings["minimum"]),
    float(g_settings["maximum"]),
    n,
)

emissivities = np.linspace(
    float(e_settings["minimum"]),
    float(e_settings["maximum"]),
    n,
)

total = n * n
start = perf_counter()

print("=" * 65)
print("PASSIVE THERMAL DESIGN-SPACE EXPLORATION")
print("=" * 65)


# Simulation or recovery

recompute = args.recompute or not RESULTS_FILE.exists()

if recompute:

    print("Mode: SIMULATION")

    rows = []
    counter = 0

    for emissivity in emissivities:

        for conductance in conductances:

            counter += 1
            case_start = perf_counter()

            design = baseline.copy()

            design["battery_conductance"] = float(
                conductance
            )

            design["side_emissivity"] = float(
                emissivity
            )

            result, _ = optimizer.evaluate(design)

            result["runtime_s"] = (
                perf_counter() - case_start
            )

            rows.append(result)

            # Preserve partial results during execution.
            pd.DataFrame(rows).to_csv(
                OUTPUT / "design_space_partial.csv",
                index=False,
            )

            numerical_pass = (
                result["periodic_convergence"]
                and result["relative_energy_error_percent"]
                <= energy_limit
            )

            accepted_case = (
                numerical_pass
                and result["feasible"]
                and result["battery_minimum_C"] >= target
            )

            print(
                f"[{counter:03d}/{total}] "
                f"G={conductance:.4f} W/K | "
                f"eps={emissivity:.4f} | "
                f"Tmin={result['battery_minimum_C']:.2f} C | "
                f"Tmax={result['battery_maximum_C']:.2f} C | "
                f"Accepted={accepted_case} | "
                f"{result['runtime_s']:.1f} s",
                flush=True,
            )

    results = pd.DataFrame(rows)

else:

    print("Mode: RECOVERY")

    results = pd.read_csv(RESULTS_FILE)

    print(f"Recovered {len(results)} saved simulations.")


# Validate recovered or newly computed results

if len(results) != total:

    raise ValueError(
        "Incomplete design-space results. "
        "Run with --recompute."
    )

required_columns = [
    *optimizer.variable_names,
    "periodic_convergence",
    "relative_energy_error_percent",
    "feasible",
    "battery_minimum_C",
    "battery_maximum_C",
    "battery_swing_K",
]

for component in optimizer.settings["constraints"]:

    required_columns.extend([
        f"{component}_minimum_C",
        f"{component}_maximum_C",
    ])

missing = set(required_columns) - set(results.columns)

if missing:

    raise ValueError(
        f"Missing result columns: {sorted(missing)}"
    )


# Match CSV values to the configured grid.

def grid_index(value, grid):

    index = int(
        np.argmin(np.abs(grid - value))
    )

    if not np.isclose(
        value,
        grid[index],
        rtol=1e-10,
        atol=1e-12,
    ):

        raise ValueError(
            "Saved results do not match the configured grid. "
            "Run with --recompute."
        )

    return index


results["g_index"] = [
    grid_index(value, conductances)
    for value in results["battery_conductance"]
]

results["e_index"] = [
    grid_index(value, emissivities)
    for value in results["side_emissivity"]
]

if results.duplicated(
    subset=["g_index", "e_index"]
).any():

    raise ValueError(
        "Duplicate design-space grid points."
    )

for name in optimizer.variable_names:

    if name in [
        "battery_conductance",
        "side_emissivity",
    ]:
        continue

    if not np.allclose(
        results[name].to_numpy(dtype=float),
        baseline[name],
        rtol=1e-10,
        atol=1e-12,
    ):

        raise ValueError(
            f"Saved baseline variable differs: {name}. "
            "Run with --recompute."
        )


# Recalculate acceptance criteria

results["numerical_pass"] = (
    results["periodic_convergence"]
    & (
        results["relative_energy_error_percent"]
        <= energy_limit
    )
)

margins = []

for component, limits in (
    optimizer.settings["constraints"].items()
):

    margins.extend([
        results[f"{component}_minimum_C"]
        - float(limits["minimum"]),

        float(limits["maximum"])
        - results[f"{component}_maximum_C"],
    ])

results["minimum_thermal_margin_K"] = (
    pd.concat(margins, axis=1).min(axis=1)
)

results["feasible"] = (
    results["periodic_convergence"]
    & (results["minimum_thermal_margin_K"] >= -1e-8)
)

results["accepted"] = (
    results["numerical_pass"]
    & results["feasible"]
    & (results["battery_minimum_C"] >= target)
)

g_range = (
    float(g_settings["maximum"])
    - float(g_settings["minimum"])
)

e_range = (
    float(e_settings["maximum"])
    - float(e_settings["minimum"])
)

results["design_distance"] = np.sqrt(

    (
        (
            results["battery_conductance"]
            - baseline["battery_conductance"]
        ) / g_range
    ) ** 2

    + (
        (
            results["side_emissivity"]
            - baseline["side_emissivity"]
        ) / e_range
    ) ** 2

)

results.to_csv(
    RESULTS_FILE,
    index=False,
)

if recompute:

    (OUTPUT / "design_space_partial.csv").unlink(
        missing_ok=True
    )


# Accepted designs

accepted = results[results["accepted"]].copy()

accepted.to_csv(
    OUTPUT / "accepted_designs.csv",
    index=False,
)


# Candidate selection

candidates = []

strategies = {
    "minimum_design_change": (
        "design_distance", True
    ),
    "minimum_battery_cycling": (
        "battery_swing_K", True
    ),
    "maximum_thermal_margin": (
        "minimum_thermal_margin_K", False
    ),
}

if not accepted.empty:

    for strategy, (metric, ascending) in strategies.items():

        candidate = accepted.sort_values(
            metric,
            ascending=ascending,
            kind="stable",
        ).iloc[0].to_dict()

        candidate["strategy"] = strategy

        candidates.append(candidate)

candidate_table = pd.DataFrame(
    candidates,
    columns=[*results.columns, "strategy"],
)

candidate_table.to_csv(
    OUTPUT / "candidate_designs.csv",
    index=False,
)


# Thermal design maps

G, E = np.meshgrid(
    conductances,
    emissivities,
)


def map_values(column, numerical_mask=True):

    values = results.pivot(
        index="e_index",
        columns="g_index",
        values=column,
    ).reindex(
        index=range(n),
        columns=range(n),
    ).to_numpy(
        dtype=float,
        copy=True,
    )

    if numerical_mask:

        valid = results.pivot(
            index="e_index",
            columns="g_index",
            values="numerical_pass",
        ).reindex(
            index=range(n),
            columns=range(n),
        ).to_numpy(dtype=bool)

        values[~valid] = np.nan

    return values


maps = [
    (
        "battery_minimum_C",
        "Minimum battery temperature",
        "Temperature [C]",
        "coolwarm",
    ),
    (
        "battery_maximum_C",
        "Maximum battery temperature",
        "Temperature [C]",
        "coolwarm",
    ),
    (
        "battery_swing_K",
        "Battery thermal cycling",
        "Temperature swing [K]",
        "viridis",
    ),
    (
        "minimum_thermal_margin_K",
        "Minimum component thermal margin",
        "Thermal margin [K]",
        "RdYlGn",
    ),
]

fig, axes = plt.subplots(
    2, 2,
    figsize=(14, 11),
    constrained_layout=True,
)

for ax, (column, title, label, cmap) in zip(
    axes.flat,
    maps,
):

    Z = map_values(column)

    image = ax.pcolormesh(
        G, E, Z,
        shading="nearest",
        cmap=cmap,
    )

    fig.colorbar(
        image,
        ax=ax,
        label=label,
    )

    if not accepted.empty:

        ax.scatter(
            accepted["battery_conductance"],
            accepted["side_emissivity"],
            facecolors="none",
            edgecolors="black",
            s=35,
            label="Accepted design",
        )

    ax.scatter(
        baseline["battery_conductance"],
        baseline["side_emissivity"],
        marker="X",
        color="white",
        edgecolors="black",
        s=120,
        label="Baseline",
    )

    ax.set_title(title)
    ax.set_xlabel("Battery conductance [W/K]")
    ax.set_ylabel("Side emissivity [-]")
    ax.legend(fontsize=8)

fig.savefig(
    OUTPUT / "thermal_design_maps.png",
    dpi=200,
)

plt.close(fig)


# Feasibility map

fig, ax = plt.subplots(figsize=(9, 7))

rejected = results[~results["accepted"]]

ax.scatter(
    rejected["battery_conductance"],
    rejected["side_emissivity"],
    color="firebrick",
    marker="x",
    label="Rejected",
)

ax.scatter(
    accepted["battery_conductance"],
    accepted["side_emissivity"],
    color="seagreen",
    marker="o",
    label="Accepted",
)

ax.scatter(
    baseline["battery_conductance"],
    baseline["side_emissivity"],
    color="black",
    marker="*",
    s=200,
    label="Baseline",
)

ax.set_xlabel("Battery conductance [W/K]")
ax.set_ylabel("Side emissivity [-]")
ax.set_title("Passive Thermal Design Feasibility")
ax.grid(alpha=0.25)
ax.legend()

fig.tight_layout()

fig.savefig(
    OUTPUT / "feasibility_map.png",
    dpi=200,
)

plt.close(fig)


# Final report

print("\nDESIGN-SPACE SUMMARY")
print("-" * 65)

print(f"Completed simulations: {len(results)}")
print(f"Converged: {results['periodic_convergence'].sum()}")
print(f"Numerical verification passed: {results['numerical_pass'].sum()}")
print(f"Thermally feasible: {results['feasible'].sum()}")
print(f"Accepted designs: {len(accepted)}")

if not candidate_table.empty:

    columns = [
        "strategy",
        "battery_conductance",
        "side_emissivity",
        "battery_minimum_C",
        "battery_maximum_C",
        "battery_swing_K",
        "minimum_thermal_margin_K",
        "design_distance",
    ]

    print("\nSELECTED CANDIDATES")
    print("-" * 65)

    print(
        candidate_table[columns]
        .round(4)
        .to_string(index=False)
    )

else:

    print("\nNo accepted designs found.")

if "runtime_s" in results.columns:

    print(
        f"\nRecorded simulation time: "
        f"{results['runtime_s'].sum() / 60:.2f} min"
    )

print(
    f"Current execution time: "
    f"{(perf_counter() - start) / 60:.2f} min"
)

print("\nDESIGN-SPACE EXPLORATION COMPLETE")
