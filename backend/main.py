"""Local, single-process TANIT job server."""

import csv
import hashlib
import io
import json
import logging
import os
import sqlite3
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import UTC, datetime
from importlib.metadata import version
from pathlib import Path
from typing import Literal
from uuid import UUID, uuid4

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, ValidationError
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .comsol import router
from .engine import (
    ROOT,
    SOURCES,
    VERSION,
    Config,
    Preview,
    Strict,
    presets,
    preview,
    simulate,
)
from .studies import Plan, candidates


class Annotation(Strict):
    notes: str = Field(default="", max_length=2000)
    tags: str = Field(default="", max_length=120)


class Experiment(Annotation):
    name: str = Field(min_length=1, max_length=64, pattern=r"^[^\x00-\x1f]+$")
    config: Config


class Study(Experiment):
    plan: Plan


class Evaluation(BaseModel):
    config: Config
    converged: bool
    stats: dict[str, dict[str, float]]


class Job(Annotation):
    id: str
    name: str
    config: Config
    created: str
    version: str
    packages: dict[str, str] = Field(default_factory=dict)
    input_hash: str
    status: str
    case: int = 0
    cases: int = 1
    iterations: int = 0
    orbit_errors_K: list[float] = Field(default_factory=list)
    evaluations: list[Evaluation] = Field(default_factory=list)
    completed: int = 0
    elapsed_s: float = 0
    message: str = ""
    study: Plan | None = None


class Result(BaseModel):
    config: Config
    eclipse_s: float | None = None
    period_s: float
    orbits: int
    converged: bool
    errors_K: list[float]
    residual_J: float
    energy_error_pct: float
    stats: dict[str, dict[str, float]]
    series: dict[str, list[float]]


class Record(BaseModel):
    job: Job
    sources: dict[str, str]
    warnings: list[str]
    results: list[Result]


class Catalog(BaseModel):
    presets: dict[str, Config]
    fields: dict
    version: str


class Cancelled(Exception):
    pass


