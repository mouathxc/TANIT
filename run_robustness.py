
"""Robustness assessment of passive thermal design candidates."""

from pathlib import Path
from itertools import product
from time import perf_counter

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from src.optimization import ThermalOptimizer


ROOT = Path(__file__).resolve().parent

OUTPUT = ROOT / "results" / "optimization" / "robustness"
OUTPUT.mkdir(parents=True, exist_ok=True)

optimizer = ThermalOptimizer(ROOT)

settings = optimizer.settings["robustness"]

selection = optimizer.settings["design_space"]["selection"]

target = float(selection["battery_target_minimum_C"])

energy_limit = float(
    selection["maximum_relative_energy_error_percent"]
)

candidates = pd.read_csv(
    ROOT / "results" / "optimization"
    / "design_space" / "candidate_designs.csv"
)

scenarios = list(product(
    settings["battery_power_factors"],
    settings["environmental_power_factors"],
    settings["battery_conductance_factors"],
))

rows = []
counter = 0
total = len(candidates) * len(scenarios)

start = perf_counter()

print("=" * 65)
print("PASSIVE THERMAL CONTROL — ROBUSTNESS ANALYSIS")
print("=" * 65)

for _, candidate in candidates.iterrows():

    strategy = candidate["strategy"]

    design = {
        name: float(candidate[name])
        for name in optimizer.variable_names
    }

    print(f"\nCandidate: {strategy}")

    for scenario_id, factors in enumerate(scenarios, start=1):

        counter += 1
        case_start = perf_counter()

        power_factor, environment_factor, conductance_factor = factors

        uncertainty = {
            "battery_power_factor": float(power_factor),
            "environmental_power_factor": float(environment_factor),
            "battery_conductance_factor": float(conductance_factor),
        }

        result, _ = optimizer.evaluate(
            design,
            uncertainty=uncertainty,
        )

        result.update(uncertainty)

        result["strategy"] = strategy
        result["scenario_id"] = scenario_id

        result["actual_battery_power_W"] = (
            optimizer.internal_powers[
                optimizer.index["battery"]
            ] * power_factor
        )

        result["actual_battery_conductance_W_K"] = (
            design["battery_conductance"]
            * conductance_factor
        )

        numerical_pass = (
            result["periodic_convergence"]
            and result["relative_energy_error_percent"]
            <= energy_limit
        )

        result["numerical_pass"] = numerical_pass

        result["thermal_pass"] = (
            numerical_pass and result["feasible"]
        )

        result["accepted"] = (
            result["thermal_pass"]
            and result["battery_minimum_C"] >= target
        )

        margins = []

        for component, limits in (
            optimizer.settings["constraints"].items()
        ):

            margins.extend([
                result[f"{component}_minimum_C"]
                - float(limits["minimum"]),

                float(limits["maximum"])
                - result[f"{component}_maximum_C"],
            ])

        result["minimum_thermal_margin_K"] = min(margins)

        result["runtime_s"] = perf_counter() - case_start

        rows.append(result)

        pd.DataFrame(rows).to_csv(
            OUTPUT / "robustness_results.csv",
            index=False,
        )

        print(
            f"[{counter:02d}/{total}] "
            f"P={power_factor:.2f} | "
            f"Env={environment_factor:.2f} | "
            f"G={conductance_factor:.2f} | "
            f"Tmin={result['battery_minimum_C']:.2f} C | "
            f"Tmax={result['battery_maximum_C']:.2f} C | "
            f"Accepted={result['accepted']}",
            flush=True,
        )


results = pd.DataFrame(rows)

summary_rows = []
critical_rows = []

