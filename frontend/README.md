# TANIT — Orbital Thermal Intelligence

Developed by Mouath Chouchane

The CubeSat Thermal Engineering workstation uses [the standalone symbol](public/tanit.svg) for its favicon and [the full wordmark](public/tanit-wordmark.svg) in the dashboard. Both assets are self-contained SVGs. The 32° tilt is a brand detail, independent of scientific orbit parameters.

React, TypeScript and Vite display the local mission snapshot. Follow [setup and export](../README.md) first. No API server is required.

## Operating the dashboard

Use the sidebar to switch among the overview, orbit, thermal, optimization and verification views. Collapse it to an icon rail or open it from the upper-left button on phones. Layout toggles visibility, offers earlier/later controls for touch, switches widths on larger screens and restores defaults. Drag only by the grip or focus it and press Left or Right. Order, visibility and width are saved per view in local storage where available.

Playback uses elapsed animation-frame time, with 120× as the original fast preview and 0.25×, 0.5×, 1×, 2×, 5× and 10× for inspection. The speed is model seconds per wall second. The thin marks below the track indicate eclipse. Hidden tabs suspend the clock. Seeking pauses playback. Restart returns to the start of the selected interval. Loop repeats it. Show full history includes the transient. Returning to the final orbit retains the phase.

The research clock follows the baseline network. Phase plots, including archived final-orbit and matched-orbit comparisons, show the corresponding phase of their own recorded orbit. They do not become transient data when the clock changes. Full histories use elapsed seconds and hide their cursor outside the available interval. Repeated environmental loads use the first representative orbit. The Lab clock follows the selected case. Library comparisons follow its normalized phase, and compatible imported comparisons follow its elapsed seconds. Imported tables alone do not establish a mission period. In older Lab records without eclipse metadata, the shadow indicator is unavailable.

Clock motion and orbital geometry are continuous. Numerical readouts and body-frame panel colors use the nearest computed sample. Conductive flow in W is the stored link conductance times the difference of its endpoint temperatures in K. Lab link overrides come from the evaluated case. The angular orientation in the orbit scene follows the nadir frame. The optional spin control on the standalone spacecraft is for inspection. The thermal network is available only for ten-node histories.

Help → Graph animations switches graph motion across the workspace. Reduced motion overrides that preference. Digit entrances reveal the recorded number without counting through imaginary measurements. Plotly.react updates actual traces, while a separate cursor follows Plotly's rendered axes. This avoids interpolating solver traces with Plotly.animate or resetting the viewport every frame. The cursor adapter depends on Plotly's internal axis geometry and needs checking on library upgrades. SVG CSV exports retain the source units. Plotly Chart CSV uses the displayed series and units. The Library history export retains all original solver samples.

- Rotate and zoom the Earth. The orbit shares the physical Earth radius scale. The marker is enlarged. The dashed line reveals the obscured path. The Sun direction derives from beta and inclination. The sphere has an illustrative inertial grid. No epoch or Earth rotation model is supplied for geographic ground tracks.
- The separate spacecraft view is illustrative and spins for inspection. Select a face by clicking or using the selector. Thermal mode maps the closest baseline sample to a fixed color scale spanning all six panels over that orbit. Panel values come from the network, not a spatial finite-element mesh.
- Toggle traces with the legend. Hover for samples, zoom and pan with the chart controls, and export visible samples or SVG. Expand an individual panel with the corner button. Escape closes the dialog. Expanded panels mount a separate view, so local chart zoom and camera state reset.
- The optimization grid reports minimum component margin. Focus or point to a cell for parameter values. The matrix shows all scenario margins for one strategy at a time. Use Worst margin to locate the limiting combination.
- The verification view separates a lumped numerical comparison, an enclosure comparison and Level C (Completed — Preliminary 3D Thermal Assessment). Download Source snapshot to inspect the underlying columns and file hashes.

## Startup

Every full launch and refresh begins with a navy HTML startup surface. The dashboard stays inert until the workspace is available and the introduction ends. The thin bar shows elapsed intro time only. The eight-second presentation reveals the brand over two seconds, moves through initialization and preparation, and crossfades during the last second if resources are available. Skip Intro and Escape bypass the remaining animation. A delayed response keeps the status visible. No progress percentage or verification result is inferred from elapsed time.

