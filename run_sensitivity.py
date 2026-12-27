
"""One-factor-at-a-time thermal sensitivity analysis."""

from pathlib import Path
from time import perf_counter

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from src.optimization import ThermalOptimizer


ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "results" / "optimization"
OUTPUT.mkdir(parents=True, exist_ok=True)

optimizer = ThermalOptimizer(ROOT)

baseline = optimizer.baseline_design

baseline_result = pd.read_csv(
    OUTPUT / "baseline_evaluation.csv"
).iloc[0].to_dict()

n_samples = int(
    optimizer.settings["sensitivity"]["samples_per_variable"]
)

rows = []

total = len(optimizer.variable_names) * n_samples

counter = 0
start = perf_counter()

print("=" * 65)
print("PASSIVE THERMAL CONTROL — SENSITIVITY ANALYSIS")
print("=" * 65)

for variable in optimizer.variable_names:

    settings = optimizer.variables[variable]

    lower = float(settings["minimum"])
    upper = float(settings["maximum"])

    values = np.linspace(lower, upper, n_samples)

    print(f"\nVariable: {variable}")

    for value in values:

        counter += 1

        design = baseline.copy()
        design[variable] = float(value)

        case_start = perf_counter()

        result, _ = optimizer.evaluate(design)

        result["varied_parameter"] = variable
        result["parameter_value"] = value

        result["battery_improvement_K"] = (
            result["battery_minimum_C"]
            - baseline_result["battery_minimum_C"]
        )

        result["runtime_s"] = (
            perf_counter() - case_start
        )

        rows.append(result)

        # Save progress after every completed simulation.
        pd.DataFrame(rows).to_csv(
            OUTPUT / "sensitivity_results.csv",
            index=False,
        )

        print(
            f"[{counter:02d}/{total}] "
            f"value={value:.4f} | "
            f"Battery min={result['battery_minimum_C']:.3f} C | "
            f"Converged={result['periodic_convergence']} | "
            f"Feasible={result['feasible']} | "
            f"{result['runtime_s']:.1f} s",
            flush=True,
        )

results = pd.DataFrame(rows)

valid = results[
    results["periodic_convergence"]
].copy()

ranking = []

for variable in optimizer.variable_names:

    subset = valid[
        valid["varied_parameter"] == variable
    ]

    if len(subset) < 2:
        continue

    ranking.append({
        "parameter": variable,
        "converged_samples": len(subset),
        "battery_minimum_range_K": (
            subset["battery_minimum_C"].max()
            - subset["battery_minimum_C"].min()
        ),
        "best_battery_minimum_C": (
            subset["battery_minimum_C"].max()
        ),
        "maximum_improvement_K": (
            subset["battery_improvement_K"].max()
        ),
        "feasible_samples": int(
            subset["feasible"].sum()
        ),
    })

ranking = pd.DataFrame(ranking)

if not ranking.empty:

    ranking = ranking.sort_values(
        "battery_minimum_range_K",
        ascending=False,
    )

ranking.to_csv(
    OUTPUT / "sensitivity_ranking.csv",
    index=False,
)

# Temperature sensitivity plots

components = [
    "battery",
    "electronics",
    "payload",
]

fig, axes = plt.subplots(
    3, 2,
    figsize=(14, 12),
    constrained_layout=True,
)

for ax, variable in zip(
    axes.flat,
    optimizer.variable_names,
):

    subset = valid[
        valid["varied_parameter"] == variable
    ].sort_values("parameter_value")

    for component in components:

        ax.plot(
            subset["parameter_value"],
            subset[f"{component}_minimum_C"],
            marker="o",
            label=component.capitalize(),
        )

    ax.axvline(
        baseline[variable],
        color="gray",
        linestyle="--",
        label="Baseline design",
    )

    ax.axhline(
        0,
        color="red",
        linestyle=":",
        label="Battery lower limit",
    )

    ax.axhline(
        5,
        color="green",
        linestyle=":",
        label="Battery target",
    )

    ax.set_title(
        variable.replace("_", " ").title()
    )

    ax.set_xlabel(
        "Conductance [W/K]"
        if "conductance" in variable
        else "Optical property [-]"
    )

    ax.set_ylabel("Minimum temperature [°C]")
    ax.grid(alpha=0.25)
    ax.legend(fontsize=8)

fig.savefig(
    OUTPUT / "sensitivity_temperatures.png",
    dpi=200,
)

plt.close(fig)

# Sensitivity ranking plot

if not ranking.empty:

    fig, ax = plt.subplots(figsize=(10, 6))

    ax.barh(
        ranking["parameter"],
        ranking["battery_minimum_range_K"],
    )

    ax.invert_yaxis()

    ax.set_xlabel(
        "Variation in minimum battery temperature [K]"
    )

    ax.set_title(
        "Battery Temperature Sensitivity Ranking"
    )

    ax.grid(axis="x", alpha=0.25)

    fig.tight_layout()

    fig.savefig(
        OUTPUT / "sensitivity_ranking.png",
        dpi=200,
    )

    plt.close(fig)

print("\nSENSITIVITY RANKING")
print("-" * 65)

print(ranking.round(4).to_string(index=False))

print(f"\nCompleted simulations: {len(results)}")
print(f"Converged simulations: {len(valid)}")
print(f"Feasible designs: {results['feasible'].sum()}")
print(f"Battery target met: {results['battery_target_met'].sum()}")
print(f"Total runtime: {(perf_counter() - start) / 60:.2f} min")

print("\nSENSITIVITY ANALYSIS COMPLETE")
