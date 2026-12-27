import pandas as pd
import pytest

from export_dashboard import build, validate


@pytest.mark.parametrize("samples", [[0, 0], [1, 0], [0, float("nan")]])
def test_bad_time(samples):
    with pytest.raises(ValueError):
        validate(pd.DataFrame({"time_s": samples}), ["time_s"], "samples")


def test_missing_column():
    with pytest.raises(ValueError, match="eclipse"):
        validate(pd.DataFrame({"time_s": [0, 1]}), ["time_s", "eclipse"], "sun")


def test_saved_snapshot():
    m = build()
    assert m["original"]["battery_minimum_C"] == pytest.approx(-7.77, abs=.01)
    assert m["nominal"]["battery_minimum_C"] == pytest.approx(21.70, abs=.01)
    assert len(m["grid"]) == 100
    assert len(m["cases"]) == 81
    assert m["levelCTetrahedra"] == 35475
    assert all(row["orbit"] == 10 and row["thermal_status_agreement"] for row in m["levelC"])
    assert not any(row["periodic_convergence"] for row in m["levelC"])
    assert min(m["curves"]["A"]["orbit"]) >= 5