Reduced motion suppresses animations and automatically continues when ready. Help → Replay Startup explicitly shows the sequence again (static with reduced motion). Playback pauses during replay and returns to the same simulated time. Navigation never starts a new intro. First-visit onboarding follows startup.

## Learning controls

- The first visit opens the seven-step tour. Next and Previous or the right and left arrow keys move between steps. Escape or Skip dismisses it. Finish and Skip are remembered on the current browser. Use Help → Guided tour in the page header to restart. If local storage is unavailable, launch manually. The tour pauses playback and temporarily reveals hidden targets without editing the saved layout.
- The sidebar's Research & Guide view links chapters to the working scientific pages. Open the mathematical details with Enter or Space. Search the glossary by term or definition. Links in the report jump to the relevant entry.
- Focus the chart sample slider with Tab. Arrows inspect adjacent samples and Home or End moves to the first or last visible point. In a matrix, Tab enters one cell and arrow keys move between cells. Chart explanations include a short inline glossary definition and file references relative to results/ unless another directory is specified.
- The explanations describe the supplied research run. Review interpretations if replacing the case with new simulations. The guide and tour read the same snapshot as the dashboard.

## Quality checks

Run these commands in this folder after export.

```powershell
node --test mission.test.mjs
npm.cmd run lint
npm.cmd run build
npm.cmd run preview
```

The optional production smoke test uses a locally installed Playwright with Chromium. Set `PLAYWRIGHT_PATH` to its absolute package folder if outside this project, then run `node dashboard.smoke.mjs` after building. It starts a loopback preview, checks startup, reduced motion, failure recovery, credits, desktop and mobile layouts, exercises controls and closes its own server. Set `QA_SCREENSHOTS=1` only when the repository's ignored .checkpoints directory exists.

## Implementation

- `mission.ts` describes the snapshot contract and provides the nearest-sample and ordering functions.
- `App.tsx` loads and validates the snapshot alongside the dashboard module and waits for font requests to settle. The startup controller in src/startup.ts coordinates the presentation with the HTML startup surface. Retry requests the resources again after a failure. `Dashboard.tsx` owns simulation time, navigation, storage and widgets. `Panels.tsx` selects data for each view. `Analysis.tsx` handles categorical and matrix views.
- `Chart.tsx` draws SVG paths without a plotting runtime. `Scene.tsx` uses lazy-loaded React Three Fiber and Drei. Vite flags the shared Three.js chunk at about 925 kB before gzip. Numeric panels can still run without WebGL 2.
- The active styles in `index.css` fix blur at 8 px, opacity at 12%, saturation at 110%, top edge lighting at 80% and radius at 29 px. Prior appearance settings are disconnected. The starfield, spacecraft spin and CSS transitions respect reduced motion at initial load.

## Reading the visual hierarchy

The Overview compares the baseline and selected final orbits. The leading value subtracts the baseline minimum from the selected minimum in kelvin. Swing reduction is 100 × (1 − selected swing / baseline swing), where swing is the maximum minus minimum. Scenario acceptance and extra heating come from the selected strategy and design. The campaign count combines ranked variables × configured sweep samples, grid rows and scenario rows. The supplied archive contains 42, 100 and 81 evaluations respectively. Check the sweep length against the raw CSV if importing a different run.

Blue identifies the selected battery trace and the dashed rose trace shows the baseline cold violation. Dots mark the minimum of each visible profile when it lies inside the displayed time range. The lower limit is shown by default. Toggle the upper limit in the legend to include it in the scale. The simulation clock never changes the headline findings.

The type scale and semantic colors are in src/hierarchy.css. The metric components in src/Metrics.tsx render findings and page summaries. The smoke suite exercises all views at 390, 1024 and 1460 px, including text contrast against a navy reference, keyboard tooltips, chart limits and layout persistence. These checks do not constitute a WCAG audit.

The Level C panel separates completed execution and qualitative agreement from periodic convergence, mesh independence, optimized-design scope and experimental validation. Expand the verification details for component extrema, spreads and matched errors. Snapshot export reads the tetrahedron count from mesh1.mphbin in the archived CubeSat_Level_C.mph and hashes only that mesh member. Further simulations are deferred.

## Simulation Lab

See the [local platform guide](../backend/README.md) for the Python API and Windows launcher. The Lab loads Plotly on demand and requires /api. The six static research pages continue to work independently.
