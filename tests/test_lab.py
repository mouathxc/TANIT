import time

import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from backend import main
from backend.engine import NODES, ROOT, presets, preview, simulate


@pytest.fixture()
def api(tmp_path):
    return TestClient(main.create_app(tmp_path))


def config(**changes):
    return (
        presets()["baseline"].model_dump()
        | {"minimum_orbits": 2, "maximum_orbits": 2, "step_s": 60.0}
        | changes
    )


def wait(api, key):
    for _ in range(500):
        j = api.get("/api/jobs/" + key).json()
        if j["status"] in ("Completed", "Cancelled", "Failed"):
            return j
        time.sleep(0.05)
    pytest.fail("timeout")


def test_reproduction():
    result = simulate(presets()["baseline"])
    saved = pd.read_csv(ROOT / "results/multinode_temperature.csv")
    assert result["orbits"] == 13 and result["converged"]
    for p in NODES:
        np.testing.assert_allclose(
            saved["T_" + p + "_C"], result["series"][p + "_C"], atol=1e-6, rtol=0
        )
    assert result["residual_J"] == pytest.approx(83.494942614, abs=0.001)


def test_config(api):
    for bad in [
        {"altitude_km": -1},
        {"mass": 1},
        {"minimum_orbits": 5},
        {"battery_min_C": 70},
        {"attitude": "spin"},
    ]:
        assert api.post("/api/validate", json=config(**bad)).status_code == 422
    assert api.post("/api/preview", json=config(beta_deg=90)).json()["eclipse_s"] == 0
    assert preview(presets()["baseline"]).period_s == pytest.approx(5668.144, abs=0.001)
    assert api.post("/api/jobs", content="x" * 20000).status_code == 413


def test_jobs(api):
    values = []
    for beta in (0.0, 80.0):
        req = {"name": "case", "config": config(model="single", beta_deg=beta)}
        key = api.post("/api/jobs", json=req).json()["id"]
        assert wait(api, key)["status"] == "Completed"
        url = "/api/experiments/" + key
        values.append(api.get(url).json()["results"][0]["series"]["solar_W"])
        assert "time_s" in api.get(url + "/export?format=csv").text
        assert api.delete(url).status_code == 409
        assert api.delete(url + "?confirm=true").status_code == 200
        assert api.get(url).status_code == 404
    assert values[0] != values[1]


def test_cancel_fail(api, monkeypatch):
    req = {"name": "test", "config": config()}

    def crash(c, report):
        time.sleep(0.2)
        report("Preparing", 0)
        raise RuntimeError()

    monkeypatch.setattr(main, "simulate", crash)
    key = api.post("/api/jobs", json=req).json()["id"]
    assert api.post("/api/jobs", json=req).status_code == 409
    api.post("/api/jobs/" + key + "/cancel")
    assert wait(api, key)["status"] == "Cancelled"
    assert wait(api, api.post("/api/jobs", json=req).json()["id"])["status"] == "Failed"


def test_library(api):
    req = {"name": "draft", "config": config()}
    key = api.post("/api/experiments", json=req).json()["id"]
    url = "/api/experiments/" + key
    assert api.put(url, json={"notes": "cold", "tags": "case"}).status_code == 200
    assert api.get(url).json()["job"]["notes"] == "cold"
    assert api.delete("/api/experiments/baseline?confirm=true").status_code == 422


def test_study(api):
    req = {
        "name": "tiny",
        "config": config(),
        "plan": {
            "axes": [
                {
                    "parameter": "battery_conductance",
                    "start": 0.2,
                    "stop": 0.3,
                    "points": 2,
                }
            ]
        },
    }
    j = api.post("/api/studies", json=req).json()
    progress = wait(api, j["id"])
    assert progress["completed"] == len(progress["evaluations"]) == 2
    assert len(progress["orbit_errors_K"]) == 1
    rows = api.get("/api/experiments/" + j["id"]).json()["results"]
    assert rows[0]["stats"]["battery"] != rows[1]["stats"]["battery"]
    req["plan"]["axes"][0]["points"] = 8
    assert api.post("/api/studies", json=req).status_code == 422


