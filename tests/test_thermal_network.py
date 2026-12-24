"""Verification of the multi-node thermal network."""

import numpy as np
import pytest

from src.thermal_network import (
    MultiNodeThermalModel,
    build_conductance_matrix
)

from src.thermal import SingleNodeThermalModel


def make_model(
    conductance=0.5,
    internal_powers=(0.0, 0.0),
    emissivities=(0.0, 0.0)
):

    return MultiNodeThermalModel(
        names=["A", "B"],
        masses=np.array([1.0, 2.0]),
        specific_heats=np.array([900.0, 900.0]),
        areas=np.array([0.1, 0.1]),
        emissivities=np.array(emissivities),
        internal_powers=np.array(internal_powers),
        conductance=np.array([
            [0.0, conductance],
            [conductance, 0.0]
        ])
    )


def test_conductance_matrix_symmetry():

    matrix = build_conductance_matrix(
        ["A", "B", "C"],
        [
            ["A", "B", 0.5],
            ["B", "C", 0.8]
        ]
    )

    np.testing.assert_allclose(
        matrix, matrix.T
    )


def test_conductance_matrix_values():

    matrix = build_conductance_matrix(
        ["A", "B", "C"],
        [
            ["A", "B", 0.5],
            ["B", "C", 0.8]
        ]
    )

    expected = np.array([
        [0.0, 0.5, 0.0],
        [0.5, 0.0, 0.8],
        [0.0, 0.8, 0.0]
    ])

    np.testing.assert_allclose(
        matrix, expected
    )


def test_negative_conductance_rejected():

    with pytest.raises(ValueError):

        build_conductance_matrix(
            ["A", "B"],
            [["A", "B", -0.5]]
        )


def test_total_mass():

    model = make_model()

    assert np.isclose(
        model.total_mass, 3.0
    )


def test_total_capacitance():

    model = make_model()

    assert np.isclose(
        model.total_capacitance,
        2700.0
    )


def test_zero_conduction_at_equal_temperature():

    model = make_model()

    power = model.conductive_power(
        np.array([300.0, 300.0])
    )

    np.testing.assert_allclose(
        power,
        np.zeros(2),
        atol=1e-12
    )


def test_conduction_direction():

    model = make_model()

    power = model.conductive_power(
        np.array([320.0, 280.0])
    )

    np.testing.assert_allclose(
        power,
        [-20.0, 20.0]
    )


def test_conduction_energy_conservation():

    model = make_model()

    temperatures = np.array([
        [320.0, 280.0],
        [300.0, 350.0],
        [290.0, 290.0]
    ])

    power = model.conductive_power(
        temperatures
    )

    np.testing.assert_allclose(
        power.sum(axis=1),
        np.zeros(3),
        atol=1e-12
    )


def test_adiabatic_energy_conservation():

    model = make_model()

    time = np.linspace(
        0, 3600, 361
    )

    temperature = model.solve(
        time,
        [320.0, 280.0],
        lambda t: np.zeros(2)
    )

    energy = (
        temperature @ model.capacitances
    )

    np.testing.assert_allclose(
        energy,
        energy[0],
        rtol=1e-10
    )


def test_analytical_two_node_solution():

    model = make_model()

    time = np.linspace(
        0, 3600, 361
    )

    initial = np.array([
        320.0, 280.0
    ])

    numerical = model.solve(
        time,
        initial,
        lambda t: np.zeros(2)
    )

    c1, c2 = model.capacitances

    g = 0.5

    equilibrium = (
        c1 * initial[0]
        + c2 * initial[1]
    ) / (c1 + c2)

    difference = (
        initial[0] - initial[1]
    ) * np.exp(
        -g * (1/c1 + 1/c2) * time
    )

    t1 = (
        equilibrium
        + c2 / (c1 + c2) * difference
    )

    t2 = (
        equilibrium
        - c1 / (c1 + c2) * difference
    )

    analytical = np.column_stack([
        t1, t2
    ])

    np.testing.assert_allclose(
        numerical,
        analytical,
        rtol=1e-7,
        atol=1e-7
    )


def test_independent_node_heating():

    model = make_model(
        conductance=0.0,
        internal_powers=(10.0, 0.0)
    )

    time = np.linspace(
        0, 900, 91
    )

    temperature = model.solve(
        time,
        [300.0, 300.0],
        lambda t: np.zeros(2)
    )

    np.testing.assert_allclose(
        temperature[-1],
        [310.0, 300.0],
        atol=1e-8
    )


def test_single_node_equivalence():

    multi = MultiNodeThermalModel(
        names=["A"],
        masses=np.array([4.0]),
        specific_heats=np.array([900.0]),
        areas=np.array([0.156]),
        emissivities=np.array([0.85]),
        internal_powers=np.array([5.0]),
        conductance=np.zeros((1, 1))
    )

    single = SingleNodeThermalModel(
        mass=4.0,
        specific_heat=900.0,
        areas=np.array([0.156]),
        emissivities=np.array([0.85]),
        internal_power=5.0
    )

    time = np.linspace(
        0, 3600, 361
    )

    t_multi = multi.solve(
        time,
        [293.15],
        lambda t: np.array([30.0])
    )[:, 0]

    t_single = single.solve(
        time,
        293.15,
        lambda t: 30.0
    )

    np.testing.assert_allclose(
        t_multi,
        t_single,
        atol=1e-8
    )
