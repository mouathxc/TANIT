import { useState } from 'react'
import { fmt } from './mission'
import { units, type Config, type Job } from './labTypes'
import Plot from './ScientificPlot'
const variables = [
  'battery_conductance',
  'side_emissivity',
  'side_absorptivity',
  'electronics_conductance',
  'payload_conductance',
  'power_W',
  'altitude_km',
  'beta_deg',
  'solar_W_m2',
  'infrared_W_m2',
  'albedo',
]
type Axis = {
  parameter: string
  start: number
  stop: number
  points: number
  log: boolean
}
function axis(parameter: string, start: number, stop: number): Axis {
  return { parameter, start, stop, points: 2, log: false }
}
type Plan = {
  axes: Axis[]
  uncertainty: Axis | null
  algorithm: string
  budget: number
  objective: string
  required_margin_K: number
  require_convergence: boolean
}
function Bounds({ value: a, set }: { value: Axis; set: (a: Axis) => void }) {
  return (
    <div className="lab-row">
      <select
        aria-label="Parameter"
        value={a.parameter}
        onChange={(e) => set({ ...a, parameter: e.target.value })}
      >
        {variables.map((k) => (
          <option key={k} value={k}>
            {units(k)}
          </option>
        ))}
      </select>
      {(['start', 'stop', 'points'] as const).map((k) => (
        <label key={k}>
          {k}
          <input
            type="number"
            step="any"
            value={a[k]}
            onChange={(e) => set({ ...a, [k]: +e.target.value })}
          />
        </label>
      ))}
      <label>
        Log spacing
        <input
          type="checkbox"
          checked={a.log}
          onChange={() => set({ ...a, log: !a.log })}
        />
      </label>
    </div>
  )
}
export function Studio({
  opt,
  c,
  send,
  disabled,
}: {
  opt: boolean
  c: Config
  send: (s: string, b: object) => void
  disabled: boolean
}) {
  const [a, first] = useState(axis('battery_conductance', 0.1, 0.3)),
    [b, second] = useState(axis('side_emissivity', 0.45, 0.85)),
    [u, third] = useState(axis('power_W', 4, 6))
  const [two, pair] = useState(false),
    [robust, screen] = useState(false),
    [algorithm, method] = useState('Grid'),
    [objective, goal] = useState('Margin'),
    [budget, limit] = useState(8),
    [margin, target] = useState(0),
    [requireC, requirePeriodic] = useState(true)
  const axes = two ? [a, b] : [a]
  const n =
    (algorithm === 'Grid' ? a.points * (two ? b.points : 1) : budget) *
    (robust ? u.points : 1)
  const orbits = n * Number(c.maximum_orbits)
  return (
    <article>
      <h2>{opt ? 'Bounded design search' : 'Parametric study'}</h2>
      <p>
        Uses the named mission draft, its fixed inputs and component limits.
        Adjust maximum orbits in Advanced solver for larger grids. Short runs
        may remain transient.
      </p>
      {opt && (
        <div className="lab-row">
          <label>
            Search
            <select
              value={algorithm}
              onChange={(e) => {
                method(e.target.value)
                if (e.target.value === 'NSGA-II') goal('Pareto')
              }}
            >
              {[
                'Grid',
                'Latin hypercube',
                'Differential evolution',
                'NSGA-II',
              ].map((v) => (
                <option key={v}>{v}</option>
              ))}
            </select>
          </label>
          <label>
            Objective
            <select
              value={objective}
              disabled={algorithm === 'NSGA-II'}
              onChange={(e) => goal(e.target.value)}
            >
              {['Margin', 'Cycling', 'Change', 'Violation', 'Pareto'].map(
                (v) => (
                  <option key={v}>{v}</option>
                ),
              )}
            </select>
          </label>
          {algorithm !== 'Grid' && (
            <label>
              Design budget
              <input
                type="number"
                value={budget}
                onChange={(e) => limit(+e.target.value)}
              />
            </label>
          )}
        </div>
      )}
      <Bounds value={a} set={first} />
      <label>
        Second design variable
        <input type="checkbox" checked={two} onChange={() => pair(!two)} />
      </label>
      {two && <Bounds value={b} set={second} />}
      {opt && (
        <>
          <label>
            Deterministic uncertainty grid
            <input
              type="checkbox"
              checked={robust}
              onChange={() => screen(!robust)}
            />
          </label>
          {robust && <Bounds value={u} set={third} />}
        </>
      )}
      <label>
        Required component margin (K)
        <input
          type="number"
          value={margin}
          onChange={(e) => target(+e.target.value)}
        />
      </label>
      <label>
        Require periodic convergence for feasibility
        <input
          type="checkbox"
          checked={requireC}
          onChange={() => requirePeriodic(!requireC)}
        />
      </label>
      <p>
        Points apply to grid axes and uncertainty. Evolution uses at least 8
        designs. Log spacing needs positive bounds. Each uncertainty value adds
        a full solve per candidate.
      </p>
      <h3>
        {n} solves · up to {orbits} orbits
      </h3>
      <p>
        Network only · up to 24 evaluations and 300 total orbits. No automatic
        launches.
      </p>
      <button
        className="run"
        disabled={disabled || orbits > 300 || n > 24 || c.model !== 'network'}
        onClick={() => {
          if (
            n <= 5 ||
            confirm(
              'Launch ' +
                n +
                ' solver evaluations, up to ' +
                orbits +
                ' orbits?',
            )
          )
            send(opt ? 'optimizations' : 'studies', {
              plan: {
                axes,
                algorithm,
                budget,
                objective,
                required_margin_K: margin,
                require_convergence: requireC,
                uncertainty: robust ? u : null,
                confirmed: n > 5,
              },
            })
        }}
      >
        Run {opt ? 'optimization' : 'study'}
      </button>
    </article>
  )
}
export function StudyResults({
  record,
  pick,
}: {
  record: { job: Job; results: Job['evaluations'] }
  pick?: (i: number) => void
}) {
  const [metric, choose] = useState('margin')
  const p = record.job.study as unknown as Plan
  const [a, b] = p.axes
  const size = p.uncertainty?.points || 1
  const designs = Array.from(
    { length: Math.floor(record.results.length / size) },
    (_, i) => {
      const batch = record.results.slice(i * size, (i + 1) * size)
      const margins = batch.map((r) =>
        Math.min(...Object.values(r.stats).map((s) => s.margin_K ?? Infinity)),
      )
      const margin = Math.min(...margins),
        worst = i * size + margins.indexOf(margin)
      const config = batch[0].config
      const violations = margins.filter((v) => v < p.required_margin_K).length
      const periodic = batch.every((r) => r.converged)
      return {
        worst,
        margin,
        violations,
        periodic,
        ok: !violations && (!p.require_convergence || periodic),
        x: +config[a.parameter],
        y: b ? +config[b.parameter] : 0,
        swing: Math.max(...batch.map((r) => r.stats.battery.swing_K)),
        change: p.axes.reduce(
          (sum, k) =>
            sum +
            Math.abs(
              +config[k.parameter] - Number(record.job.config[k.parameter]),
            ) /
              (k.stop - k.start),
          0,
        ),
      }
    },
  )
  if (!designs.length) return <p>No complete candidate groups yet.</p>
  const pareto = designs
    .filter(
      (d) =>
        d.ok &&
        !designs.some(
          (o) =>
            o.ok &&
            o.margin >= d.margin &&
            o.swing <= d.swing &&
            (o.margin > d.margin || o.swing < d.swing),
        ),
    )
    .sort((x, y) => x.swing - y.swing)
  const values = designs.map((d) => (metric === 'margin' ? d.margin : d.swing))
  const best = designs.map((_, i) =>
    Math.max(...designs.slice(0, i + 1).map((d) => d.margin)),
  )
  const objective = designs.map((d) =>
    p.objective === 'Change'
      ? d.change
      : p.objective === 'Cycling'
        ? d.swing
        : p.objective === 'Violation'
          ? Math.max(0, p.required_margin_K - d.margin)
          : d.margin,
  )
  const order = [...designs].sort(
    (x, y) =>
      Number(y.ok) - Number(x.ok) ||
      (p.objective === 'Cycling'
        ? x.swing - y.swing
        : p.objective === 'Change'
          ? x.change - y.change
          : p.objective === 'Violation'
            ? x.violations - y.violations
            : y.margin - x.margin),
  )
  return (
    <article>
      <h2>
        {p.algorithm} · {p.objective}
      </h2>
      <p>
        Sampled candidates only. Margin is the worst component clearance across
        the discrete scenarios. Violation counts use the requested margin, not
        statistical reliability. A transient solution may change with additional
        orbits.
      </p>
      <select
        aria-label="Study output"
        value={metric}
        onChange={(e) => choose(e.target.value)}
      >
        <option value="margin">Worst margin</option>
        <option value="swing">Maximum battery cycling</option>
      </select>
      <Plot
        title="Sensitivity · evaluation order"
        x={designs.map((d) => d.x)}
        y={{ [metric]: values }}
        axis={units(a.parameter)}
        unit="K"
      />
      {b && p.algorithm === 'Grid' && (
        <>
          <h3>
            Feasibility map · {units(a.parameter)} rows × {units(b.parameter)}{' '}
            columns · shade fixed from −40 to 80 K
          </h3>
          <div style={{ overflowX: 'auto' }}>
            <div
              className="study-map"
              style={{
                display: 'grid',
                gridTemplateColumns:
                  'repeat(' + b.points + ',minmax(125px,1fr))',
              }}
            >
              {designs.map((d, i) => (
                <button
                  key={i}
                  disabled={!pick}
                  onClick={() => pick?.(d.worst)}
                  style={{
                    background:
                      'hsl(202 60% ' +
                      (15 +
                        28 * Math.max(0, Math.min(1, (values[i] + 40) / 120))) +
                      '%)',
                  }}
                >
                  {fmt(d.x, 3)} × {fmt(d.y, 3)}
                  <br />
                  {fmt(values[i])} K · {d.ok ? 'Pass' : 'Review'}
                </button>
              ))}
            </div>
          </div>
        </>
      )}
      <Plot
        title="Best observed margin · includes transient evaluations"
        x={designs.map((_, i) => i + 1)}
        y={{ Margin: best }}
        axis="Design number"
        unit="K"
      />
      <Plot
        title={p.objective + ' · completed designs'}
        axis="Design number"
        unit={p.objective === 'Change' ? 'Normalized distance' : 'K'}
        x={designs.map((_, i) => i + 1)}
        y={{
          [p.objective === 'Pareto' ? 'Margin' : p.objective]: objective,
          ...(p.objective === 'Pareto'
            ? { Cycling: designs.map((d) => d.swing) }
            : {}),
        }}
      />
      {pareto.length > 0 && (
        <Plot
          title="Sampled feasible Pareto front"
          x={pareto.map((d) => d.swing)}
          y={{ Margin: pareto.map((d) => d.margin) }}
          axis="Worst cycling (K)"
          unit="Margin (K)"
        />
      )}
      {p.algorithm === 'Grid' &&
        designs.length === p.axes.reduce((count, k) => count * k.points, 1) && (
          <Plot
            title="Tornado · mean change at axis endpoints"
            bar
            x={p.axes.map((v) => units(v.parameter))}
            y={Object.fromEntries(
              ['Lower', 'Upper'].map((label, k) => [
                label,
                p.axes.map((v, j) => {
                  const atBound = designs.flatMap((d, i) =>
                    Math.abs((j ? d.y : d.x) - (k ? v.stop : v.start)) < 1e-8
                      ? [values[i]]
                      : [],
                  )
                  return atBound.length
                    ? atBound.reduce((a, b) => a + b, 0) / atBound.length -
                        values.reduce((a, b) => a + b, 0) / values.length
                    : NaN
                }),
              ]),
            )}
            axis="Parameter"
            unit="Offset from grid mean (K)"
          />
        )}
      <h3>
        {pick
          ? 'Select a design to inspect its worst scenario'
          : 'Live · completed scenario groups'}
      </h3>
      {order.map((d) => (
        <p key={d.worst}>
          <button disabled={!pick} onClick={() => pick?.(d.worst)}>
            Case {d.worst + 1} · {fmt(d.x, 4)} {b ? '× ' + fmt(d.y, 4) : ''}
          </button>{' '}
          {d.ok ? 'Feasible' : 'Review'} ·{' '}
          {d.periodic ? 'Periodic' : 'Transient'} · {fmt(d.margin)} K margin ·{' '}
          {fmt(d.swing)} K swing · {fmt(d.change)} normalized change ·{' '}
          {d.violations}/{size} violations
        </p>
      ))}
    </article>
  )
}