def test_cache(monkeypatch):

    cache = {}
    baseline = presets()["baseline"].model_copy(update=config())
    for changes in [{}, {"power_W": 6.0}, {"side_emissivity": 0.5}, {"beta_deg": 10.0}]:
        simulate(baseline.model_copy(update=changes), cache=cache)
    assert len(cache) == 3


@pytest.mark.parametrize(
    "algorithm", ["Grid", "Latin hypercube", "Differential evolution", "NSGA-II"]
)
def test_sampling(algorithm):
    from backend.studies import Plan, candidates

    plan = Plan(
        axes=[
            {"parameter": "side_emissivity", "start": 0.4, "stop": 0.8, "points": 3},
            {
                "parameter": "battery_conductance",
                "start": 0.1,
                "stop": 0.5,
                "points": 2,
                "log": True,
            },
        ],
        algorithm=algorithm,
        confirmed=True,
        objective="Pareto",
        uncertainty={"parameter": "power_W", "start": 4.0, "stop": 6.0, "points": 2},
    )
    rows = []

    def score(c):
        rows.append(c)
        return {"margin": c.power_W, "swing": c.side_emissivity, "converged": True}

    candidates(plan, presets()["baseline"], score)
    assert len(rows) == plan.count
    assert {c.power_W for c in rows} == {4.0, 6.0}


def test_exchange(api):
    import io
    import zipfile

    response = api.post(
        "/api/comsol/boundary", json={"config": config(), "template": "C", "periods": 2}
    )
    archive = zipfile.ZipFile(io.BytesIO(response.content))
    assert len(archive.namelist()) == 7
    flux = np.loadtxt(archive.open("heatflux_px.txt"))
    np.testing.assert_allclose(flux[:600, 1], flux[600:1200, 1])
    saved = (ROOT / "comsol/level_c_battery_average.csv").read_text()
    assert api.post(
        "/api/comsol/import", json={"csv": saved, "component": "battery"}
    ).json()["temperature_C"][0] == pytest.approx(293.1500939886929 - 273.15)
    assert (
        api.post(
            "/api/comsol/import",
            json={"csv": "Time (s),Temperature (K)\n2,220\n1,221", "component": "bulk"},
        ).status_code
        == 422
    )
    assert not api.get("/api/comsol/capabilities").json()["automatic"]


def test_checkpoint(api, monkeypatch):
    calls = []

    def interrupted(c, update, cache):
        calls.append(c.battery_conductance)
        if len(calls) == 2:
            raise main.Cancelled()
        return simulate(c, update, cache)

    monkeypatch.setattr(main, "simulate", interrupted)
    req = {
        "name": "restart",
        "config": config(),
        "plan": {
            "axes": [
                {
                    "parameter": "battery_conductance",
                    "start": 0.2,
                    "stop": 0.3,
                    "points": 2,
                }
            ]
        },
    }
    j = api.post("/api/studies", json=req).json()
    assert wait(api, j["id"])["status"] == "Cancelled"
    assert len(api.get("/api/experiments/" + j["id"]).json()["results"]) == 1
    assert api.post("/api/jobs/" + j["id"] + "/resume?confirm=true").status_code == 200
    assert wait(api, j["id"])["status"] == "Completed"
    assert calls == pytest.approx([0.2, 0.3, 0.3])


def test_local_api(api):
    assert "/api/jobs" in api.get("/openapi.json").json()["paths"]
    assert api.get("/api/health").json()["engine"] == "ready"
    assert api.get("/api/presets").json()["presets"]["optimized"][
        "battery_conductance"
    ] == pytest.approx(0.073333333)
    req = {
        "name": "bounded",
        "config": config(minimum_orbits=1, maximum_orbits=1),
        "plan": {
            "axes": [
                {
                    "parameter": "battery_conductance",
                    "start": 0.15,
                    "stop": 0.3,
                    "points": 2,
                }
            ],
            "uncertainty": {
                "parameter": "power_W",
                "start": 4.0,
                "stop": 6.0,
                "points": 2,
            },
        },
    }
    key = api.post("/api/optimizations", json=req).json()["id"]
    assert wait(api, key)["completed"] == 4
    table = api.get("/api/experiments/" + key + "/export?format=metrics.csv")
    assert len(table.text.splitlines()) == 41
