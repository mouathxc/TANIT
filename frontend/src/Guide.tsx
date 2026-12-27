import { LevelC } from './LevelC'
import { levelCDescription } from './mission'
import { useId, useState, useEffect } from 'react'
import { Info, Route, BookOpen, Search } from 'lucide-react'
import { fmt, human, type Mission } from './mission'
import { findings, glossary, type notes } from './learning'
import { panels } from './Panels'

type Actions = { m: Mission; start: () => void }
type Notes = ReturnType<typeof notes>
export function Intro({ m, start, read }: { read: () => void } & Actions) {
  const { limits, before, after, strategy } = findings(m)
  return (
    <details className="intro">
      <summary>Can a CubeSat keep its battery warm without a heater?</summary>
      <p>
        TANIT is a simulation study of heat flow in a small spacecraft. In
        vacuum, a satellite loses heat by radiation even when Earth blocks
        sunlight. If the battery gets too cold, it can fall outside its
        operating range.
      </p>
      <p>
        The baseline predicts <strong>{before}</strong>, below the assumed{' '}
        {limits.minimum} °C minimum. Reducing heat transfer to the structure and
        lowering side emissivity raises the predicted range to{' '}
        <strong>{after}</strong> without extra heater power. The selected design
        passed {strategy.accepted_scenarios} of {strategy.scenarios} discrete
        cases. It still needs 3D verification and physical testing.
      </p>
      <button onClick={start}>
        <Route />
        Start guided tour
      </button>
      <button onClick={read}>
        <BookOpen />
        Research methodology
      </button>
    </details>
  )
}

export function Explain({ note }: { note?: Notes[string] }) {
  const id = useId()
  const [dismissed, dismiss] = useState(false)
  if (!note) return null
  const [source, why, reading, limit, term] = note
  return (
    <details className="explain">
      <summary
        aria-describedby={id}
        onKeyDown={(e) => {
          if (e.key === 'Escape') {
            dismiss(true)
            e.preventDefault()
          }
        }}
        onFocus={() => dismiss(false)}
        onMouseEnter={() => dismiss(false)}
      >
        <Info aria-hidden="true" />
        How to Read This Chart
      </summary>
      <span className="hint" hidden={dismissed} role="tooltip" id={id}>
        {why}
      </span>
      <p>{why}</p>
      <p>
        <strong>What to notice</strong> · {reading}
      </p>
      <p>
        <strong>Scope</strong> · {limit}
      </p>
      <details>
        <summary>{term}</summary>
        <p>{glossary[term]}</p>
      </details>
      <small>Source · {source}</small>
    </details>
  )
}

function Glossary() {
  const [query, search] = useState('')
  useEffect(() => {
    const jump = () => {
      if (location.hash.startsWith('#term-')) {
        search('')
        requestAnimationFrame(() => {
          const term = document.getElementById(location.hash.slice(1))
          term?.focus({ preventScroll: true })
          term?.scrollIntoView({ block: 'center' })
        })
      }
    }
    window.addEventListener('hashchange', jump)
    return () => window.removeEventListener('hashchange', jump)
  }, [])
  const results = Object.entries(glossary).filter((row) =>
    row.join(' ').toLowerCase().includes(query.trim().toLowerCase()),
  )
  return (
    <section id="glossary">
      <h2>Glossary</h2>
      <label className="lookup">
        <Search />{' '}
        <input
          type="search"
          value={query}
          aria-label="Search glossary"
          placeholder="Find a term or definition"
          onChange={(e) => search(e.target.value)}
        />
      </label>
      <small role="status">{results.length} matching terms</small>
      <dl>
        {results.map(([term, meaning]) => (
          <div key={term}>
            <dt
              id={'term-' + term.toLowerCase().replaceAll(' ', '-')}
              tabIndex={-1}
            >
              {term}
            </dt>
            <dd>{meaning}</dd>
          </div>
        ))}
      </dl>
    </section>
  )
}

