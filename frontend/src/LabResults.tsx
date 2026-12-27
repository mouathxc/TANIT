import { lazy, useMemo, useState, Suspense } from 'react'
import Timeline from './Timeline'
import ThermalNetwork from './ThermalNetwork'
import { useContext } from 'react'
import { LabClock } from './playback'
import { nearest, faces, fmt, type Mission } from './mission'
import { units, type Result, type Values } from './labTypes'
import ScientificPlot from './ScientificPlot'
const Scene = lazy(() => import('./Scene'))
import { missionFor } from './labTypes'
export default function LabResults({ r, m }: { r: Result; m: Mission }) {
  const [node, choose] = useState(r.stats.battery ? 'battery' : 'bulk')
  const { series: s, config: c, period_s: p } = r
  const clock = useContext(LabClock)!
  const { all, phase, elapsed } = clock
  const [kelvin, convert] = useState(false)
  const [axis, change] = useState('min')
  const factor = axis === 'min' ? 1 / 60 : axis === 's' ? 1 : 100 / p
  const label =
    axis === '%'
      ? 'Cumulative orbital phase (%)'
      : 'Elapsed time (' + axis + ')'
  const sample = nearest(s.time_s, elapsed)
  const data = useMemo(() => {
    const first = Math.round(
      ((s.time_s.length - 1) * (r.orbits - 1)) / r.orbits,
    )
    const cut = (a: number[]) => a.slice(all ? 0 : first)
    const x = cut(s.time_s).map((t) => t * factor)
    const temp: Values = {
      [node]: cut(s[node + '_C']).map((v) => v + (kelvin ? 273.15 : 0)),
    }
    for (const limit of ['min', 'max'])
      if (node + '_' + limit + '_C' in c)
        temp[limit + ' limit'] = x.map(
          () => +c[node + '_' + limit + '_C'] + (kelvin ? 273.15 : 0),
        )
    const heat: Values = {}
    for (const k of Object.keys(s))
      if (k.endsWith('_W')) heat[k.slice(0, -2)] = cut(s[k])
    const base: Values = { time_s: s.time_s }
    if (c.model === 'network')
      for (const f of faces) base['T_' + f + '_C'] = s[f + '_C']
    return {
      x,
      temp,
      heat,
      mission: missionFor(m, c, p, c.model === 'network' ? base : undefined),
    }
  }, [r, all, node, c, m, p, s, kelvin, factor])
  const convergence = useMemo(
    () => ({
      x: r.errors_K.map((_, i) => i + 2),
      y: {
        Error: r.errors_K,
        'Tolerance limit': r.errors_K.map(() => +c.periodic_K),
      },
    }),
    [r, c],
  )
  const stat = r.stats[node]
  return (
    <>
      <article>
        <h2>Python prediction · {r.orbits} orbits</h2>
        <p className={r.converged ? 'good' : 'warn'}>
          {r.converged
            ? 'Periodic convergence achieved'
            : 'Transient · convergence not established'}{' '}
          ·{' '}
          {r.errors_K.length
            ? fmt(r.errors_K.at(-1)!, 5) + ' K vs ' + c.periodic_K + ' K'
            : 'One orbit only'}
        </p>
        <p>
          Whole-run energy residual {fmt(r.residual_J)} J ·{' '}
          {fmt(r.energy_error_pct, 6)}% of input. A small residual checks energy
          accounting, not experimental accuracy.
        </p>
        <div className="lab-row">
          <select
            aria-label="Thermal node"
            value={node}
            onChange={(e) => choose(e.target.value)}
          >
            {Object.keys(r.stats).map((n) => (
              <option key={n}>{n}</option>
            ))}
          </select>
          <button aria-pressed={kelvin} onClick={() => convert(!kelvin)}>
            Temperature · {kelvin ? 'K' : '°C'}
          </button>
          <select
            aria-label="Chart time units"
            value={axis}
            onChange={(e) => change(e.target.value)}
          >
            <option value="min">Minutes</option>
            <option value="s">Seconds</option>
            <option value="%">Phase (%)</option>
          </select>
        </div>
        <div className="lab-stats">
          {Object.entries(stat).map(([k, v]) => (
            <div key={k}>
              {units(k)}
              <b>{fmt(v)}</b>
            </div>
          ))}
        </div>
        <p>
          Final orbit ·{' '}
          {stat.margin_K === undefined
            ? 'No assigned operating limits'
            : stat.margin_K < 0
              ? 'Outside assumed operating limits'
              : 'Within assumed operating limits'}{' '}
          · Mean of sampled temperatures
        </p>
        <Timeline clock={clock} eclipse={r.eclipse_s} lab />
        <div className="lab-stats">
          <div>
            {node} · sample {fmt(s.time_s[sample])} s
            <b>
              {fmt(s[node + '_C'][sample] + (kelvin ? 273.15 : 0))}{' '}
              {kelvin ? 'K' : '°C'}
            </b>
          </div>
          <div>
            Net power<b>{fmt(s.net_W[sample])} W</b>
          </div>
        </div>
      </article>
      <ScientificPlot
        title={node + ' temperature · check extremes against limits'}
        x={data.x}
        y={data.temp}
        axis={label}
        unit={kelvin ? 'Temperature (K)' : 'Temperature (°C)'}
        cursor={elapsed * factor}
      />
      <ScientificPlot
        title="Power balance · positive net warms the spacecraft"
        x={data.x}
        y={data.heat}
        axis={label}
        unit="Power (W)"
        cursor={elapsed * factor}
      />
      <div className="lab-pair">
        <Suspense fallback={<i className="spinner" />}>
          <article>
            <Scene m={data.mission} time={phase} earth lab />
          </article>
          {c.model === 'network' && (
            <article>
              <Scene m={data.mission} time={elapsed} lab />
            </article>
          )}
        </Suspense>
      </div>
      {c.model === 'network' && (
        <ThermalNetwork
          m={m}
          config={c}
          series={s}
          elapsed={elapsed}
          kelvin={kelvin}
        />
      )}
      {r.errors_K.length > 0 && (
        <ScientificPlot
          title="Periodic error · largest change at equal orbital phase"
          x={convergence.x}
          y={convergence.y}
          axis="Orbit"
          unit="Difference (K)"
        />
      )}
    </>
  )
}
