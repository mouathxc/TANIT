"""Build a portable dashboard snapshot without solving any thermal models."""
from pathlib import Path
import hashlib
import json
import os
import tempfile
import struct
import zipfile

import numpy as np
import pandas as pd
import yaml

from src.attitude import FACE_NAMES
from src.orbit import CircularOrbit
from src.solar import eclipse_duration

ROOT = Path(__file__).resolve().parent
OPT = "optimization/"
AB = "level_ab_20orbits/"
PARTS = ["battery", "electronics", "payload"]


def require(ok, message):
    if not ok:
        raise ValueError(message)


def validate(frame, fields, name):
    missing = set(fields) - set(frame)
    require(not missing and len(frame), f"{name}: empty or missing {missing}")
    for field in fields:
        col = frame[field]
        if field in ("component", "model", "strategy", "parameter", "varied_parameter"):
            require(col.notna().all(), f"{name}: missing {field}")
        elif field in ("eclipse", "accepted", "feasible", "periodic_convergence"):
            require(col.dtype == bool, f"{name}: expected boolean {field}")
        else:
            require(np.isfinite(pd.to_numeric(col)).all(), f"{name}: invalid {field}")
    if fields[0] in ("time_s", "orbital_time_min", "time_in_orbit_min", "orbit"):
        require(len(frame) > 1 and (np.diff(frame[fields[0]]) > 0).all(),
                f"{name}: invalid time axis")


