"""Physics verification of environmental radiation."""

import numpy as np

from src.environment import (
    EarthRadiation,
    face_areas,
    direct_solar_power,
    emitted_radiation
)


def make_earth():
    return EarthRadiation(
        earth_radius=6371000.0,
        orbital_radius=6871000.0
    )


def test_total_surface_area():

    areas = face_areas(0.1, 0.1, 0.34)

    assert np.isclose(areas.sum(), 0.156)


def test_direct_solar_normal_incidence():

    power = direct_solar_power(
        np.array([1.0]),
        np.array([0.034]),
        np.array([0.85])
    )

    assert np.isclose(power[0], 39.3329)


def test_zero_direct_solar():

    power = direct_solar_power(
        np.zeros(6),
        np.ones(6),
        np.ones(6)
    )

    assert np.all(power == 0)


def test_nadir_view_factor():

    earth = make_earth()

    analytical = (
        6371000.0 / 6871000.0
    )**2

    assert np.isclose(
        earth.view_factors[4],
        analytical,
        rtol=1e-6
    )


def test_zenith_view_factor():

    earth = make_earth()

    assert earth.view_factors[5] == 0


def test_side_view_factor():

    earth = make_earth()

    theta = np.arcsin(
        6371000.0 / 6871000.0
    )

    analytical = (
        theta - np.sin(theta) * np.cos(theta)
    ) / np.pi

    np.testing.assert_allclose(
        earth.view_factors[:4],
        analytical,
        rtol=0.01
    )


def test_view_factor_bounds():

    earth = make_earth()

    assert np.all(earth.view_factors >= 0)
    assert np.all(earth.view_factors <= 1)


def test_infrared_flux():

    earth = make_earth()

    flux = earth.infrared_flux(237.0)

    np.testing.assert_allclose(
        flux,
        237.0 * earth.view_factors
    )


def test_albedo_nonnegative():

    earth = make_earth()

    flux = earth.albedo_flux(
        np.array([0.0, 0.0, -1.0])
    )

    assert np.all(flux >= 0)


def test_albedo_upper_bound():

    earth = make_earth()

    flux = earth.albedo_flux(
        np.array([0.0, 0.0, -1.0])
    )

    upper_bound = (
        0.30 * 1361.0 * earth.view_factors
    )

    assert np.all(flux <= upper_bound + 1e-10)


def test_dark_earth_albedo():

    earth = make_earth()

    flux = earth.albedo_flux(
        np.array([0.0, 0.0, 1.0])
    )

    np.testing.assert_allclose(
        flux,
        np.zeros(6),
        atol=1e-10
    )


def test_zero_emission_at_background_temperature():

    power = emitted_radiation(
        np.array([3.0]),
        np.array([1.0]),
        np.array([1.0])
    )

    assert np.isclose(power[0], 0)


def test_stefan_boltzmann_law():

    power = emitted_radiation(
        np.array([300.0]),
        np.array([1.0]),
        np.array([1.0])
    )

    expected = (
        5.670374419e-8 * (300**4 - 3**4)
    )

    assert np.isclose(power[0], expected)
