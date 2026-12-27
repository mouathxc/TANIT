"""Bounded, headless simulations. No research artifact is opened for writing."""

import hashlib
import json
from pathlib import Path
from typing import Literal

import numpy as np
import yaml
from pydantic import BaseModel, ConfigDict, Field, model_validator

from src.attitude import nadir_attitude, solar_incidence
from src.environment import EarthRadiation, direct_solar_power, face_areas
from src.orbit import CircularOrbit
from src.solar import eclipse_duration, is_eclipsed, sun_direction
from src.thermal import SingleNodeThermalModel
from src.thermal_network import MultiNodeThermalModel, build_conductance_matrix

ROOT = Path(__file__).resolve().parents[1]
FILES = sorted((ROOT / "src").glob("*.py")) + sorted((ROOT / "backend").glob("*.py"))


def load(name):
    path = ROOT / "config" / f"{name}.yaml"
    FILES.append(path)
    return yaml.safe_load(path.read_bytes())


BASE, MAT, NET, OPT = map(
    load, ["baseline", "materials", "thermal_network", "optimized_design"]
)
SOURCES = {
    p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
    for p in FILES
}
VERSION = hashlib.sha256(json.dumps(SOURCES, sort_keys=True).encode()).hexdigest()
EARTH, CRAFT, SIM = BASE["earth"], BASE["spacecraft"], BASE["simulation"]
ENV = BASE["environment"]
PARTS = list(NET["temperature_limits"])
NODES = NET["nodes"]
CONNECTIONS = {a: k for a, b, k in NET["connections"]}


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False, strict=True)


class Config(Strict):
    model: Literal["network", "single"]
    altitude_km: float = Field(ge=250, le=1800)
    inclination_deg: float = Field(ge=0, le=180)
    beta_deg: float = Field(ge=-90, le=90)
    initial_K: float = Field(ge=180, le=400)
    power_W: float = Field(ge=0, le=25)
    side_absorptivity: float = Field(ge=0, le=1)
    end_absorptivity: float = Field(ge=0, le=1)
    side_emissivity: float = Field(ge=0.1, le=1)
    end_emissivity: float = Field(ge=0.1, le=1)
    solar_W_m2: float = Field(ge=1000, le=1600)
    albedo: float = Field(ge=0, le=1)
    infrared_W_m2: float = Field(ge=100, le=400)
    bulk_cp_J_kgK: float = Field(ge=300, le=2000)
    battery_conductance: float = Field(ge=0.01, le=2)
    battery_cp_J_kgK: float = Field(ge=300, le=2000)
    battery_min_C: float = Field(ge=-100, le=120)
    battery_max_C: float = Field(ge=-100, le=120)
    electronics_conductance: float = Field(ge=0.01, le=2)
    electronics_cp_J_kgK: float = Field(ge=300, le=2000)
    electronics_min_C: float = Field(ge=-100, le=120)
    electronics_max_C: float = Field(ge=-100, le=120)
    payload_conductance: float = Field(ge=0.01, le=2)
    payload_cp_J_kgK: float = Field(ge=300, le=2000)
    payload_min_C: float = Field(ge=-100, le=120)
    payload_max_C: float = Field(ge=-100, le=120)
    minimum_orbits: int = Field(ge=1, le=100)
    maximum_orbits: int = Field(ge=1, le=100)
    step_s: float = Field(ge=5, le=60)
    periodic_K: float = Field(ge=0.0001, le=1)
    rtol: float = Field(ge=1e-9, le=1e-4)
    atol: float = Field(ge=1e-11, le=1e-5)

    @model_validator(mode="after")
    def compatible(self):
        if self.maximum_orbits < self.minimum_orbits:
            raise ValueError("Maximum orbits must cover minimum orbits")
        for p in PARTS:
            if getattr(self, p + "_min_C") >= getattr(self, p + "_max_C"):
                raise ValueError(p + " minimum must be below maximum")
        return self