def build(root=ROOT):
    sources = {}

    def source(path):
        file = root / path
        sources[path] = hashlib.sha256(file.read_bytes()).hexdigest()
        return file

    def read(path, columns):
        fields = columns.split()
        frame = pd.read_csv(source("results/" + path + ".csv"))
        validate(frame, fields, path)
        return frame[fields]

    configs = {k: yaml.safe_load(source(f"config/{k}.yaml").read_text(encoding="utf8"))
               for k in ("baseline", "materials", "thermal_network", "optimized_design", "optimization")}
    cfg = configs["baseline"]
    orbit = CircularOrbit(cfg["orbit"]["altitude"], cfg["earth"]["radius"],
                          float(cfg["earth"]["gravitational_parameter"]), cfg["orbit"]["inclination_deg"])
    period = orbit.period
    duration = eclipse_duration(orbit, cfg["orbit"]["beta_angle_deg"])
    design = configs["optimized_design"]
    limits = configs["thermal_network"]["temperature_limits"]
    require(limits == configs["optimization"]["constraints"], "Temperature limits disagree")
    panels = " ".join(f"T_{f}_C" for f in FACE_NAMES)
    parts = " ".join(f"T_{p}_C" for p in PARTS)
    profiles = "time_s " + panels + " " + parts
    base = read(OPT+"baseline_profiles", profiles)
    best = read(OPT+"final_design/optimized_profiles", profiles)
    sun = read("orbital_illumination", "time_s eclipse " + " ".join("incidence_"+f for f in FACE_NAMES))
    for frame in (sun, base, best):
        require(np.allclose(frame.time_s.iloc[[0, -1]], [0, period], atol=1e-5, rtol=0),
                "Profile does not match configured orbit")
    require(np.array_equal(base.time_s, best.time_s), "Incompatible orbital samples")
    shadow = np.abs(sun.time_s-period/2) < duration/2
    require(np.array_equal(shadow, sun.eclipse), "Eclipse geometry mismatch")
    metrics = " ".join(design["design_variables"]) + " periodic_error_K periodic_convergence " + " ".join(
        f"{p}_{k}_C" for p in PARTS for k in ("minimum", "maximum"))
    nominal = read(OPT+"final_design/optimized_summary", metrics).iloc[0].to_dict()
    original = read(OPT+"baseline_evaluation", metrics).iloc[0].to_dict()
    for key, value in design["design_variables"].items():
        require(np.isclose(nominal[key], value), f"Stale selected design: {key}")
    for frame, row in ((base, original), (best, nominal)):
        for p in PARTS:
            series = frame[f"T_{p}_C"]
            require(np.allclose([series.min(), series.max()], [row[p+"_minimum_C"], row[p+"_maximum_C"]]),
                    f"{p} summary mismatch")
    factors = "battery_power_factor environmental_power_factor battery_conductance_factor"
    cases = read(OPT+"robustness/robustness_results", "strategy accepted minimum_thermal_margin_K "+factors)
    summary = read(OPT+"robustness/robustness_summary",
                   "strategy scenarios accepted_scenarios worst_thermal_margin_K")
    for row in summary.itertuples():
        group = cases[cases.strategy == row.strategy]
        require(len(group) == row.scenarios == len(group.drop_duplicates(factors.split()))
                and group.accepted.sum() == row.accepted_scenarios
                and np.isclose(group.minimum_thermal_margin_K.min(), row.worst_thermal_margin_K),
                "Inconsistent robustness results")
    require(design["design_name"] in summary.strategy.values, "Missing selected strategy")
    grid = read(OPT+"design_space/design_space_results",
                "battery_conductance side_emissivity accepted feasible minimum_thermal_margin_K")
    require(len(grid.drop_duplicates(["battery_conductance", "side_emissivity"])) ==
            len(grid) == grid.battery_conductance.nunique()*grid.side_emissivity.nunique(), "Incomplete grid")
    ab = read(AB+"level_ab_periodic_convergence", "model orbit periodic_error_K")
    convergence = {}
    for level in "AB":
        starts = []
        for kind in ("temperature", "minimum", "maximum"):
            path = source(f"comsol/level_{level.lower()}_20orbits_{kind}.csv")
            starts.append(pd.read_csv(path, comment="%", header=None, nrows=1).iloc[0, 0])
        valid = ab[(ab.model == "Level "+level) & ((ab.orbit-2)*period >= max(starts))]
        require(len(valid), "Missing complete periods")
        convergence[level] = valid[["orbit", "periodic_error_K"]].to_dict("list")
    # Read only the archived four-node tetrahedron block, without launching COMSOL.
    with zipfile.ZipFile(root / "comsol/CubeSat_Level_C.mph") as archive:
        mesh = archive.read("mesh1.mphbin")
    sources["comsol/CubeSat_Level_C.mph#mesh1.mphbin"] = hashlib.sha256(mesh).hexdigest()
    marker = struct.pack("<5I", 3, ord("t"), ord("e"), ord("t"), 4)
    require(mesh.count(marker) == 1, "Unexpected Level C mesh format")
    offset = mesh.index(marker) + len(marker)
    tetrahedra, = struct.unpack_from("<I", mesh, offset)
    require(0 < tetrahedra <= (len(mesh) - offset - 4) // 16, "Invalid tetrahedral block")
    c = read("level_c/level_c_summary", "component orbit periodic_error_K periodic_convergence coldest_point_C hottest_point_C maximum_spatial_spread_K lower_limit_C")
    matched = read("level_c_comparison/matched_orbit_summary",
                   "component python_orbit comsol_orbit rmse_K thermal_status_agreement")
    c = c.merge(matched, on="component", validate="one_to_one")
    require(c.orbit.nunique() == 1 and (c.orbit == c.python_orbit).all()
            and (c.orbit == c.comsol_orbit).all(), "Level C orbit mismatch")
    require(set(c.component) == set(PARTS), "Missing Level C component")
    curves = {
        "base": base, "best": best, "sun": sun,
        "loads": read("environmental_loads", "time_s solar_total_W albedo_total_W ir_total_W"),
        "single": read("single_node_temperature", "time_s temperature_C environmental_power_W internal_power_W radiated_power_W net_power_W"),
        "network": read("multinode_temperature", "time_s T_structure_C "+parts+" "+panels),
        "convergence": read("multinode_convergence", "orbit periodic_error_K"),
        "overlay": read("comsol_python_comparison", "time_s python_temperature_K comsol_temperature_K difference_K"),
        "ab": read(AB+"level_ab_orbital_profiles", "orbital_time_min T_A_avg_C T_B_avg_C"),
        "matched": read("level_c_comparison/matched_orbit_profiles", "time_in_orbit_min "+" ".join(
            f"python_{p}_C comsol_{p}_average_C" for p in PARTS))
    }
    sweep = read(OPT+"sensitivity_results", "varied_parameter battery_minimum_C")
    sensitivity = read(OPT+"sensitivity_ranking", "parameter battery_minimum_range_K")
    changes = sweep.groupby("varied_parameter").battery_minimum_C.agg(["min", "max"]) - original["battery_minimum_C"]
    sensitivity = sensitivity.join(changes, on="parameter")
    require(np.allclose(sensitivity["max"]-sensitivity["min"], sensitivity.battery_minimum_range_K),
            "Sweep and ranking disagree")
    tables = {
        "cases": cases, "strategies": summary, "grid": grid, "levelC": c,
        "sensitivity": sensitivity,
        "levels": read(AB+"level_ab_summary", "model compared_orbit periodic_error_K periodic_convergence"),
    }
    return dict(version=1, levelCTetrahedra=tetrahedra, sources=sources, configs=configs, period=period, velocity=orbit.velocity,
                eclipse=duration, original=original, nominal=nominal,
                units=dict(time_s="s", velocity="m/s", period="s", eclipse="s", C="°C", K="K", W="W", conductance="W/K"),
                energy=read("multinode_verification", "energy_residual_J relative_energy_error_percent").iloc[0].to_dict(),
                errors=read("comsol_comparison_metrics", "rmse_K mae_K maximum_absolute_error_K").iloc[0].to_dict(),
                curves={**convergence, **{k: f.to_dict("list") for k, f in curves.items()}},
                **{k: f.to_dict("records") for k, f in tables.items()})


if __name__ == "__main__":
    target = ROOT / "frontend/public/mission.json"
    payload = json.dumps(build(), allow_nan=False, separators=(",", ":"))
    with tempfile.NamedTemporaryFile(dir=target.parent, delete=False, mode="w", encoding="utf8") as tmp:
        tmp.write(payload)
    os.replace(tmp.name, target)
    print(target, len(payload), "bytes")

