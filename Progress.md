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

## Step 3 – Solar geometry and spacecraft attitude

The orbital model was extended to account for the spacecraft's orientation relative to Earth and the Sun. A nadir-pointing attitude was implemented using a local orbital coordinate system.

A configurable solar beta angle and a cylindrical Earth shadow model were introduced to determine sunlight and eclipse periods. The solar incidence on each of the six external spacecraft faces can now be calculated throughout the orbit.

The analytical eclipse duration was compared with numerical eclipse detection. Additional tests were introduced to verify coordinate transformations, illumination behaviour and attitude consistency.

### Current limitations

The model assumes a fixed Sun direction during each simulation, a spherical Earth and a cylindrical shadow. Penumbra effects and attitude disturbances are not considered at this stage.

### Next step

Calculate the environmental thermal loads acting on each spacecraft face, including direct solar radiation, reflected solar radiation from Earth and terrestrial infrared radiation.
## Step 4 – Environmental thermal loads

The thermal environment of the CubeSat was modelled by considering direct solar radiation, Earth-reflected solar radiation and terrestrial infrared emission.

The six external faces were assigned preliminary optical properties, allowing the absorbed thermal power to be calculated independently for each surface. A numerical integration method was implemented over the visible Earth disk to account for directional Earth radiation and the illumination of individual Earth surface elements.

The simulation generates time-dependent environmental heat loads over three orbital periods. The results are exported as CSV files and visualized through total spacecraft and individual panel heat-load plots.

Additional verification tests were introduced to check surface geometry, analytical Earth view factors, solar absorption, albedo bounds and the Stefan–Boltzmann radiation law.

### Current limitations

The optical properties are preliminary engineering assumptions. Earth is treated as a spherical body with uniform infrared emission and Lambertian solar reflection. Atmospheric effects, geographical variations in albedo and solar-cell electrical energy conversion are not yet included.

### Next step

Develop a single-node transient thermal model using the calculated environmental heat loads, internal power dissipation and temperature-dependent radiative cooling.

## Step 5 – Single-node transient thermal model

A lumped-capacitance thermal model was developed to predict the temperature evolution of the CubeSat throughout its orbit. The model combines the previously calculated environmental heat loads with internal power dissipation, thermal energy storage and temperature-dependent radiative cooling.

The governing nonlinear energy balance was solved using an adaptive Runge–Kutta integration method. The simulation was extended over successive orbital periods to investigate the transition from the initial thermal state to a repeating orbital temperature cycle.

The numerical implementation was verified through analytical heating and radiative cooling solutions, equilibrium energy balances and transient energy conservation tests.

The simulation exports temperature histories, thermal performance indicators, power balances and periodic convergence data for further analysis.

### Current limitations

The spacecraft is represented by a single uniform temperature. Internal thermal gradients, component-specific heat generation, contact resistance and conductive heat transfer between individual components are not resolved.

The effective thermal capacitance and surface optical properties remain preliminary engineering assumptions.

### Next step

Develop a multi-node thermal network to represent individual spacecraft panels, the battery, onboard electronics and the internal structure. Include conductive coupling between components and calculate their individual temperature histories.

## Step 6 – Multi-node thermal network

The single-node thermal model was extended into a ten-node thermal network representing the six external spacecraft panels, internal structure, battery, electronics and payload.

Each node was assigned an individual mass, thermal capacitance and internal heat dissipation. Conductive heat transfer between components was represented through a symmetric thermal conductance matrix, while the external panels exchange radiation with the orbital environment.

The resulting system of coupled nonlinear differential equations was solved over successive orbital periods to obtain individual component temperature histories and investigate periodic thermal convergence.

The numerical implementation was verified through conductive energy conservation tests, analytical two-node heat transfer solutions and comparison with the existing single-node solver.

A comparison between the single-node and multi-node models was introduced to evaluate internal temperature gradients and identify the limitations of the lumped-capacitance approximation.

Preliminary component operating temperature limits were also introduced to support future thermal margin assessments and passive thermal control optimization.

### Current limitations

The internal architecture, component masses, thermal conductances and operating temperature limits are preliminary engineering assumptions. Internal radiative exchange, detailed contact resistance, anisotropic material properties and temperature-dependent properties are not yet resolved.

### Next step

Prepare a three-dimensional COMSOL Multiphysics model of the CubeSat to investigate spatial temperature distributions and compare finite-element results with the Python thermal network.
## Step 7 — COMSOL Finite Element Cross-Verification

### Level A — Equivalent Homogeneous CubeSat

I developed a three-dimensional transient thermal model in COMSOL Multiphysics to independently reproduce the Python single-node thermal model.

The model uses an equivalent homogeneous solid with matching mass, heat capacity, external dimensions, surface emissivities and internal heat generation. Time-dependent environmental heat fluxes were imported directly from the Python orbital radiation model.

A deliberately high thermal conductivity was assigned to approximate the isothermal assumption of the lumped thermal model.

### Numerical results

| Metric | Result |
|---|---:|
| Simulation comparison duration | 15.744 h |
| RMSE | 0.002475 K |
| MAE | 0.001954 K |
| Maximum absolute error | 0.010811 K |
| RMSE acceptance criterion | Passed |
| Maximum error acceptance criterion | Passed |

The results demonstrate excellent numerical agreement between the Python and COMSOL implementations over approximately ten orbital cycles.

This comparison establishes numerical consistency under equivalent modelling assumptions rather than experimental validation of a real spacecraft.

The remaining Level A verification task is to quantify the maximum spatial temperature difference within the finite-element model.