
"""Tests for passive thermal optimization."""

from pathlib import Path

import numpy as np
import pytest

from src.optimization import ThermalOptimizer


ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def optimizer():
    return ThermalOptimizer(ROOT)


def test_baseline_design_valid(optimizer):

    optimizer.validate_design(
        optimizer.baseline_design
    )


def test_invalid_design_bounds(optimizer):

    design = optimizer.baseline_design.copy()
    design["battery_conductance"] = -1.0

    with pytest.raises(ValueError):
        optimizer.validate_design(design)


def test_missing_design_variable(optimizer):

    design = optimizer.baseline_design.copy()
    del design["side_emissivity"]

    with pytest.raises(ValueError):
        optimizer.validate_design(design)


def test_nonfinite_design_rejected(optimizer):

    design = optimizer.baseline_design.copy()
    design["side_emissivity"] = np.nan

    with pytest.raises(ValueError):
        optimizer.validate_design(design)


def test_total_mass_preserved(optimizer):

    model, _ = optimizer.build_model(
        optimizer.baseline_design
    )

    assert model.total_mass == pytest.approx(4.0)


def test_nominal_internal_power(optimizer):

    model, _ = optimizer.build_model(
        optimizer.baseline_design
    )

    assert np.sum(
        model.internal_powers
    ) == pytest.approx(5.0)


def test_battery_power_uncertainty(optimizer):

    model, _ = optimizer.build_model(
        optimizer.baseline_design,
        uncertainty={
            "battery_power_factor": 1.5
        },
    )

    index = optimizer.index["battery"]

    assert model.internal_powers[index] == (
        pytest.approx(0.75)
    )

    assert np.sum(
        model.internal_powers
    ) == pytest.approx(5.25)


def test_environmental_uncertainty(optimizer):

    _, nominal = optimizer.build_model(
        optimizer.baseline_design
    )

    _, perturbed = optimizer.build_model(
        optimizer.baseline_design,
        uncertainty={
            "environmental_power_factor": 1.1
        },
    )

    times = np.linspace(
        0,
        optimizer.period,
        20,
    )

    np.testing.assert_allclose(
        perturbed(times),
        1.1 * nominal(times),
        rtol=1e-10,
        atol=1e-10,
    )


def test_battery_conductance_uncertainty(optimizer):

    model, _ = optimizer.build_model(
        optimizer.baseline_design,
        uncertainty={
            "battery_conductance_factor": 1.2
        },
    )

    battery = optimizer.index["battery"]
    structure = optimizer.index["structure"]

    assert model.conductance[
        battery, structure
    ] == pytest.approx(0.30)

    assert model.conductance[
        structure, battery
    ] == pytest.approx(0.30)


def test_uncertainty_does_not_mutate_baseline(optimizer):

    original_powers = (
        optimizer.internal_powers.copy()
    )

    original_design = (
        optimizer.baseline_design.copy()
    )

    optimizer.build_model(
        original_design,
        uncertainty={
            "battery_power_factor": 1.5,
            "environmental_power_factor": 1.1,
            "battery_conductance_factor": 1.2,
        },
    )

    np.testing.assert_array_equal(
        optimizer.internal_powers,
        original_powers,
    )

    assert optimizer.baseline_design == original_design