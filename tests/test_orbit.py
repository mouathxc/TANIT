"""Physics verification tests for orbital mechanics."""

import numpy as np

from src.orbit import CircularOrbit


def test_orbital_radius():
    orbit = CircularOrbit()
    assert orbit.radius == 6_871_000.0


def test_orbital_period():
    orbit = CircularOrbit()
    assert 94.4 < orbit.period / 60 < 94.6


def test_orbital_velocity():
    orbit = CircularOrbit()
    assert 7610 < orbit.velocity < 7630


def test_constant_orbital_radius():
    orbit = CircularOrbit()

    time = np.linspace(0, orbit.period, 1000)
    position = orbit.position(time)

    radius = np.linalg.norm(position, axis=1)

    np.testing.assert_allclose(
        radius, orbit.radius, rtol=1e-12
    )


def test_orbit_closure():
    orbit = CircularOrbit()

    np.testing.assert_allclose(
        orbit.position(0),
        orbit.position(orbit.period),
        atol=1e-6
    )


def test_centripetal_acceleration():
    orbit = CircularOrbit()

    gravitational = orbit.mu / orbit.radius**2
    centripetal = orbit.velocity**2 / orbit.radius

    assert np.isclose(gravitational, centripetal)
