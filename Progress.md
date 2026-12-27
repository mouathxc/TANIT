# TANIT — Orbital Thermal Intelligence

## CubeSat Thermal Engineering research progress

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

**Status: Completed — All initial acceptance criteria passed.**

I developed a three-dimensional transient thermal model in COMSOL Multiphysics to cross-verify the Python single-node thermal model.

The finite-element model uses an equivalent homogeneous solid with matching mass, heat capacity, external dimensions, surface emissivities and internal heat generation. Time-dependent environmental heat fluxes were imported from the Python orbital radiation model.

An artificially high thermal conductivity of 10,000 W/(m·K) was selected to approximate the isothermal assumption of the lumped-capacitance model.

### Numerical verification results

| Metric | Result | Acceptance threshold | Status |
|---|---:|---:|---|
| RMSE | 0.002475 K | 0.1 K | PASS |
| MAE | 0.001954 K | — | — |
| Maximum absolute error | 0.010811 K | 0.5 K | PASS |
| Maximum spatial temperature spread | 0.011413 K | 0.1 K | PASS |
| Mean spatial temperature spread | 0.005619 K | — | — |
| RMS spatial temperature spread | 0.006054 K | — | — |
| Simulation duration | 15.744 h | — | — |

The two numerical models demonstrated excellent agreement over approximately ten orbital cycles.

The maximum spatial temperature difference remained sufficiently small to support the isothermal approximation used in the Level A benchmark.

This milestone establishes numerical consistency between the Python lumped thermal model and the COMSOL finite-element model under equivalent physical assumptions.

Experimental validation, mesh independence and time-step sensitivity remain outside the completed initial benchmark.

The next development stage will introduce a hollow spacecraft geometry, realistic material properties and internal thermal components.
## COMSOL Level B — Hollow Aluminum Enclosure

**Completion date:** 26 December 2026

**Status:** Completed — periodic convergence verified.

Following the successful cross-verification of the equivalent solid model (Level A), I developed a hollow aluminum enclosure representing the external structure of the 3U CubeSat.

### Model configuration

- External dimensions: 100 × 100 × 340 mm.
- Enclosure mass: 1.2 kg.
- Aluminum density: 2700 kg/m³.
- Specific heat capacity: 900 J/(kg·K).
- Thermal conductivity: 167 W/(m·K).
- Mesh: 17,238 tetrahedral elements.
- Minimum mesh quality: 0.2904.
- Average mesh quality: 0.5464.
- Internal heat generation: 0 W.
- Internal cavity surfaces assumed thermally insulated.

### Numerical difficulties and corrective actions

The initial simulation over ten orbital periods did not satisfy the periodic convergence criterion of 0.01 K. Extending the simulation to twenty orbits reduced the error but did not eliminate the remaining fluctuations.

The exported temperature tables also contained only 10,000 samples, resulting in incomplete temporal coverage.

To improve numerical accuracy, I refined the temporal configuration:

- Maximum solver time step reduced from 10 s to 2 s.
- Relative solver tolerance reduced from 1e-5 to 1e-7.
- Output interval synchronized with the orbital period using 2,000 intervals per orbit.
- Complete export of 40,001 temperature samples over twenty orbital periods.

### Final thermal results

The following thermal quantities were obtained during orbit 19, which was the final complete orbit available for comparison with Level A.

| Quantity | Result |
|---|---:|
| Minimum average temperature | −40.411098°C |
| Maximum average temperature | 0.348518°C |
| Mean temperature | −18.299793°C |
| Average temperature swing | 40.759616 K |
| Coldest spatial point | −41.314034°C |
| Hottest spatial point | 5.078232°C |
| Maximum spatial temperature spread | 8.702338 K |

### Independent periodic convergence verification

The temperature profiles of orbits 19 and 20 were compared directly at corresponding orbital phases without temporal interpolation.