function HeatDiagram() {
  return (
    <figure>
      <svg
        viewBox="0 0 430 190"
        role="img"
        aria-label="Solar and Earth energy enter the panels. Conductive links connect the panels to the structure and battery. The surface radiates heat to space."
      >
        <defs>
          <marker
            id="arrow"
            viewBox="0 0 8 8"
            refX="7"
            refY="4"
            markerWidth="6"
            markerHeight="6"
            orient="auto-start-reverse"
          >
            <path fill="#77dfff" d="M0 0L8 4L0 8Z" />
          </marker>
        </defs>
        <circle cx="42" cy="41" r="18" fill="#ffbe62" />
        <circle cx="42" cy="133" r="28" fill="#185f9c" stroke="#83dcff" />
        <rect
          x="143"
          y="39"
          width="173"
          height="121"
          rx="9"
          fill="#102a47"
          stroke="#6ccefe"
        />
        <rect x="158" y="51" width="143" height="31" rx="4" fill="#295478" />
        <rect x="176" y="115" width="108" height="31" rx="5" fill="#276564" />
        <path
          stroke="#77dfff"
          strokeWidth="2"
          fill="none"
          markerEnd="url(#arrow)"
          d="M67 41L139 63M76 133L139 111M317 72L389 42"
        />
        <path
          stroke="#77dfff"
          strokeWidth="2"
          markerStart="url(#arrow)"
          markerEnd="url(#arrow)"
          d="M230 85V112"
        />
        <g fill="#eef7ff" textAnchor="middle" fontSize="13">
          <text x="42" y="78">
            Sun
          </text>
          <text x="42" y="138">
            Earth
          </text>
          <text x="106" y="153">
            IR + albedo
          </text>
          <text x="230" y="28">
            Outer panels
          </text>
          <text x="230" y="71">
            Structure
          </text>
          <text x="230" y="135">
            Battery
          </text>
          <text x="368" y="28">
            To space
          </text>
          <text x="230" y="180">
            Internal heat → stored energy or radiation
          </text>
        </g>
      </svg>
      <figcaption>
        Heat paths in the baseline model. The double arrow represents
        conduction, which can reverse as temperatures change. Schematic, not to
        scale.
      </figcaption>
    </figure>
  )
}

