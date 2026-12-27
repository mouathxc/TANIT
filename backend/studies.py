"""Deterministic design streams. Scores always come from the physical solver."""

from typing import Literal

import numpy as np
from pydantic import Field, model_validator
from scipy.stats import qmc

from .engine import Config, Strict

Variable = Literal[
    "battery_conductance",
    "electronics_conductance",
    "payload_conductance",
    "side_emissivity",
    "side_absorptivity",
    "power_W",
    "altitude_km",
    "beta_deg",
    "solar_W_m2",
    "albedo",
    "infrared_W_m2",
]


class Axis(Strict):
    parameter: Variable
    start: float
    stop: float
    points: int = Field(ge=2, le=12)
    log: bool = False

    def sample(self, u):
        if self.log:
            return self.start * (self.stop / self.start) ** u
        return self.start + (self.stop - self.start) * u


class Plan(Strict):
    axes: list[Axis] = Field(min_length=1, max_length=2)
    uncertainty: Axis | None = None
    algorithm: Literal[
        "Grid", "Latin hypercube", "Differential evolution", "NSGA-II"
    ] = "Grid"
    objective: Literal["Margin", "Cycling", "Change", "Violation", "Pareto"] = "Margin"
    budget: int = Field(default=8, ge=2, le=24)
    required_margin_K: float = Field(default=0, ge=0, le=40)
    require_convergence: bool = True
    confirmed: bool = False

    @property
    def count(self):
        n = (
            int(np.prod([a.points for a in self.axes]))
            if self.algorithm == "Grid"
            else self.budget
        )
        return n * (self.uncertainty.points if self.uncertainty else 1)

    @model_validator(mode="after")
    def check(self):
        axes = self.axes + ([self.uncertainty] if self.uncertainty else [])
        if len({a.parameter for a in axes}) != len(axes):
            raise ValueError("Select distinct axes")
        for a in axes:
            if a.start >= a.stop or (a.log and a.start <= 0):
                raise ValueError(
                    "Increasing bounds required. Logarithmic bounds must be positive."
                )
        if self.count > 24 or (self.count > 5 and not self.confirmed):
            raise ValueError("Confirm more than five solves. Maximum 24.")
        if self.algorithm in ("Differential evolution", "NSGA-II") and self.budget < 8:
            raise ValueError("Evolution requires at least 8 designs")
        if self.algorithm == "NSGA-II" and self.objective != "Pareto":
            raise ValueError("NSGA-II uses the Pareto objective")
        return self


def fronts(scores):
    remaining = list(range(len(scores)))
    while remaining:
        front = [
            i
            for i in remaining
            if not any(
                all(a <= b for a, b in zip(scores[j], scores[i]))
                and scores[j] != scores[i]
                for j in remaining
            )
        ]
        yield front
        remaining = [i for i in remaining if i not in front]


def ranked(scores):
    # Non-dominated sorting and crowding distance, with feasibility first.
    order = []
    for front in fronts(scores):
        distance = dict.fromkeys(front, 0.0)
        for column in range(len(scores[0])):
            seq = sorted(front, key=lambda i: scores[i][column])
            scale = scores[seq[-1]][column] - scores[seq[0]][column]
            if scale:
                distance[seq[0]] = distance[seq[-1]] = np.inf
                for a, b, c in zip(seq, seq[1:], seq[2:]):
                    distance[b] += (scores[c][column] - scores[a][column]) / scale
        order.extend(sorted(front, key=lambda i: -distance[i]))
    return order


def candidates(plan, base, evaluate):
    axes = plan.axes
    d = len(axes)
    rng = np.random.default_rng(42)
    u = plan.uncertainty

    def score(x):
        settings = {a.parameter: float(a.sample(v)) for a, v in zip(axes, x)}
        cases = []
        for s in np.linspace(0, 1, u.points if u else 1):
            if u:
                settings[u.parameter] = float(u.sample(s))
            cases.append(evaluate(Config(**(base.model_dump() | settings))))
        margin = min(row["margin"] for row in cases)
        swing = max(row["swing"] for row in cases)
        change = sum(
            abs(settings[a.parameter] - getattr(base, a.parameter)) / (a.stop - a.start)
            for a in axes
        )
        violation = max(0.0, plan.required_margin_K - margin)
        invalid = plan.require_convergence and not all(
            row["converged"] for row in cases
        )
        penalty = (1e6 if invalid else 0) + violation
        if penalty:
            return (penalty, penalty, penalty)
        value = {
            "Margin": -margin,
            "Cycling": swing,
            "Change": change,
            "Violation": violation,
            "Pareto": -margin,
        }[plan.objective]
        return (0.0, value, swing if plan.objective == "Pareto" else 0.0)

    if plan.algorithm == "Grid":
        import itertools

        for x in itertools.product(*(np.linspace(0, 1, a.points) for a in axes)):
            score(x)
        return
    n = plan.budget if plan.algorithm == "Latin hypercube" else 4
    pop = list(qmc.LatinHypercube(d, seed=42).random(n))
    scores = [score(x) for x in pop]
    for offset in range(n, plan.budget, n):
        size = min(n, plan.budget - offset)
        if plan.algorithm == "Differential evolution":
            for i in range(size):
                a, b, c = rng.permutation([j for j in range(n) if j != i])
                mutant = np.clip(pop[a] + 0.7 * (pop[b] - pop[c]), 0, 1)
                mask = rng.random(d) < 0.8
                mask[rng.integers(d)] = True
                trial = np.where(mask, mutant, pop[i])
                fit = score(trial)
                if fit < scores[i]:
                    pop[i], scores[i] = trial, fit
        else:
            order = ranked(scores)

            def tournament(pop=pop, order=order):
                return pop[order[min(rng.choice(n, 2, replace=False))]]

            kids = [
                np.clip(
                    (tournament() + tournament()) / 2 + rng.normal(0, 0.12, d), 0, 1
                )
                for _ in range(size)
            ]
            pop += kids
            scores.extend(score(x) for x in kids)
            keep = ranked(scores)[:n]
            pop = [pop[i] for i in keep]
            scores = [scores[i] for i in keep]
