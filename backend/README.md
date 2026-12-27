# TANIT Simulation Lab

## Windows start

Run from the repository root in PowerShell. This machine already has the dependencies. To set up a clean environment with Python 3.12 and Node matching frontend/package.json, create .venv, install requirements.txt and run npm.cmd --prefix frontend ci.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
npm.cmd --prefix frontend ci
.\Start-Tanit.ps1 -Rebuild
```

Open http://127.0.0.1:8765/ and select Simulation Lab. Use Ctrl+C to stop. Later starts can omit -Rebuild. The launcher serves the production frontend and API in one process. The same startup without the launcher is

```powershell
npm.cmd --prefix frontend run build
.\.venv\Scripts\python.exe -m uvicorn backend.main:local --factory --host 127.0.0.1 --port 8765 --workers 1
```

For hot frontend development keep that API running and use a second terminal with `npm.cmd --prefix frontend run dev -- --host 127.0.0.1`. Vite forwards /api to loopback port 8765. The frontend can also be served alone from frontend/dist for offline research. The Lab then shows an offline message.

## First experiment

1. Select the baseline or passive design and name the draft. The optical settings cover four lateral faces and two end faces. The network distributes total power to the battery, electronics and payload in the original proportions. The single node uses bulk specific heat and cannot predict component temperatures.
2. Inspect the analytical circular orbit. Beta is independent of inclination in this model. The spacecraft stays nadir pointing. Mass, node layout, dimensions and face links are fixed. The model omits internal radiation, detailed contacts and variable properties.
3. Run Simulation. A worker regenerates a periodic environment on 600 intervals using the existing Earth disk quadrature, direct illumination and cylindrical shadow. RK45 uses the requested maximum step and reports evenly spaced samples at or below this spacing. Convergence requires at least two orbits and a maximum pointwise change below the configured tolerance after the minimum count. The maximum is a hard orbit cap. Completion alone says nothing about convergence.
4. Check the signed integrated net input minus stored energy and its absolute percentage of incoming energy. Inspect the last orbit for operating margins, then play its stored history. Solar, albedo and infrared power are absorbed terms. Outgoing radiation is plotted positive. Internal conduction cancels for whole-spacecraft balance. Limits are engineering assumptions.
5. Experiment Library compares 2–4 records. Each history uses nearest samples on 101 normalized final-orbit phases. A different period means a different elapsed time per phase. Check initial conditions and convergence. Missing reference quantities are explicitly omitted. JSON retains inputs, per-case outputs, UTC timestamps, engine and input hashes, package versions, warnings and notes. History and metrics CSV downloads share a one-based case number. Plotly's camera saves graphs.

## Search limits and interpretation

Use the mission draft as fixed parameters. Vary one or two quantities over linear or positive logarithmic ranges. Grid visits the Cartesian product. Latin hypercube stratifies a fixed budget. Differential evolution uses four designs, rand/1 mutation and binomial crossover. The small NSGA-II implementation uses non-dominated ranks, crowding distance, binary tournaments, arithmetic crossover and Gaussian mutation. Randomized designs use seed 42. These exploratory searches use existing NumPy and SciPy. No additional optimization library or surrogate is required.

Worst margin is the smallest distance to an assumed component limit over all discrete cases. Cycling uses the largest battery swing. Change sums absolute offsets from the draft divided by each search span. The violation penalty is the shortfall from required margin. Infeasibility takes priority in evolution. The feasible Pareto front compares margin and cycling. Use NSGA-II for multi-objective selection. Grid and Latin sampling evaluate all candidates before ranking. Very small budgets are for exploration only. No method proves global optimality. A deterministic uncertainty axis adds one full set of scenarios per design. The violation frequency is descriptive, with no probability or reliability interpretation.

Only identical orbit, optics, external flux and engine inputs reuse environmental loads within a job. Other jobs start cold. Each finished study evaluation is checkpointed. Cancel at the next load block or orbit. Reopen stopped studies and confirm resume on the same code, configuration files and packages. Deterministic replay checks the inputs of completed cases. A failure within a case requires that case to run again. A single run has no partial-orbit recovery.

One local worker, three queued or running jobs, 60 stored entries, 100 orbits per case, 24 evaluations and 300 total maximum orbits per campaign. More than five evaluations require confirmation. A 900-second per-attempt soft timeout is checked at progress boundaries. Start with two orbits per case for interface checks. Large studies can occupy a CPU core for minutes and use hundreds of MB in RAM, especially during JSON export or comparison. Keep disk space for SQLite and its transaction journal. Use one trusted loopback server only. There is no user authentication, remote job isolation, shared queue or public deployment support. The database defaults to .tanit-lab/lab.sqlite3. TANIT_LAB_DIR overrides the directory at server startup. Stop the service before backing it up.

## COMSOL 6.3 exchange

Detection checks the standard Windows batch and Java tool paths without launching either. On the development host COMSOL 6.3.0.290 is installed. MATLAB bridge files alone do not verify a licensed MATLAB installation. No Python bridge or batch entitlement was established. Without a verified license and a reviewed parameter, study and boundary map, automatic model copying, parameter changes, solving, monitoring and result extraction are disabled.

Export only from the intended mission draft. Choose A, B or C as a manifest target and 1–20 periods. The target label does not modify an MPH file. Extract into a new directory, use a separate model copy, check face IDs against the body axes and use inward absorbed heat flux once in W/m² with seconds. Check geometry, material, component power and time settings manually. Never multiply the fluxes by absorptivity a second time. For session-only comparison, import a spatial average with the exact two-column header Time (s),Temperature (K), optionally prefixed by COMSOL percent comments. Check the time origin and mission match. Nearest-sample RMSE requires full Python time coverage. An overlay does not establish convergence, verification or experimental accuracy.

## API and tests

Open http://127.0.0.1:8765/docs for generated schemas. The /api routes cover health, presets, validate, preview, jobs, studies, optimizations, experiments and comsol. Only UUIDs address saved records. No command or filesystem path is accepted. JSON requests are capped at 16 KiB except table imports (1 MiB request, 900 kB UI file). Startup marks interrupted jobs failed.

```powershell
.\.venv\Scripts\python.exe -B -m pytest tests -q -p no:cacheprovider
Set-Location frontend
node --test mission.test.mjs
npm.cmd run lint
npm.cmd run build
node dashboard.smoke.mjs
node lab.smoke.mjs
```

The browser suites need Playwright and Chromium. Set PLAYWRIGHT_PATH to an installed Playwright module if it is not resolvable locally. The Lab test uses an isolated temporary database, port 18765 and Vite preview. The reference test reads results/multinode_temperature.csv and requires 13 orbits, ≤ 0.000001 °C absolute error per saved sample and ≤ 0.001 J energy residual difference. No test launches COMSOL.

## Scientific progress

The job status response includes orbit_errors_K for the current case (beginning with the second completed orbit) and evaluations with each solved configuration, convergence flag and final-orbit statistics. The client polls approximately every 600 ms during computation. Short stages can finish between polls. A last completed result remains distinct from an active job. Partial uncertainty groups do not enter robustness, objective and Pareto summaries until all their scenarios are available. The first complete group can take several solves. Full temperature histories are presented for stored results. The additional eclipse_s field stores the analytical duration for playback. Existing records without this field remain readable.