for strategy, subset in results.groupby(
    "strategy",
    sort=False,
):

    valid = subset[subset["numerical_pass"]]

    n = len(subset)

    summary = {
        "strategy": strategy,
        "scenarios": n,
        "numerical_passes": int(
            subset["numerical_pass"].sum()
        ),
        "thermal_passes": int(
            subset["thermal_pass"].sum()
        ),
        "accepted_scenarios": int(
            subset["accepted"].sum()
        ),
        "acceptance_percent": (
            100 * subset["accepted"].sum() / n
        ),
        "robust_thermal_pass": bool(
            subset["thermal_pass"].all()
        ),
        "robust_target_pass": bool(
            subset["accepted"].all()
        ),
    }

    if not valid.empty:

        summary.update({
            "worst_battery_minimum_C":
                valid["battery_minimum_C"].min(),

            "worst_battery_maximum_C":
                valid["battery_maximum_C"].max(),

            "worst_battery_swing_K":
                valid["battery_swing_K"].max(),

            "worst_thermal_margin_K":
                valid["minimum_thermal_margin_K"].min(),
        })

        critical_metrics = {
            "coldest_battery": (
                "battery_minimum_C", True
            ),
            "hottest_battery": (
                "battery_maximum_C", False
            ),
            "minimum_thermal_margin": (
                "minimum_thermal_margin_K", True
            ),
        }

        for label, (metric, ascending) in (
            critical_metrics.items()
        ):

            critical = valid.sort_values(
                metric,
                ascending=ascending,
            ).iloc[0].to_dict()

            critical["critical_case"] = label

            critical_rows.append(critical)

    summary_rows.append(summary)


summary = pd.DataFrame(summary_rows)

summary.to_csv(
    OUTPUT / "robustness_summary.csv",
    index=False,
)

pd.DataFrame(critical_rows).to_csv(
    OUTPUT / "critical_scenarios.csv",
    index=False,
)


# Scenario acceptance heatmap

strategies = candidates["strategy"].tolist()

matrix = results.pivot(
    index="strategy",
    columns="scenario_id",
    values="accepted",
).reindex(strategies).to_numpy(dtype=int)

fig, ax = plt.subplots(figsize=(15, 4))

image = ax.imshow(
    matrix,
    aspect="auto",
    cmap="RdYlGn",
    vmin=0,
    vmax=1,
)

ax.set_yticks(range(len(strategies)))
ax.set_yticklabels(strategies)

ax.set_xticks(range(len(scenarios)))
ax.set_xticklabels(
    range(1, len(scenarios) + 1)
)

ax.set_xlabel("Uncertainty scenario")
ax.set_title("Robustness — Scenario Acceptance")

colorbar = fig.colorbar(
    image,
    ax=ax,
    ticks=[0, 1],
)

colorbar.ax.set_yticklabels(
    ["Rejected", "Accepted"]
)

fig.tight_layout()

fig.savefig(
    OUTPUT / "robustness_heatmap.png",
    dpi=200,
)

plt.close(fig)


# Worst-case battery temperature ranges

fig, ax = plt.subplots(figsize=(11, 6))

ax.axhspan(
    0, 45,
    color="green",
    alpha=0.08,
    label="Battery operating limits",
)

ax.axhline(
    5,
    color="green",
    linestyle="--",
    label="Battery target",
)

for i, row in summary.iterrows():

    if "worst_battery_minimum_C" not in row:
        continue

    low = row["worst_battery_minimum_C"]
    high = row["worst_battery_maximum_C"]

    ax.plot(
        [i, i],
        [low, high],
        marker="o",
        linewidth=5,
    )

ax.set_xticks(range(len(summary)))

ax.set_xticklabels(
    summary["strategy"],
    rotation=15,
)

ax.set_ylabel("Battery temperature [C]")
ax.set_title("Worst-Case Battery Temperature Envelope")
ax.grid(alpha=0.25)
ax.legend()

fig.tight_layout()

fig.savefig(
    OUTPUT / "robustness_temperature_envelope.png",
    dpi=200,
)

plt.close(fig)


print("\nROBUSTNESS SUMMARY")
print("-" * 65)

print(summary.round(4).to_string(index=False))

print(f"\nCompleted simulations: {len(results)}")

print(
    f"Numerically verified: "
    f"{results['numerical_pass'].sum()}"
)

print(
    f"Fully robust candidates: "
    f"{summary['robust_target_pass'].sum()}"
)

print(
    f"Total runtime: "
    f"{(perf_counter() - start) / 60:.2f} min"
)

print("\nROBUSTNESS ANALYSIS COMPLETE")