export default function Guide({
  m,
  start,
  open,
  info,
}: { open: (page: number) => void; info: Notes } & Actions) {
  const { orbit, spacecraft } = m.configs.baseline
  const { before, after, strategy, limits } = findings(m)
  const [time, set] = useState(0)
  const plot = (page: number, title: string) => {
    const item = panels(m, page, time, set).find(([name]) => name === title)!
    return (
      <div className="study-plot">
        <h3>{title}</h3>
        {item[1]}
        <Explain note={info[title]} />
      </div>
    )
  }
  return (
    <div className="guide">
      <nav aria-label="Report sections">
        {[
          'Mission',
          'Orbit',
          'Heat',
          'Models',
          'Design',
          'Verification',
          'Conclusions',
          'Glossary',
          'References',
        ].map((t) => (
          <a key={t} href={'#' + t.toLowerCase()}>
            {t}
          </a>
        ))}
      </nav>
      <section id="mission">
        <h2>Why study a cold battery?</h2>
        <p>
          A CubeSat must keep operating as it moves between sunlight and
          darkness. Its small size limits how much energy it can store. A heater
          can compensate for heat loss, but it also draws power. TANIT
          investigates whether a mounting change and a surface treatment could
          keep the battery within range without that demand.
        </p>
        <ol className="path" aria-label="Study methodology">
          {[
            'Define orbit',
            'Compute heat loads',
            'Solve temperatures',
            'Screen designs',
            'Check evidence',
          ].map((t) => (
            <li key={t}>{t}</li>
          ))}
        </ol>
        <h3>Mission definition</h3>
        <p>
          The modeled 3U body measures{' '}
          {Object.values(spacecraft.dimensions)
            .map((n) => n * 1000)
            .join(' × ')}{' '}
          mm, weighs {spacecraft.mass} kg and dissipates{' '}
          {spacecraft.internal_power} W internally. In{' '}
          <a href="#term-nadir-pointing">nadir pointing</a>, its +Z face points
          toward Earth and +X along its direction of travel. The assumed battery
          range is {limits.minimum} to {limits.maximum} °C. Actual hardware
          limits need manufacturer data.
        </p>
        <button onClick={start}>
          <Route />
          Start guided tour
        </button>
      </section>
      <section id="orbit">
        <h2>Orbital mechanics and eclipse</h2>
        <p>
          At {orbit.altitude / 1000} km altitude and {orbit.inclination_deg}°
          inclination, the spacecraft completes a circle in {fmt(m.period / 60)}{' '}
          minutes. The Sun lies at a beta angle of {orbit.beta_angle_deg}°
          relative to the orbital plane. Earth interrupts direct heating for{' '}
          {fmt(m.eclipse / 60)} minutes each revolution.
        </p>
        <details>
          <summary>Circular motion and shadow geometry</summary>
          <code>r = R + h · v = √(μ/r) · P = 2π√(r³/μ)</code>
          <p>
            R is Earth’s radius, h altitude and μ Earth’s gravitational
            parameter. The computed speed is {fmt(m.velocity / 1000, 3)} km/s.
            In the cylindrical approximation a position is eclipsed if it is
            behind Earth relative to the Sun and its perpendicular distance from
            the Sun–Earth axis is less than R.
          </p>
        </details>
        {plot(1, 'Eclipse timeline')}
        <button onClick={() => open(1)}>Explore the 3D orbit →</button>
      </section>
      <section id="heat">
        <h2>Where the heat comes from</h2>
        <p>
          The panels absorb direct sunlight, reflected sunlight from Earth and
          Earth’s infrared emission. In vacuum there is no surrounding air to
          carry heat away. Panels emit radiation, while solid connections
          redistribute heat inside the satellite.
        </p>
        <HeatDiagram />
        <details>
          <summary>Absorbed sunlight and radiation</summary>
          <code>Qsolar = α A S max(0, n · s) in sunlight</code>
          <p>
            α is solar absorptivity, A face area, S solar irradiance and n · s
            the cosine between the outward normal and Sun direction. Eclipse
            sets direct power to zero. The environment module integrates diffuse
            Earth contributions separately.
          </p>
          <code>Qrad = ε σ A (T⁴ − Tspace⁴)</code>
          <p>
            Use absolute temperature in kelvin. Emissivity ε scales outgoing
            radiation, and σ is the Stefan–Boltzmann constant. This model also
            uses ε to absorb Earth infrared.
          </p>
        </details>
        {plot(2, 'Absorbed environment')}
      </section>
      <section id="models">
        <h2>From one temperature to ten</h2>
        <p>
          The single-node model treats the whole spacecraft as one heat store.
          Its average can conceal a cold battery. The network represents six
          panels, structure, battery, electronics and payload separately. Their
          different heat capacities and conductive paths shape the response.
        </p>
        <details>
          <summary>Transient energy equation and numerical method</summary>
          <code>
            mᵢ cᵢ dTᵢ/dt = Qenv,i + Qinternal,i + Σⱼ Gᵢⱼ (Tⱼ − Tᵢ) − Qrad,i
          </code>
          <p>
            Mass times specific heat gives thermal capacitance in J/K.
            Conductance G in W/K multiplies the difference between connected
            nodes. Each exchange cancels in the total spacecraft balance. For
            one node the exchange sum disappears. Python integrates these
            equations with RK45 and compares successive cycles at matching
            phases.
          </p>
        </details>
        <h3>The baseline battery stays too cold</h3>
        <p>
          The final orbit spans {before}. Even its warmest point falls{' '}
          {fmt(limits.minimum - m.original.battery_maximum_C)} K short of the
          assumed minimum. Compare the upper curve to see the selected design.
        </p>
        {plot(2, 'Battery · final orbits')}
        <button onClick={() => open(2)}>Inspect the thermal network →</button>
      </section>
      <section id="design">
        <h2>Which passive changes help?</h2>
        <p>
          First, vary one property at a time. Of {m.sensitivity.length}{' '}
          variables, {human(m.sensitivity[0].parameter).toLowerCase()} and{' '}
          {human(m.sensitivity[1].parameter).toLowerCase()} produce the two
          largest changes in minimum battery temperature. Next, vary both
          together. Of {m.grid.length} combinations,{' '}
          {m.grid.filter((d) => d.accepted).length} passed screening.
        </p>
        <details>
          <summary>Design-space criteria and thermal margin</summary>
          <code>Margin = min(Tmin − lower limit, upper limit − Tmax)</code>
          <p>
            The smallest <a href="#term-thermal-margin">thermal margin</a>{' '}
            across components determines the limiting case. The grid also checks
            convergence, energy error and a battery target stricter than the
            lower operating limit. A finite grid can miss better solutions
            between samples.
          </p>
        </details>
        {plot(3, 'Design space')}
        <h3>Robustness and selected design</h3>
        <p>
          Small design changes leave less protection against cold. Minimizing
          battery cycling can allow overheating. The maximum-margin candidate
          reduces battery coupling from {m.original.battery_conductance} to{' '}
          {fmt(m.nominal.battery_conductance, 5)} W/K and side emissivity from{' '}
          {m.original.side_emissivity} to {fmt(m.nominal.side_emissivity, 5)}. A
          weaker link slows heat loss from a warm battery. Lower emissivity
          reduces heat radiated by the panels.
        </p>
        <p>
          Across {m.cases.length} tests of three candidates, the study varied
          battery power, environmental heating and mounting conductance. The
          selected candidate passed {strategy.accepted_scenarios}/
          {strategy.scenarios} combinations with a worst margin of{' '}
          {fmt(strategy.worst_thermal_margin_K)} K. The cases have no
          probability weights.
        </p>
        <button onClick={() => open(3)}>
          Compare candidates and scenarios →
        </button>
      </section>
      <section id="verification">
        <h2>What COMSOL confirms</h2>
        <p>
          <strong>Level A</strong> compares equivalent homogeneous models. A{' '}
          <a href="#term-rmse">root mean square difference</a> of{' '}
          {fmt(m.errors.rmse_K, 6)} K supports numerical agreement under shared
          assumptions.
        </p>
        <p>
          <strong>Level B</strong> uses a hollow aluminium shell. Its smaller
          heat capacity and absence of internal heat generation change the
          cycle. It reaches periodic convergence, but mesh independence is still
          open.
        </p>
        <LevelC m={m} />
        <p>{levelCDescription}</p>
        {plot(4, 'Level C · battery')}
        <button onClick={() => open(4)}>Inspect numerical comparisons →</button>
      </section>
      <section id="conclusions">
        <h2>Engineering conclusions and limits</h2>
        <p>
          The selected passive changes move the predicted battery range from{' '}
          {before} to {after} with{' '}
          {m.configs.optimized_design.nominal_performance.additional_heating_W}{' '}
          W of additional heating. This is a candidate for further study. The
          sampled design space cannot establish a global optimum or statistical
          reliability.
        </p>
        <p>
          The model assumes a fixed circular orbit, constant internal
          dissipation and preliminary surface and contact properties. Operating
          limits are illustrative. Numerical comparisons provide no experimental
          validation.
        </p>
        <h3>Future work</h3>
        <p>
          Additional COMSOL simulations are deferred to future research. Future
          studies could extend the baseline to periodic convergence, test mesh
          and time-step sensitivity and reconcile component differences. Confirm
          material and mounting feasibility, obtain certified limits and model
          hot and cold mission cases. Future work could assess the selected
          design in COMSOL before thermal-vacuum testing.
        </p>
      </section>
      <section>
        <h2>Run your own experiment</h2>
        <p>
          In Simulation Lab, start from a preset. The orbit preview is
          analytical. Run Simulation computes new heat loads and integrates
          temperatures. Compare final orbits at the same orbital phase and check
          convergence before interpreting a margin. A negative margin means an
          assumed limit was exceeded. Lab predictions never inherit the research
          verification status.
        </p>
        <details>
          <summary>From a draft to a sensitivity study</summary>
          <p>
            Save inputs in Experiment Library and compare the last orbit of each
            run. A shorter orbit has less elapsed time at the same phase. In
            Parametric Studies, vary one input to isolate its effect or cross
            two axes to see interactions. In Optimization Studio, a Pareto point
            trades battery swing against worst margin. A deterministic
            uncertainty grid tests only its listed scenarios.
          </p>
          <p>
            High-Fidelity COMSOL exports absorbed fluxes. Apply them once in a
            separate model copy. An imported average checks the shape of a
            temperature curve. It cannot certify mesh independence or
            experimental agreement.
          </p>
        </details>
        <button onClick={() => open(6)}>Open Simulation Lab</button>
      </section>
      <Glossary />
      <section id="references">
        <h2>References and reproducibility</h2>
        <p>
          All reported results come from this project. The source snapshot lists
          input files and their export-time SHA-256 hashes. It cannot recover
          missing historical run metadata.
        </p>
        <ul>
          <li>
            Mission and materials — config/baseline.yaml, materials.yaml and
            thermal_network.yaml.
          </li>
          <li>
            Geometry and fluxes — src/orbit.py, solar.py, attitude.py and
            environment.py.
          </li>
          <li>
            Energy balances — src/thermal.py and thermal_network.py. See
            Progress.md for numerical history.
          </li>
          <li>
            Screening — src/optimization.py, config/optimization.yaml and
            optimized_design.yaml.
          </li>
          <li>
            Comparisons — compare_comsol.py, compare_level_ab_20orbits.py,
            verify_level_c.py and compare_level_c_python.py.
          </li>
        </ul>
        <a download href="./mission.json">
          Download results and provenance ↓
        </a>
        <details>
          <summary>Snapshot file manifest</summary>
          {Object.keys(m.sources).map((path) => (
            <code key={path}>{path}</code>
          ))}
        </details>
      </section>
    </div>
  )
}
