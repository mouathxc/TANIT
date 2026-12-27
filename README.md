# TANIT — Orbital Thermal Intelligence

![TANIT orbital symbol](frontend/public/tanit.svg)

**Research title · CubeSat Thermal Engineering**

TANIT takes its name from ancient Carthaginian heritage, connecting Tunisian cultural identity with contemporary aerospace engineering. The tilted ring and satellite in the emblem are graphic elements. The dashboard computes the simulated inclination from the mission configuration.

Developed by Mouath Chouchane

Mouath Chouchane's personal engineering research project investigates whether passive changes can keep a nadir-pointing 3U CubeSat battery inside illustrative operating limits without adding heater power. The workstation displays saved model outputs. No telemetry service, solver or COMSOL installation is needed to view a prepared snapshot.

## Interactive Simulation Lab

Run `.\Start-Tanit.ps1 -Rebuild` from PowerShell and visit http://127.0.0.1:8765/. The [local platform guide](backend/README.md) covers installation, API endpoints, bounded studies, uncertainty screening, verification and manual COMSOL exchange. Python predictions and saved drafts live separately from the research snapshot.

## Explore the research

On launch, the eight-second startup animation runs while TANIT loads the workspace. Use **Skip Intro** or Escape to continue when the data is ready. **Help → Replay Startup** returns to your current view.

Open **Overview** for the battery question and the baseline and selected temperature ranges. **Help → Guided tour** starts a seven-step walkthrough from the mission definition to the limits of the evidence. **Research & Guide** in the sidebar contains the illustrated heat paths, equations, an interactive comparison of the designs, a searchable glossary and the file manifest. Expand **How to Read This Chart** beneath a plot to see its physical meaning, result, limitations and source.

## Launch from PowerShell

From the repository root on the development machine, run the following commands. Skip the export for a frontend-only launch with an existing snapshot.

```powershell
.\.venv\Scripts\python.exe export_dashboard.py
Set-Location frontend
npm.cmd run dev
```

