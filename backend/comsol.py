"""Offline exchange only. No subprocess, arbitrary path, or model mutation."""

import io
import json
import shutil
import threading
import zipfile
from pathlib import Path
from typing import Literal

import numpy as np
from fastapi import APIRouter, HTTPException, Response
from pydantic import BaseModel, Field

from src.attitude import FACE_NAMES

from .engine import VERSION, Config, Strict, environment, orbit

router = APIRouter(prefix="/api/comsol")
gate = threading.BoundedSemaphore(1)


class Capabilities(BaseModel):
    batch_detected: bool
    java_detected: bool
    storage_GB: float
    automatic: bool = False
    reason: str = (
        "Solver entitlement and template mapping unverified. Manual exchange only."
    )


@router.get("/capabilities")
def detect() -> Capabilities:
    root = Path("C:/Program Files/COMSOL/COMSOL63/Multiphysics/bin/win64")
    return Capabilities(
        batch_detected=(root / "comsolbatch.exe").is_file(),
        java_detected=(root / "comsolcompile.exe").is_file(),
        storage_GB=shutil.disk_usage(Path.cwd()).free / 1e9,
    )


class Boundary(Strict):
    config: Config
    template: Literal["A", "B", "C"]
    periods: int = Field(ge=1, le=20)


@router.post("/boundary")
def boundary(req: Boundary) -> Response:
    if not gate.acquire(False):
        raise HTTPException(429, "Boundary generation busy")
    try:
        o = orbit(req.config)
        t, loads, areas, _ = environment(req.config, o, lambda *_: None)
        flux = loads.sum(axis=0)[:-1] / areas
        time = np.append(
            np.concatenate([t[:-1] + i * o.period for i in range(req.periods)]),
            req.periods * o.period,
        )
        if not np.all(np.diff(time) > 0) or not np.isfinite(flux).all():
            raise HTTPException(422, "Invalid heat flux or grid")
        payload = io.BytesIO()
        with zipfile.ZipFile(payload, "w", zipfile.ZIP_DEFLATED) as z:
            mapping = {}
            for i, key in enumerate(["px", "nx", "py", "ny", "pz", "nz"]):
                name = f"heatflux_{key}.txt"
                mapping[name] = FACE_NAMES[i]
                stream = io.StringIO()
                np.savetxt(
                    stream,
                    np.column_stack(
                        [time, np.append(np.tile(flux[:, i], req.periods), flux[0, i])]
                    ),
                    fmt="%.12e",
                    delimiter="\t",
                )
                z.writestr(name, stream.getvalue())
            z.writestr(
                "manifest.json",
                json.dumps(
                    dict(
                        **req.model_dump(),
                        engine=VERSION,
                        period_s=o.period,
                        body_faces=mapping,
                        units=["s", "W/m²"],
                        instructions="Apply inward absorbed flux once. Check face IDs manually on a separate model copy. No material, geometry, power or study changes applied.",
                    ),
                    indent=2,
                ),
            )
        return Response(payload.getvalue(), media_type="application/zip")
    finally:
        gate.release()


class Table(Strict):
    csv: str = Field(max_length=900000)
    component: Literal["battery", "electronics", "payload", "bulk"]


class Imported(BaseModel):
    component: str
    time_s: list[float]
    temperature_C: list[float]


@router.post("/import")
def import_table(req: Table) -> Imported:
    lines = req.csv.lstrip("\ufeff").splitlines()
    if not any(
        line.lstrip("% ").strip() == "Time (s),Temperature (K)" for line in lines
    ):
        raise HTTPException(422, "Expected Time (s),Temperature (K) header")
    for line in lines:
        if line.startswith("% Table,") and any(
            p in line.lower() and p != req.component
            for p in ("battery", "electronics", "payload")
        ):
            raise HTTPException(422, "Component metadata mismatch")
    try:
        data = np.loadtxt(
            io.StringIO("\n".join(l for l in lines if not l.startswith("Time (s),"))),
            comments="%",
            delimiter=",",
            ndmin=2,
        )
        if (
            data.shape[1] != 2
            or not 2 <= len(data) <= 20000
            or not np.isfinite(data).all()
            or data[0, 0] < 0
            or not np.all(np.diff(data[:, 0]) > 0)
            or not (data[:, 1] > 0).all()
        ):
            raise ValueError()
    except ValueError as exc:
        raise HTTPException(
            422,
            "Expected increasing nonnegative seconds and positive kelvin in two columns",
        ) from exc
    return Imported(
        component=req.component,
        time_s=data[:, 0].tolist(),
        temperature_C=(data[:, 1] - 273.15).tolist(),
    )
