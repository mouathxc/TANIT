# TANIT · Orbital Thermal Intelligence

Developed by Mouath Chouchane

## Publication files

- **TANIT-carousel.pdf** is the seven-page document for a carousel post. The numbered PNGs in **carousel/** are individual 1080 × 1350 slides in reading order.
- **TANIT-demo.mp4** is a separate silent, captioned screen demonstration. It runs 37.6 seconds at 1920 × 1080, H.264, 25 fps. The footage is edited for length. It includes a 500 km research playback and a distinct 550 km Lab run. The progress graph is actual Python computation. Subsequent playback uses its recorded results.
- **screenshots/** contains unaltered production browser captures of full views and individual widgets. The PNGs use twice the browser’s CSS resolution. The library was populated with two real preset runs and a saved high-beta draft in an isolated database. The two studio screenshots show configuration controls, not new completed campaigns.

## Screenshot index

| File in screenshots/ | Subject |
| --- | --- |
| 01-overview.png | Main research dashboard and passive design findings |
| 02-orbital-mechanics.png | Interactive orbit and mission parameters |
| 03-environmental-loads.png | Direct sunlight, albedo and infrared absorption |
| 04-component-temperatures.png | Baseline thermal network histories |
| 05-passive-optimization.png | Selected passive design and comparison |
| 06-battery-comparison.png | Final-orbit battery temperatures |
| 07-robustness.png | Selected design under 27 discrete cases |
| 08-comsol-verification.png | Execution and verification maturity by COMSOL level |
| 09-simulation-lab.png | Configuration and analytical orbital preview |
| 10-experiment-library.png | Saved experiments and normalized comparison |
| 11-parametric-studies.png | Conductance sweep configuration |
| 12-optimization-studio.png | Bounded two-variable grid search configuration |

## Slide alt text and sources

1. **Passive heating result.** A 3U spacecraft from the TANIT viewer accompanies a 29.47 K increase in predicted minimum battery temperature. No heater power was added.
2. **Orbit and heating.** The 500 km, zero-beta orbit has a period of 94.47 minutes and a 35.69-minute eclipse. Direct solar heating stops in shadow while Earth infrared absorption continues.
3. **Battery diagnosis.** Six exterior panels and three components exchange heat through the structure. The final baseline battery range is −7.77 to −3.11 °C, entirely below the assumed 0 °C lower limit.
4. **Comparison.** Lower battery-to-structure conductance and lower side emissivity raise the simulated battery minimum to 21.70 °C. Peak-to-peak swing falls from 4.66 K to 1.49 K.
5. **Discrete scenarios.** Three grids show all 27 combinations of battery dissipation, battery conductance and environmental heating. All met the screening criteria. The worst thermal margin was 9.57 K.
6. **COMSOL baseline.** Matched orbit 10 shows a cold battery in the Python node and COMSOL spatial mean. The local minimum reached −9.83 °C. The 35,475-element Level C assessment is complete, with preliminary quantitative accuracy.
7. **Simulation Lab.** The interface shows mission configuration and orbit preview. Users can run the Python solver and inspect results separately from the reference research.

Slides use TANIT's own SVG wordmark, Inter and JetBrains Mono. The spacecraft, orbital view, thermal network and Lab come from the running application. The publication charts are drawn from the scientific samples in frontend/public/mission.json. The source fields include curves.loads, curves.base, curves.best, curves.matched, original, nominal, cases, levelC and levelCTetrahedra. Plots show the actual profiles without fitted curves. The COMSOL comparison uses archived component averages, with the coldest point reported separately.

## Scientific scope

The passive design is a selected numerical candidate. The scenario count is not a reliability estimate. No manufacturer certification, experimental validation or global optimum is claimed. Level C confirms the baseline cold-limit violation qualitatively. Periodic convergence and mesh independence are unestablished for that study. Optimized 3D verification is outside the completed scope. No automated COMSOL execution, surrogate optimization or flight telemetry is presented.