def presets():
    data = {
        "model": "network",
        "altitude_km": BASE["orbit"]["altitude"] / 1000,
        "inclination_deg": BASE["orbit"]["inclination_deg"],
        "beta_deg": BASE["orbit"]["beta_angle_deg"],
        "initial_K": CRAFT["initial_temperature"],
        "power_W": CRAFT["internal_power"],
        "solar_W_m2": ENV["solar_irradiance"],
        "albedo": EARTH["albedo"],
        "infrared_W_m2": EARTH["infrared_flux"],
        "bulk_cp_J_kgK": MAT["bulk"]["specific_heat"],
        "minimum_orbits": SIM["number_of_orbits"],
        "maximum_orbits": SIM["maximum_orbits"],
        "step_s": SIM["time_step"],
        "periodic_K": SIM["periodic_tolerance"],
        "rtol": SIM["relative_tolerance"],
        "atol": SIM["absolute_tolerance"],
    }
    for prefix, face in [("side", "+X"), ("end", "+Z")]:
        for key, value in MAT["faces"][face].items():
            data[prefix + "_" + key] = value
    for p, limits in NET["temperature_limits"].items():
        data[p + "_conductance"] = CONNECTIONS[p]
        data[p + "_cp_J_kgK"] = NODES[p]["specific_heat"]
        data[p + "_min_C"] = limits["minimum"]
        data[p + "_max_C"] = limits["maximum"]
    return {
        "baseline": Config(**data),
        "optimized": Config(**(data | OPT["design_variables"])),
    }


def orbit(c):
    return CircularOrbit(
        c.altitude_km * 1000,
        EARTH["radius"],
        float(EARTH["gravitational_parameter"]),
        c.inclination_deg,
    )


class Preview(BaseModel):
    period_s: float
    velocity_m_s: float
    eclipse_s: float
    sunlight_s: float
    eclipse_fraction: float
    trajectory_km: list[list[float]]


def preview(c):
    o = orbit(c)
    e = eclipse_duration(o, c.beta_deg)
    return Preview(
        period_s=o.period,
        velocity_m_s=o.velocity,
        eclipse_s=e,
        sunlight_s=o.period - e,
        eclipse_fraction=e / o.period,
        trajectory_km=(o.position(np.linspace(0, o.period, 181)) / 1000).tolist(),
    )


def environment(c, o, report):
    areas = face_areas(**CRAFT["dimensions"])
    alpha = np.array([c.side_absorptivity] * 4 + [c.end_absorptivity] * 2)
    eps = np.array([c.side_emissivity] * 4 + [c.end_emissivity] * 2)
    earth = EarthRadiation(o.earth_radius, o.radius)
    sun = sun_direction(o, c.beta_deg)
    t = np.linspace(0, 3 * o.period, 1801)[:601]
    positions = o.position(t)
    shadow = is_eclipsed(positions, sun, o.earth_radius)
    loads = np.empty((3, len(t), 6))
    loads[2] = eps * areas * earth.infrared_flux(c.infrared_W_m2)
    for i, pos in enumerate(positions):
        if i % 30 == 0:
            report("Computing environmental loads", 0)
        rotation = nadir_attitude(pos, o.inclination_deg)
        incidence = solar_incidence(rotation, sun, shadow[i])
        loads[0, i] = direct_solar_power(incidence, areas, alpha, c.solar_W_m2)
        loads[1, i] = (
            alpha * areas * earth.albedo_flux(rotation.T @ sun, c.solar_W_m2, c.albedo)
        )
    return t, loads, areas, eps