Open the URL printed by Vite. Reuse the running instance if Vite reports a project lock. On a new machine, install Python 3.12 and a recent Node.js with TypeScript stripping (tested with Node 26). Install dependencies once before the steps above.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
npm.cmd ci --prefix frontend
```

Use NumPy 2 or newer for the engine's trapezoidal integration. Python requirements are unpinned. The frontend has an npm lockfile. See [dashboard instructions](frontend/README.md) for controls and browser tests.

## Model

The baseline is a 4 kg body measuring 100 × 100 × 340 mm in a circular 500 km orbit at 51.6° inclination and zero solar beta. Constant internal dissipation is 5 W. The orbit module evaluates radius r = R + h, speed v = √(μ/r) and period P = 2π√(r³/μ). Inertial position at angle u = 2πt/P is r(cos u, sin u cos i, sin u sin i). Body +X follows velocity, +Y opposes the orbit normal and +Z points to nadir.

The solar model uses a cylindrical shadow. For a face of area A and unit normal n, absorbed direct sunlight is α A S max(0, n·s) outside eclipse and zero in shadow. The Earth model integrates diffuse reflected sunlight and infrared emission. The single-node balance and the ten-node network use the same conservation principle in kelvin.

```text
mᵢ cᵢ dTᵢ/dt = Qenv,i + Qinternal,i + Σⱼ Gᵢⱼ(Tⱼ − Tᵢ) − εᵢ σ Aᵢ(Tᵢ⁴ − Tspace⁴)
```

The network separates six panels, structure, battery, electronics and payload. Internal conduction exchanges cancel in the whole-system balance. SciPy RK45 integrates the transient. Periodic convergence compares temperatures at corresponding phases of successive orbits against 0.01 K. The network verification CSV reports a 0.00307% relative energy error.

## Evidence and interpretation

| Comparison | Recorded outcome | Scope |
| --- | --- | --- |
| Level A homogeneous body | 0.002475 K RMS difference from Python | Numerical cross-check |
| Level B hollow enclosure | 0.000202 K periodic error on common orbit 19 | Mesh independence remains open |
| Level C components | Completed — Preliminary 3D Thermal Assessment | Baseline battery overcooling confirmed qualitatively |
| Selected passive design | Nominal battery 21.70 to 23.19 °C, no additional heating | Python only |

### COMSOL Level C · Completed — Preliminary 3D Thermal Assessment

COMSOL Level C provides a completed three-dimensional component-level thermal assessment of the baseline CubeSat. The model confirms the battery overcooling problem identified by the Python thermal network. Further periodic convergence and discretization studies would be required to establish quantitative predictive accuracy.

The archived baseline finite-element model integrates the battery, electronics and payload. Its 35,475 tetrahedra resolve component temperature distributions over ten orbital periods. On orbit 10 the battery reached −9.83 °C locally against an assumed 0 °C minimum. Peak simultaneous spatial spreads were 8.68 K in the battery, 5.49 K in the electronics and 2.50 K in the payload.

| Criterion | Finding |
| --- | --- |
| Simulation execution | Completed |
| Component-level thermal assessment | Completed |
| Qualitative Python–COMSOL agreement | Achieved for all three component thermal classifications |
| Periodic convergence | Not achieved within the simulated duration |
| Mesh independence | Not established |
| Optimized 3D design verification | Outside the current completed scope |
| Experimental validation | Not performed |

<details>
<summary>Numerical limitations and provenance</summary>

For battery, electronics and payload respectively, periodic errors were 0.12284, 0.05714 and 0.05628 K against 0.01 K. Matched-orbit RMSE between the Python node and COMSOL spatial mean was 2.76, 4.99 and 1.15 K. See [component results](results/level_c/level_c_summary.csv), [matched comparisons](results/level_c_comparison/matched_orbit_summary.csv) and the four-node tetrahedron block in mesh1.mphbin inside comsol/CubeSat_Level_C.mph.

</details>

### Comparison notes

Level A's 20-orbit average export starts at 13,370 s. Earlier entries in the comparison CSV can reflect extrapolated endpoints. The dashboard requires two complete periods of average, maximum and minimum data and therefore starts the Level A periodic plot at orbit 5. Level C overlays use matched orbit 10, separate from the converged Python baseline. A node temperature and a spatial extreme have different meanings.

The baseline battery ranges from −7.77 to −3.11 °C under a provisional 0 to 45 °C criterion. Six one-variable sweeps (42 cases) informed a two-variable grid (100 points). The 48 accepted designs satisfy additional screening beyond component limits. Three candidates were screened across 27 combinations each of battery dissipation, environmental input and battery coupling. These 223 evaluations include 81 robustness cases. The maximum-margin candidate uses 0.07333 W/K battery conductance and 0.52222 side emissivity. Its 27 accepted cases have a worst minimum margin of 9.57 K. This discrete result cannot establish statistical reliability or global optimality.

## Reproducibility and provenance

- The engine lives in `src/`. Existing entry points cover illumination, environment, single and multi-node models, COMSOL preparation and comparisons, sensitivity, grid search and robustness. Some scripts write directly to existing output names. Archive source runs before starting a new study.
- `export_dashboard.py` reads five YAML files, saved CSVs under `results/` and the first data samples of six COMSOL A/B exports. It never calls a thermal solver. It checks columns, finite values, ordered times, orbit coverage, eclipse masks, selected parameters, extrema, sweep ranges, grid completeness and scenario summaries before replacing `frontend/public/mission.json`.
- The JSON contains units, configuration copies and a `sources` dictionary of relative paths and SHA-256 hashes. These identify files at export time. Historical CSVs lack complete run manifests, so the hashes cannot establish which configuration originally generated every file.
- Git ignores most generated results and raw COMSOL files. Preserve the local archive. For another machine, transfer the snapshot for viewing or restore the files listed in its manifest at their relative paths before re-exporting. An incomplete archive should fail export. A failed export leaves the last snapshot intact.
- Run `.\.venv\Scripts\python.exe -m pytest -q` from the root. The snapshot regression test requires that archive. No large optimization sweep or COMSOL job is part of export or testing.

## Research still needed

Additional COMSOL simulations are deferred to future research. Future studies could extend the baseline to periodic convergence, perform independent mesh and time-step studies and reconcile component biases. Establish realizable coating and contact properties, manufacturer limits, duty cycles and mission hot/cold cases. Verify the selected design in 3D before thermal-vacuum testing. Future runs should record dependency versions, model revisions, inputs and outputs together.

See [progress](Progress.md) and the [interface reference review](frontend/REFERENCES.md).