| Temperature quantity | Maximum periodic error |
|---|---:|
| Volume average | 0.00004664 K |
| Spatial maximum | 0.00020118 K |
| Spatial minimum | 0.00003963 K |

The final periodic error was 0.00020118 K, approximately 49.7 times smaller than the prescribed acceptance threshold.

**Periodic convergence: PASS.**

### Physical interpretation

Compared with the equivalent solid model, the hollow enclosure exhibits larger orbital temperature fluctuations and significant spatial temperature gradients. These differences are consistent with its lower thermal capacitance, finite thermal conductivity and absence of internal heat generation.

The substantial reduction in periodic error following temporal refinement supports the interpretation that the previous convergence difficulties were predominantly numerical.

### Limitations

Mesh independence remains to be established. Since the solver time step, relative tolerance and output sampling interval were refined simultaneously, their individual contributions cannot yet be isolated.

The original Level B model and raw temperature exports were overwritten during refinement. Previously recorded numerical metrics remain available, but a detailed comparison with the original raw results would require reproducing the earlier simulation.

This stage establishes periodic numerical convergence rather than experimental validation.

## Level C · Completed — Preliminary 3D Thermal Assessment

COMSOL Level C provides a completed three-dimensional component-level thermal assessment of the baseline CubeSat. The model confirms the battery overcooling problem identified by the Python thermal network. Further periodic convergence and discretization studies would be required to establish quantitative predictive accuracy.

The completed model integrates the battery, electronics and payload with 35,475 tetrahedra. Component distributions reveal spatial gradients, including an 8.68 K peak battery spread.

The saved Level C component study reached orbit 10. Periodic errors are 0.12284 K for the battery, 0.05714 K for electronics and 0.05628 K for the payload. All exceed 0.01 K. On matched orbit 10, component-average RMS differences from Python are approximately 2.76, 4.99 and 1.15 K respectively. Both models identify the baseline cold battery violation. Mesh independence is not established. Further COMSOL simulations, including optimized 3D verification, are deferred to future research.

Six parameter sweeps led to a grid over side emissivity and battery coupling. The maximum-margin candidate passed 27 of 27 discrete scenarios with a 9.57 K worst margin. This is a Python screening result. No optimized COMSOL run, experimental validation, physical feasibility assessment or global optimality proof is available.

## Modular mission-control workstation

Added a validated dashboard snapshot, provenance manifest, five React views, persistent widget layouts, interactive plots and shared simulation phase. The comparison plots omit unsupported early Level A periodic differences because the average export starts at 13,370 s. The original records are unchanged.

The existing 62 tests and five new Python checks passed, together with three frontend unit tests, lint, the production build and headless Chromium checks at 1460 and 390 px. See [README](README.md) for assumptions, launch commands and reproduction requirements.

## TANIT interface and initialization

The header, sidebar, browser metadata and footer use the TANIT identity. The application initializes the mission snapshot and dashboard module together, waits for font loading to settle and offers a retry on failure. Three-dimensional widgets retain their independent loading indicators. Branding does not change the scientific modules, repository paths or result archive.

Developed by Mouath Chouchane

## Research & Guide

Added a seven-step onboarding tour, a compact Overview introduction and an engineering report covering the original mission through passive control and numerical verification. The report reuses the exported results, links to the working views and includes a searchable glossary. Chart explanations identify assumptions, comparisons and limits. This interface update adds no new simulation runs or validation claims.

## TANIT startup presentation

The eight-second intro begins in the HTML shell, independently of data readiness. The workspace stays inert until the handoff. Skip Intro and Escape bypass the presentation, while Help → Replay Startup preserves the selected view and simulation clock. Reduced motion skips the automatic animation. The time bar measures the intro only.

The production browser tests exercise startup before the React bundle arrives, interrupted entry and data requests, retry without a page reload, replay, refresh and first-visit tour ordering. The scientific snapshot and solver inputs remain unchanged.