def simulate(c, report=lambda *_: None, cache=None):
    report("Preparing", 0)
    o = orbit(c)
    key = (
        VERSION,
        c.altitude_km,
        c.beta_deg,
        c.inclination_deg,
        c.solar_W_m2,
        c.albedo,
        c.infrared_W_m2,
        c.side_absorptivity,
        c.end_absorptivity,
        c.side_emissivity,
        c.end_emissivity,
    )
    if cache is None:
        cache = {}
    if key not in cache:
        cache[key] = environment(c, o, report)
    grid, loads, areas, eps = cache[key]
    single = c.model == "single"
    names = ["bulk"] if single else list(NODES)
    radiation = {
        "sigma": ENV["stefan_boltzmann"],
        "space_temperature": ENV["space_temperature"],
    }
    if single:
        model = SingleNodeThermalModel(
            CRAFT["mass"], c.bulk_cp_J_kgK, areas, eps, c.power_W, **radiation
        )
        cap = np.array([model.thermal_capacitance])
    else:
        links = [
            (a, b, getattr(c, a + "_conductance", k)) for a, b, k in NET["connections"]
        ]
        model = MultiNodeThermalModel(
            names=names,
            masses=np.array([n["mass"] for n in NODES.values()]),
            specific_heats=np.array(
                [
                    getattr(c, p + "_cp_J_kgK", n["specific_heat"])
                    for p, n in NODES.items()
                ]
            ),
            areas=np.pad(areas, (0, 4)),
            emissivities=np.pad(eps, (0, 4)),
            internal_powers=np.array([n["internal_power"] for n in NODES.values()])
            * (c.power_W / CRAFT["internal_power"]),
            conductance=build_conductance_matrix(names, links),
            **radiation,
        )
        cap = model.capacitances
    total = loads.sum(axis=0)

    def power(t):
        phase = t % o.period
        if single:
            return np.interp(phase, grid, total_bulk)
        return np.array([np.interp(phase, grid, q) for q in total.T] + [0.0] * 4)

    total_bulk = total.sum(axis=1)
    local = np.linspace(0, o.period, int(np.ceil(o.period / c.step_s)) + 1)
    times, profiles, errors = [], [], []
    previous = None
    initial = c.initial_K
    converged = False
    for k in range(c.maximum_orbits):
        report("Solving thermal model", k)
        t = local + k * o.period
        profile = model.solve(
            t, initial, power, rtol=c.rtol, atol=c.atol, max_step=c.step_s
        )
        initial = profile[-1].copy()
        profile = profile.reshape(len(t), -1)
        times.append(t[int(k > 0) :])
        profiles.append(profile[int(k > 0) :])
        if previous is not None:
            errors.append(float(np.max(np.abs(profile - previous))))
        report("Checking convergence", k + 1, errors.copy())
        if (
            previous is not None
            and k + 1 >= c.minimum_orbits
            and errors[-1] < c.periodic_K
        ):
            converged = True
            break
        previous = profile
    time = np.concatenate(times)
    temp = np.concatenate(profiles)
    emitted = (
        model.radiative_power(temp[:, 0])
        if single
        else model.radiative_power(temp).sum(axis=1)
    )
    heat = np.array([np.interp(time % o.period, grid, q.sum(axis=1)) for q in loads])
    incoming = heat.sum(axis=0) + c.power_W
    net = incoming - emitted
    residual = float(np.trapezoid(net, time) - cap @ (temp[-1] - temp[0]))
    series = {
        "time_s": time,
        "solar_W": heat[0],
        "albedo_W": heat[1],
        "infrared_W": heat[2],
        "internal_W": np.full_like(time, c.power_W),
        "radiated_W": emitted,
        "net_W": net,
    }
    stats = {}
    for i, name in enumerate(names):
        series[name + "_C"] = temp[:, i] - 273.15
        y = profile[:, i] - 273.15
        stats[name] = {
            "min_C": float(y.min()),
            "max_C": float(y.max()),
            "mean_C": float(y.mean()),
            "swing_K": float(np.ptp(y)),
        }
        if name in PARTS:
            stats[name]["margin_K"] = float(
                min(
                    y.min() - getattr(c, name + "_min_C"),
                    getattr(c, name + "_max_C") - y.max(),
                )
            )
    return {
        "config": c.model_dump(),
        "period_s": o.period,
        "eclipse_s": float(eclipse_duration(o, c.beta_deg)),
        "orbits": k + 1,
        "converged": converged,
        "errors_K": errors,
        "residual_J": residual,
        "energy_error_pct": abs(residual)
        / max(float(np.trapezoid(incoming, time)), 1e-12)
        * 100,
        "stats": stats,
        "series": {key: a.tolist() for key, a in series.items()},
    }
