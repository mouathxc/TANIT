"""Verification of solar geometry and attitude."""

import numpy as np

from src.orbit import CircularOrbit

from src.solar import (
    sun_direction,
    is_eclipsed,
    eclipse_duration
)

from src.attitude import (
    nadir_attitude,
    solar_incidence
)


def test_sun_unit_vector():
    orbit = CircularOrbit()

    for beta in [-90, -30, 0, 30, 90]:
        sun = sun_direction(orbit, beta)
        assert np.isclose(np.linalg.norm(sun), 1)


def test_eclipse_detection():
    orbit = CircularOrbit()
    sun = sun_direction(orbit, 0)

    assert not is_eclipsed(
        orbit.position(0),
        sun,
        orbit.earth_radius
    )

    assert is_eclipsed(
        orbit.position(orbit.period / 2),
        sun,
        orbit.earth_radius
    )


def test_analytical_eclipse_duration():
    orbit = CircularOrbit()

    duration = eclipse_duration(orbit, 0)

    assert 35.6 < duration / 60 < 35.8


def test_high_beta_no_eclipse():
    orbit = CircularOrbit()

    assert eclipse_duration(orbit, 90) == 0


def test_numerical_eclipse_duration():
    orbit = CircularOrbit()
    sun = sun_direction(orbit, 0)

    time = np.linspace(
        0, orbit.period, 20000,
        endpoint=False
    )

    shadow = is_eclipsed(
        orbit.position(time),
        sun,
        orbit.earth_radius
    )

    numerical = np.mean(shadow) * orbit.period
    analytical = eclipse_duration(orbit, 0)

    assert abs(numerical - analytical) < 1.0


def test_rotation_matrix():
    orbit = CircularOrbit()

    rotation = nadir_attitude(
        orbit.position(100),
        orbit.inclination_deg
    )

    np.testing.assert_allclose(
        rotation.T @ rotation,
        np.eye(3),
        atol=1e-12
    )

    assert np.isclose(
        np.linalg.det(rotation), 1.0
    )


def test_nadir_direction():
    orbit = CircularOrbit()

    position = orbit.position(100)

    rotation = nadir_attitude(
        position,
        orbit.inclination_deg
    )

    np.testing.assert_allclose(
        rotation[:, 2],
        -position / orbit.radius,
        atol=1e-12
    )


def test_incidence_at_initial_position():
    orbit = CircularOrbit()

    rotation = nadir_attitude(
        orbit.position(0),
        orbit.inclination_deg
    )

    sun = sun_direction(orbit, 0)

    incidence = solar_incidence(rotation, sun)

    np.testing.assert_allclose(
        incidence,
        [0, 0, 0, 0, 0, 1],
        atol=1e-12
    )


def test_no_direct_solar_during_eclipse():
    incidence = solar_incidence(
        np.eye(3),
        np.array([1.0, 0.0, 0.0]),
        eclipse=True
    )

    assert np.all(incidence == 0)
