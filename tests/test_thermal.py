"""Verification tests for the single-node thermal model."""

import numpy as np

from src.thermal import SingleNodeThermalModel


def make_model(internal_power=5.0):

    return SingleNodeThermalModel(
        mass=4.0,
        specific_heat=900.0,
        areas=np.array([
            0.034, 0.034,
            0.034, 0.034,
            0.010, 0.010
        ]),
        emissivities=np.array([
            0.85, 0.85,
            0.85, 0.85,
            0.80, 0.80
        ]),
        internal_power=internal_power
    )


def test_thermal_capacitance():

    model = make_model()

    assert np.isclose(
        model.thermal_capacitance,
        3600.0
    )


def test_effective_radiating_area():

    model = make_model()

    assert np.isclose(
        model.effective_radiating_area,
        0.1316
    )


def test_radiation_at_space_temperature():

    model = make_model()

    assert np.isclose(
        model.radiative_power(3.0),
        0.0
    )


def test_radiation_increases_with_temperature():

    model = make_model()

    assert (
        model.radiative_power(350.0)
        > model.radiative_power(300.0)
    )


def test_equilibrium_energy_balance():

    model = make_model()

    environmental_power = 30.0

    temperature = model.equilibrium_temperature(
        environmental_power
    )

    assert np.isclose(
        model.radiative_power(temperature),
        35.0
    )


def test_zero_temperature_rate_at_equilibrium():

    model = make_model()

    temperature = model.equilibrium_temperature(
        30.0
    )

    assert np.isclose(
        model.temperature_rate(
            temperature, 30.0
        ),
        0.0,
        atol=1e-12
    )


def test_heating_below_equilibrium():

    model = make_model()

    temperature = model.equilibrium_temperature(
        30.0
    )

    assert model.temperature_rate(
        temperature - 10.0,
        30.0
    ) > 0


def test_cooling_above_equilibrium():

    model = make_model()

    temperature = model.equilibrium_temperature(
        30.0
    )

    assert model.temperature_rate(
        temperature + 10.0,
        30.0
    ) < 0


def test_constant_temperature_at_equilibrium():

    model = make_model()

    equilibrium = model.equilibrium_temperature(
        30.0
    )

    time = np.linspace(0, 3600, 361)

    temperature = model.solve(
        time,
        equilibrium,
        lambda t: 30.0
    )

    np.testing.assert_allclose(
        temperature,
        equilibrium,
        atol=1e-8
    )


def test_analytical_adiabatic_heating():

    model = SingleNodeThermalModel(
        mass=4.0,
        specific_heat=900.0,
        areas=np.array([0.156]),
        emissivities=np.array([0.0]),
        internal_power=5.0
    )

    time = np.linspace(0, 3600, 361)

    initial_temperature = 293.15

    numerical = model.solve(
        time,
        initial_temperature,
        lambda t: 15.0
    )

    analytical = (
        initial_temperature
        + 20.0 * time / 3600.0
    )

    np.testing.assert_allclose(
        numerical,
        analytical,
        atol=1e-8
    )


def test_analytical_radiative_cooling():

    model = SingleNodeThermalModel(
        mass=4.0,
        specific_heat=900.0,
        areas=np.array([0.156]),
        emissivities=np.array([0.85]),
        internal_power=0.0,
        space_temperature=0.0
    )

    time = np.linspace(0, 3600, 361)

    initial_temperature = 320.0

    numerical = model.solve(
        time,
        initial_temperature,
        lambda t: 0.0
    )

    coefficient = (
        model.sigma
        * model.effective_radiating_area
        / model.thermal_capacitance
    )

    analytical = (
        initial_temperature**(-3)
        + 3 * coefficient * time
    )**(-1 / 3)

    np.testing.assert_allclose(
        numerical,
        analytical,
        rtol=1e-6
    )


def test_transient_energy_conservation():

    model = make_model()

    time = np.linspace(0, 3600, 3601)

    temperature = model.solve(
        time,
        293.15,
        lambda t: 30.0
    )

    net_power = (
        35.0
        - model.radiative_power(temperature)
    )

    integrated_energy = np.trapezoid(
        net_power, time
    )

    stored_energy = (
        model.thermal_capacitance
        * (
            temperature[-1]
            - temperature[0]
        )
    )

    assert np.isclose(
        integrated_energy,
        stored_energy,
        rtol=1e-5,
        atol=0.01
    )
