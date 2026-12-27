
"""Verify the selected passive thermal design."""

from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from src.optimization import ThermalOptimizer


ROOT = Path(__file__).resolve().parent

OUTPUT = ROOT / "results" / "optimization" / "final_design"
OUTPUT.mkdir(parents=True, exist_ok=True)

with open(
    ROOT / "config" / "optimized_design.yaml",
    encoding="utf-8",
) as file:
    config = yaml.safe_load(file)

optimizer = ThermalOptimizer(ROOT)

design = {
    name: float(value)
    for name, value in config["design_variables"].items()
}

print("=" * 60)
print("FINAL OPTIMIZED DESIGN VERIFICATION")
print("=" * 60)

result, temperatures = optimizer.evaluate(design)

expected = config["nominal_performance"]

metrics = [
    "battery_minimum_C",
    "battery_maximum_C",
    "battery_swing_K",
]

rows = []

for metric in metrics:

    reference = float(expected[metric])
    actual = float(result[metric])
    error = abs(actual - reference)

    rows.append({
        "metric": metric,
        "expected": reference,
        "computed": actual,
        "difference_K": error,
        "passed": error <= 0.01,
    })

comparison = pd.DataFrame(rows)

comparison.to_csv(
    OUTPUT / "verification.csv",
    index=False,
)

pd.DataFrame([result]).to_csv(
    OUTPUT / "optimized_summary.csv",
    index=False,
)

profiles = pd.DataFrame(
    temperatures,
    columns=[
        f"T_{name}_C"
        for name in optimizer.names
    ],
)

profiles.insert(
    0,
    "time_s",
    optimizer.local_time,
)

profiles.to_csv(
    OUTPUT / "optimized_profiles.csv",
    index=False,
)

energy_limit = float(
    optimizer.settings["design_space"]["selection"]
    ["maximum_relative_energy_error_percent"]
)

passed = bool(
    comparison["passed"].all()
    and result["periodic_convergence"]
    and result["feasible"]
    and result["battery_target_met"]
    and result["relative_energy_error_percent"] <= energy_limit
)

print("\nTEMPERATURE REPRODUCTION")
print(comparison.round(6).to_string(index=False))

print("\nCOMPONENT TEMPERATURES")

for component in ["battery", "electronics", "payload"]:

    minimum = result[f"{component}_minimum_C"]
    maximum = result[f"{component}_maximum_C"]

    print(
        f"{component:15s}: "
        f"{minimum:8.3f} to {maximum:8.3f} C"
    )

print("\nNUMERICAL VERIFICATION")
print(f"Simulated orbits: {result['simulated_orbits']}")
print(f"Periodic convergence: {result['periodic_convergence']}")
print(f"Periodic error: {result['periodic_error_K']:.6f} K")
print(f"Energy error: {result['relative_energy_error_percent']:.6f}%")
print(f"Thermally feasible: {result['feasible']}")
print(f"Battery target met: {result['battery_target_met']}")

print(
    "\nFINAL DESIGN VERIFICATION: "
    + ("PASS" if passed else "FAIL")
)

if not passed:
    raise SystemExit(1)