def create_app(folder: Path):
    app = FastAPI(title="TANIT Simulation Lab", version="1.0")
    app.include_router(router)
    app.add_middleware(
        TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver"]
    )
    folder.mkdir(exist_ok=True, parents=True)
    database = folder / "lab.sqlite3"
    pool = ThreadPoolExecutor(max_workers=1)
    lock = threading.RLock()
    active = {}
    clock = {}
    with closing(sqlite3.connect(database)) as db:
        db.execute(
            "CREATE TABLE IF NOT EXISTS experiments (id TEXT PRIMARY KEY, meta TEXT, sources TEXT, payload TEXT)"
        )
        db.execute(
            "UPDATE experiments SET meta=json_set(meta,'$.status','Failed','$.message','Interrupted by server restart') WHERE json_extract(meta,'$.status') NOT IN ('Completed','Cancelled','Failed','Saved')"
        )
        db.commit()

    @app.middleware("http")
    async def bounds(request: Request, call_next):
        if request.method in ("POST", "DELETE", "PUT", "PATCH"):
            if request.headers.get("sec-fetch-site") == "cross-site":
                return JSONResponse({"detail": "Local requests only"}, 403)
            limit = 1048576 if request.url.path == "/api/comsol/import" else 16384
            if (
                "transfer-encoding" in request.headers
                or int(request.headers.get("content-length", "0")) > limit
            ):
                return JSONResponse({"detail": "Request too large"}, 413)
            if (
                request.method == "POST"
                and request.headers.get("content-length", "0") != "0"
                and not request.headers.get("content-type", "").startswith(
                    "application/json"
                )
            ):
                return JSONResponse({"detail": "JSON required"}, 415)
        return await call_next(request)

    def persist(job, payload=None):
        with closing(sqlite3.connect(database)) as db:
            db.execute(
                "INSERT INTO experiments VALUES(?,?,?,?) ON CONFLICT(id) DO UPDATE SET meta=excluded.meta,payload=coalesce(excluded.payload,experiments.payload)",
                (job.id, job.model_dump_json(), json.dumps(SOURCES), payload),
            )
            db.commit()

    def read(key, full=False):
        with closing(sqlite3.connect(database)) as db:
            columns = "meta,sources,payload" if full else "meta"
            row = db.execute(
                "SELECT " + columns + " FROM experiments WHERE id=?", (str(key),)
            ).fetchone()
        if not row:
            raise HTTPException(404, "Experiment not found")
        job = Job.model_validate_json(row[0])
        with lock:
            if job.id in clock:
                job.elapsed_s = time.monotonic() - clock[job.id]
        if not full:
            return job
        return Record(
            job=job,
            sources=json.loads(row[1]),
            results=json.loads(row[2] or "[]"),
            warnings=[
                "Python prediction only. No experimental validation or inherited COMSOL verification.",
                "Circular nadir orbit, fixed beta and assumed limits. Statistics cover the final orbit.",
                "Single-node results cannot resolve component limits.",
            ],
        )

    def work(job, event, prior=None):
        def update(status, n, errors=None):
            if errors is not None:
                job.orbit_errors_K = errors
            if event.is_set():
                raise Cancelled()
            job.elapsed_s = time.monotonic() - clock[job.id]
            if job.elapsed_s > 900:
                raise TimeoutError()
            if (job.status, job.iterations) != (status, n):
                job.status, job.iterations = status, n
                persist(job)

        payload = None
        try:
            with lock:
                clock[job.id] = time.monotonic()
            results = prior or []
            job.evaluations = [Evaluation.model_validate(row) for row in results]
            cache = {}
            position = 0

            def evaluate(c):
                nonlocal position
                position += 1
                if position <= len(results):
                    data = results[position - 1]
                    if data["config"] != c.model_dump():
                        raise ValueError("Checkpoint mismatch")
                else:
                    job.orbit_errors_K = []
                    job.case = position
                    result = (
                        simulate(c, update, cache) if job.study else simulate(c, update)
                    )
                    data = Result.model_validate(result).model_dump()
                    results.append(data)
                    job.evaluations.append(Evaluation.model_validate(data))
                    job.completed = position
                    if job.study:
                        persist(
                            job,
                            json.dumps(results, allow_nan=False, separators=(",", ":")),
                        )
                if "battery" in data["stats"]:
                    return {
                        "margin": min(
                            v["margin_K"]
                            for v in data["stats"].values()
                            if "margin_K" in v
                        ),
                        "swing": data["stats"]["battery"]["swing_K"],
                        "converged": data["converged"],
                    }

            if job.study:
                candidates(job.study, job.config, evaluate)
            else:
                evaluate(job.config)
            update("Saving results", job.iterations)
            payload = json.dumps(results, allow_nan=False, separators=(",", ":"))
            job.status = "Completed"
        except Cancelled:
            job.status = "Cancelled"
        except Exception as exc:
            logging.getLogger(__name__).exception("Job %s failed", job.id)
            job.status = "Failed"
            job.message = (
                "Time limit exceeded"
                if isinstance(exc, TimeoutError)
                else "Simulation failed. Check the local server log."
            )
        finally:
            with lock:
                if event.is_set():
                    job.status = "Cancelled"
                    payload = None
                job.elapsed_s = time.monotonic() - clock.pop(job.id)
                active.pop(job.id)
                persist(job, payload)

    def submit(req, configs):
        digest = hashlib.sha256(
            json.dumps(
                req.model_dump(exclude={"name", "tags", "notes"}), sort_keys=True
            ).encode()
        ).hexdigest()
        job = Job(
            id=str(uuid4()),
            created=datetime.now(UTC).isoformat(),
            version=VERSION,
            packages={k: version(k) for k in ("numpy", "scipy", "pydantic")},
            input_hash=digest,
            status="Queued" if configs else "Saved",
            name=req.name,
            notes=req.notes,
            tags=req.tags,
            config=req.config,
            cases=req.plan.count if isinstance(req, Study) else len(configs),
            study=req.plan if isinstance(req, Study) else None,
        )
        with lock, closing(sqlite3.connect(database)) as db:
            if configs and any(h == digest for h, _ in active.values()):
                raise HTTPException(409, "Identical job already submitted")
            if (
                len(active) >= 3
                or db.execute("SELECT count(*) FROM experiments").fetchone()[0] >= 60
            ):
                raise HTTPException(429, "Queue or local experiment limit reached")
            persist(job)
            if configs:
                event = threading.Event()
                active[job.id] = (digest, event)
                pool.submit(work, job.model_copy(), event)
        return job

    @app.get("/api/health")
    def health() -> dict[str, str]:
        return {"engine": "ready", "version": VERSION}

    @app.get("/api/presets")
    def catalog() -> Catalog:
        return Catalog(
            presets=presets(),
            fields=Config.model_json_schema()["properties"],
            version=VERSION,
        )

    @app.post("/api/validate")
    def validate(c: Config) -> Config:
        return c

    @app.post("/api/preview")
    def orbit_preview(c: Config) -> Preview:
        return preview(c)

    @app.post("/api/jobs", status_code=202)
    def run(req: Experiment) -> Job:
        return submit(req, [req.config])

    @app.post("/api/optimizations", status_code=202)
    @app.post("/api/studies", status_code=202)
    def study(req: Study) -> Job:
        plan = req.plan
        if (
            req.config.model != "network"
            or plan.count * req.config.maximum_orbits > 300
        ):
            raise HTTPException(422, "Network only. Maximum 300 total orbits.")
        try:
            for a in plan.axes + ([plan.uncertainty] if plan.uncertainty else []):
                for v in [a.start, a.stop]:
                    Config(**(req.config.model_dump() | {a.parameter: v}))
        except ValidationError as exc:
            raise HTTPException(422, str(exc)) from exc
        return submit(req, [req.config])

    @app.post("/api/jobs/{key}/resume")
    def resume(key: UUID, confirm: bool = False) -> Job:
        with lock:
            record = read(key, True)
            j = record.job
            if (
                not confirm
                or not j.study
                or j.status not in ("Failed", "Cancelled")
                or j.version != VERSION
                or any(version(k) != v for k, v in j.packages.items())
            ):
                raise HTTPException(
                    409, "Confirm a stopped study with matching engine provenance"
                )
            if len(active) >= 3 or any(h == j.input_hash for h, _ in active.values()):
                raise HTTPException(409, "Queue full or already active")
            event = threading.Event()
            j.status = "Queued"
            j.message = ""
            persist(j)
            active[j.id] = (j.input_hash, event)
            pool.submit(
                work, j.model_copy(), event, [r.model_dump() for r in record.results]
            )
            return j

    @app.post("/api/experiments")
    def save(req: Experiment) -> Job:
        return submit(req, [])

    @app.get("/api/experiments")
    def experiments() -> list[Job]:
        with closing(sqlite3.connect(database)) as db:
            return [
                Job.model_validate_json(row[0])
                for row in db.execute(
                    "SELECT meta FROM experiments ORDER BY rowid DESC"
                )
            ]

    @app.get("/api/jobs/{key}")
    def status(key: UUID) -> Job:
        return read(key)

    @app.post("/api/jobs/{key}/cancel")
    def cancel(key: UUID) -> Job:
        with lock:
            if str(key) not in active:
                raise HTTPException(409, "Job is no longer active")
            active[str(key)][1].set()
            return read(key)

    @app.put("/api/experiments/{key}")
    def annotate(key: UUID, data: Annotation) -> Job:
        with lock, closing(sqlite3.connect(database)) as db:
            if str(key) in active:
                raise HTTPException(409, "Wait for completion")
            job = read(key)
            job.notes, job.tags = data.notes, data.tags
            db.execute(
                "UPDATE experiments SET meta=? WHERE id=?",
                (job.model_dump_json(), job.id),
            )
            db.commit()
        return job

    @app.delete("/api/experiments/{key}")
    def delete(key: UUID, confirm: bool = False) -> dict[str, bool]:
        with lock, closing(sqlite3.connect(database)) as db:
            if not confirm or str(key) in active:
                raise HTTPException(409, "Confirm deletion of an inactive experiment")
            read(key)
            db.execute("DELETE FROM experiments WHERE id=?", (str(key),))
            db.commit()
        return {"deleted": True}

    @app.get("/api/experiments/{key}")
    @app.get("/api/jobs/{key}/results")
    def results(key: UUID) -> Record:
        return read(key, True)

    @app.get("/api/experiments/{key}/export")
    def export(
        key: UUID, format: Literal["csv", "json", "metrics.csv"] = "json"
    ) -> Response:
        record = read(key, True)
        headers = {"Content-Disposition": f'attachment; filename="{key}.{format}"'}
        if format == "json":
            return Response(
                record.model_dump_json(), media_type="application/json", headers=headers
            )
        if not record.results:
            raise HTTPException(409, "No computed history")
        stream = io.StringIO()
        writer = csv.writer(stream)
        if format == "metrics.csv":
            writer.writerow(
                [
                    "case",
                    "node",
                    "orbits",
                    "converged",
                    "periodic_K_final",
                    "residual_J",
                    "energy_error_pct",
                    "min_C",
                    "max_C",
                    "mean_C",
                    "swing_K",
                    "margin_K",
                    *record.results[0].config.model_dump(),
                ]
            )
            for i, r in enumerate(record.results, 1):
                for node, stats in r.stats.items():
                    writer.writerow(
                        [
                            i,
                            "panel " + node if node.startswith(("+", "-")) else node,
                            r.orbits,
                            r.converged,
                            r.errors_K[-1] if r.errors_K else None,
                            r.residual_J,
                            r.energy_error_pct,
                            *(
                                stats.get(k)
                                for k in (
                                    "min_C",
                                    "max_C",
                                    "mean_C",
                                    "swing_K",
                                    "margin_K",
                                )
                            ),
                            *r.config.model_dump().values(),
                        ]
                    )
            return Response(stream.getvalue(), media_type="text/csv", headers=headers)
        writer.writerow(["case", *record.results[0].series])
        for i, result in enumerate(record.results, 1):
            writer.writerows((i, *row) for row in zip(*result.series.values()))
        return Response(stream.getvalue(), media_type="text/csv", headers=headers)

    return app


def local():
    app = create_app(Path(os.environ.get("TANIT_LAB_DIR", ROOT / ".tanit-lab")))
    dist = ROOT / "frontend/dist"
    if (dist / "index.html").exists():
        app.mount("/", StaticFiles(directory=dist, html=True), name="dashboard")
    return app
