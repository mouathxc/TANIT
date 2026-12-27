
"""Verify the optimization engine against baseline results."""

from pathlib import Path

import numpy as np
import pandas as pd

from src.optimization import ThermalOptimizer


ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "results" / "optimization"
OUTPUT.mkdir(parents=True, exist_ok=True)

optimizer = ThermalOptimizer(ROOT)

design = optimizer.baseline_design

print("=" * 60)
print("OPTIMIZATION BASELINE VERIFICATION")
print("=" * 60)

print("\nBaseline design:")

for name, value in design.items():
    print(f"{name:30s}: {value:.4f}")

print("\nRunning baseline simulation...")

result, profile = optimizer.evaluate(design)

reference = pd.read_csv(
    ROOT / "results" / "multinode_summary.csv"
).set_index("node")

reference_verification = pd.read_csv(
    ROOT / "results" / "multinode_verification.csv"
).iloc[0]

TOLERANCE = 0.01

rows = []

for component in ("battery", "electronics", "payload"):

    for metric in ("minimum_C", "maximum_C", "mean_C"):

        original = float(reference.loc[component, metric])
        reproduced = result[f"{component}_{metric}"]

        difference = reproduced - original

        rows.append({
            "component": component,
            "metric": metric,
            "original_C": original,
            "reproduced_C": reproduced,
            "difference_K": difference,
            "passed": abs(difference) < TOLERANCE,
        })

comparison = pd.DataFrame(rows)

maximum_error = comparison["difference_K"].abs().max()

same_orbits = (
    result["simulated_orbits"]
    == int(reference_verification["simulated_orbits"])
)

passed = (
    comparison["passed"].all()
    and result["periodic_convergence"]
    and same_orbits
)

print("\nTEMPERATURE COMPARISON")
print("-" * 60)

print(comparison.round(6).to_string(index=False))

print("\nNUMERICAL VERIFICATION")
print("-" * 60)

print(f"Simulated orbits: {result['simulated_orbits']}")
print(f"Same orbit count: {same_orbits}")
print(f"Periodic convergence: {result['periodic_convergence']}")
print(f"Periodic error: {result['periodic_error_K']:.6f} K")
print(f"Maximum reproduction error: {maximum_error:.6f} K")

print(
    "Final-orbit relative energy error: "
    f"{result['relative_energy_error_percent']:.6f}%"
)

comparison.to_csv(
    OUTPUT / "baseline_reproduction.csv",
    index=False,
)

pd.DataFrame([result]).to_csv(
    OUTPUT / "baseline_evaluation.csv",
    index=False,
)

profiles = pd.DataFrame({
    "time_s": optimizer.local_time
})

for i, name in enumerate(optimizer.names):
    profiles[f"T_{name}_C"] = profile[:, i]

profiles.to_csv(
    OUTPUT / "baseline_profiles.csv",
    index=False,
)

print("\nBASELINE REPRODUCTION:", "PASS" if passed else "FAIL")

if not passed:
    raise SystemExit(1)
