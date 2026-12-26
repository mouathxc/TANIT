
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parent

with open(ROOT / "config" / "baseline.yaml") as f:
    config = yaml.safe_load(f)

R = float(config["earth"]["radius"])
mu = float(config["earth"]["gravitational_parameter"])
altitude = float(config["orbit"]["altitude"])

period = 2 * np.pi * np.sqrt((R + altitude)**3 / mu)
expected_end = 20 * period

print("\nSIMULATION DURATION DIAGNOSTICS")
print("=" * 65)

print(f"Orbital period: {period:.10f} s")
print(f"Expected end time: {expected_end:.10f} s")

for level in ["a", "b"]:

    print(f"\nLEVEL {level.upper()}")

    for metric in ["temperature", "maximum", "minimum"]:

        path = (
            ROOT / "comsol"
            / f"level_{level}_20orbits_{metric}.csv"
        )

        df = pd.read_csv(
            path,
            comment="%",
            header=None,
            sep=None,
            engine="python"
        )

        df = df.iloc[:, :2]
        df = df.apply(pd.to_numeric, errors="coerce")
        df = df.dropna().sort_values(0)
        df = df.drop_duplicates(0)

        t = df.iloc[:, 0].to_numpy()

        print(f"\nMetric: {metric}")
        print(f"Samples: {len(t)}")
        print(f"Start time: {t[0]:.10f} s")
        print(f"End time: {t[-1]:.10f} s")
        print(f"Orbits covered: {t[-1]/period:.12f}")
        print(f"End time difference: {expected_end-t[-1]:.10f} s")
        print(f"Minimum sampling step: {np.min(np.diff(t)):.6f} s")
        print(f"Maximum sampling step: {np.max(np.diff(t)):.6f} s")


print("\nPERIODIC ERROR DIAGNOSTICS")
print("=" * 65)

convergence = pd.read_csv(
    ROOT / "results" / "level_ab_20orbits"
    / "level_ab_periodic_convergence.csv"
)

for label in ["Level A", "Level B"]:

    subset = convergence[
        convergence["model"] == label
    ]

    print(f"\n{label}")
    print(subset.tail(10).to_string(index=False))

print("\nDiagnostics completed.")
