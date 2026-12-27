import { LevelC } from './LevelC'
import { useState } from 'react'
import { fmt, human, parts, type Mission } from './mission'

export function Matrix({
  m,
  robust = false,
}: {
  m: Mission
  robust?: boolean
}) {
  const [strategy, set] = useState(m.configs.optimized_design.design_name)
  const [active, pick] = useState(0)
  const items = robust
    ? m.cases
        .filter((c) => c.strategy === strategy)
        .map((c) => ({
          x: c.battery_conductance_factor,
          y: c.environmental_power_factor,
          z: c.battery_power_factor,
          value: c.minimum_thermal_margin_K,
          pass: c.accepted,
          feasible: c.minimum_thermal_margin_K >= 0,
        }))
    : m.grid.map((c) => ({
        x: c.battery_conductance,
        y: c.side_emissivity,
        z: 0,
        value: c.minimum_thermal_margin_K,
        pass: c.accepted,
        feasible: c.feasible,
      }))
  items.sort((a, b) => a.z - b.z || b.y - a.y || a.x - b.x)
  const columns = new Set(items.map((a) => a.x)).size
  const worst = items.reduce((j, v, i) => (v.value < items[j].value ? i : j), 0)
  const describe = (i: number) => {
    const a = items[i]
    return (
      (robust
        ? `Battery ×${a.z} · environment ×${a.y} · conductance ×${a.x}`
        : `G ${fmt(a.x, 5)} W/K · ε ${fmt(a.y, 4)}`) +
      ` · ${fmt(a.value)} K · ${a.pass ? 'accepted' : a.feasible ? 'within limits, rejected' : 'outside limits'}`
    )
  }
  return (
    <>
      {robust && (
        <select
          value={strategy}
          aria-label="Strategy"
          onChange={(e) => {
            set(e.target.value)
            pick(0)
          }}
        >
          {m.strategies.map((s) => (
            <option key={s.strategy} value={s.strategy}>
              {human(s.strategy)}
            </option>
          ))}
        </select>
      )}
      <p>
        {robust
          ? 'Battery power increases by block. Within each, environmental input decreases down and coupling increases right. Factors multiply baseline case inputs.'
          : 'Side emissivity (dimensionless) decreases down. Battery conductance (W/K) increases right.'}
      </p>
      <div
        className="matrix"
        role="group"
        aria-label={
          (robust ? 'Scenario margins' : 'Design space') +
          '. Use arrow keys to inspect cells.'
        }
        style={{ gridTemplateColumns: `repeat(${columns},1fr)` }}
      >
        {items.map((a, i) => (
          <button
            key={i}
            tabIndex={i === active ? 0 : -1}
            onKeyDown={(e) => {
              const dest: Record<string, number> = {
                ArrowLeft: i - 1,
                ArrowRight: i + 1,
                ArrowDown: i + columns,
                ArrowUp: i - columns,
                Home: 0,
                End: items.length - 1,
              }
              if (!Object.hasOwn(dest, e.key)) return
              e.preventDefault()
              const buttons =
                e.currentTarget.parentElement!.querySelectorAll('button')
              buttons[dest[e.key]]?.focus()
            }}
            aria-label={describe(i)}
            title={describe(i)}
            aria-pressed={active === i}
            onFocus={() => pick(i)}
            onMouseEnter={() => pick(i)}
            onClick={() => pick(i)}
            style={{
              background: a.pass
                ? `rgba(25,119,96,${0.42 + Math.min(0.55, Math.max(0, a.value) / 35)})`
                : a.feasible
                  ? '#78501c'
                  : '#803449',
            }}
          >
            {robust ? fmt(a.value, 1) : a.pass ? '✓' : a.feasible ? '·' : '×'}
          </button>
        ))}
      </div>
      <p>{describe(active)}</p>
      {robust ? (
        <button onClick={() => pick(worst)}>
          Worst margin · {fmt(items[worst].value)} K
        </button>
      ) : (
        <small>
          ✓ Accepted · dot within limits but rejected · × infeasible
        </small>
      )}
    </>
  )
}

export function Status({ m }: { m: Mission }) {
  return (
    <>
      {parts.map((p) => {
        const { minimum, maximum } =
          m.configs.thermal_network.temperature_limits[p]
        return (
          <div key={p} className="row component-row">
            <span>
              {human(p)}
              <small>
                {minimum} to {maximum} °C
              </small>
            </span>
            {[m.original, m.nominal].map((v, i) => {
              const min = v[p + '_minimum_C'],
                max = v[p + '_maximum_C']
              return (
                <span
                  key={i}
                  className={
                    min < minimum || max > maximum ? 'violation' : 'good'
                  }
                >
                  <small>{i ? 'Selected' : 'Baseline'}</small>
                  {fmt(min, 1)} … {fmt(max, 1)}
                  <em>
                    {min < minimum
                      ? 'Below limit'
                      : max > maximum
                        ? 'Above limit'
                        : 'Within limits'}
                  </em>
                </span>
              )
            })}
          </div>
        )
      })}
      <p>
        Ranges in °C against illustrative limits. The baseline battery stays
        below its lower limit.
      </p>
    </>
  )
}

export function Maturity({ m }: { m: Mission }) {
  return (
    <>
      {m.levels.map((a) => (
        <div className="row" key={a.model}>
          {a.model} · orbit {a.compared_orbit}
          <b className={a.periodic_convergence ? 'good' : 'warn'}>
            {a.periodic_convergence ? 'Converged' : 'Outside tolerance'} ·{' '}
            {fmt(a.periodic_error_K, 5)} K
          </b>
        </div>
      ))}
      <p>
        Level A checks numerical agreement. Level B mesh independence remains
        open.
      </p>
      <LevelC m={m} />
    </>
  )
}

export function Strategies({ m }: { m: Mission }) {
  return (
    <>
      {m.strategies.map((s) => (
        <div className="row" key={s.strategy}>
          <span>
            {human(s.strategy)}
            <small>Worst margin {fmt(s.worst_thermal_margin_K)} K</small>
          </span>
          <b className="strategy-value">
            {s.accepted_scenarios}
            <span className="unit">/{s.scenarios}</span>
          </b>
        </div>
      ))}
      <p>
        Small changes leave less cold protection. Minimum cycling reduces swing
        but risks overheating. Maximum margin protects both bounds in the tested
        cases.
      </p>
      <small>
        Discrete screening only. Statistical reliability, material feasibility
        and global optimality remain unknown.
      </small>
    </>
  )
}
