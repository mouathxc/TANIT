# Project Progress

## Step 1 – Project setup

The Python development environment is ready, with all the required libraries installed. The project folders have been organized, and Git has been initialized to track changes throughout development.

## Step 2 – Orbital mechanics

The first part of the simulation focuses on modelling the CubeSat's circular orbit around Earth. A Python module was developed to calculate the orbital radius, velocity, period and spacecraft position over time.

A 3D visualization was implemented to represent the satellite's trajectory at an inclination of 51.6°. Six automated tests were also prepared to check the physical and numerical consistency of the orbital model.

## Modelling assumptions

To keep the initial model simple and computationally efficient, the following assumptions were adopted:

- The spacecraft follows a circular orbit.
- Earth is considered a perfect sphere.
- Orbital motion is governed by a two-body gravitational model.
- Atmospheric drag and orbital perturbations are neglected at this stage.

These assumptions provide a reasonable starting point for preliminary spacecraft thermal analysis.

## Next steps

The next stage will focus on defining the spacecraft's orientation relative to Earth and the Sun. This includes calculating the solar direction, introducing the solar beta angle, implementing a nadir-pointing attitude and determining eclipse periods.

These calculations will provide the foundation for modelling the external thermal loads acting on the CubeSat throughout its orbit.