import { levelCStatus } from './mission.ts'
import { memo, useId, useState, type ReactNode } from 'react'
import { CircleCheck, TriangleAlert, Info, ArrowRight } from 'lucide-react'
import { fmt, performanceSummary, type Mission } from './mission'
import { findings } from './learning'

interface MetricProps {
  label: string
  value: string | number
  unit?: string
  detail: string
  comparison?: ReactNode
  status?: 'pass' | 'caution' | 'violation'
  children?: ReactNode
}
function Metric({
  label,
  value,
  unit,
  detail,
  comparison,
  status,
  children,
}: MetricProps) {
  const id = useId()
  const [open, toggle] = useState(false)
  return (
    <div className="metric">
      <div className="metric-label">
        {label}
        <button
          aria-label={'About ' + label}
          aria-describedby={id}
          aria-expanded={open}
          onPointerEnter={(e) => {
            if (e.pointerType === 'mouse') toggle(true)
          }}
          onPointerLeave={() => toggle(false)}
          onFocus={() => toggle(true)}
          onBlur={() => toggle(false)}
          onKeyDown={(e) => {
            if (e.key === 'Escape') toggle(false)
          }}
          onClick={() => toggle(true)}
        >
          <Info />
        </button>
      </div>
      <div role="tooltip" className="metric-tip" id={id} hidden={!open}>
        {detail}
      </div>
      <div className="number" aria-label={String(value) + ' ' + (unit ?? '')}>
        {Array.from(String(value)).map((d, i) => (
          <i
            aria-hidden
            key={i}
            className="digit"
            style={{ fontStyle: 'normal', animationDelay: i * 38 + 'ms' }}
          >
            {d}
          </i>
        ))}
        {unit && <span>{unit}</span>}
      </div>
      {comparison && (
        <div className={'compare ' + (status ?? '')}>
          {status && (status === 'pass' ? <CircleCheck /> : <TriangleAlert />)}
          {comparison}
        </div>
      )}
      {children}
    </div>
  )
}

function Profile({ m }: { m: Mission }) {
  const a = m.curves.base.T_battery_C,
    b = m.curves.best.T_battery_C
  const floor = m.original.battery_minimum_C
  const height = m.nominal.battery_maximum_C - floor
  const y = (t: number) => 92 - (83 * (t - floor)) / height
  const points = (values: number[]) =>
    values
      .map(
        (t, i) =>
          fmt((195 * m.curves.base.time_s[i]) / m.period, 1) +
          ',' +
          fmt(y(t), 1),
      )
      .join(' ')
  return (
    <svg
      className="micro"
      viewBox="0 0 195 100"
      role="img"
      aria-label="Battery temperature over the final orbit. The selected profile stays above the assumed lower limit and the baseline stays below it."
    >
      <path
        d={
          'M0 ' +
          y(m.configs.thermal_network.temperature_limits.battery.minimum) +
          'h195'
        }
        stroke="#94a8c2"
        strokeDasharray="3 5"
      />
      {[a, b].map((series, i) => {
        const j = series.indexOf(Math.min(...series))
        const color = i ? '#38BDF8' : '#FB7185'
        return (
          <g key={i}>
            <polyline
              points={points(series)}
              fill="none"
              stroke={color}
              strokeWidth="2.5"
            />
            <circle
              cx={(195 * m.curves.base.time_s[j]) / m.period}
              cy={y(series[j])}
              r="4"
              fill={color}
            />
          </g>
        )
      })}
    </svg>
  )
}

export const Findings = memo(function Findings({
  m,
  active,
}: {
  m: Mission
  active: boolean
}) {
  const p = performanceSummary(m)
  const { strategy, limits } = findings(m)
  const within =
    m.nominal.battery_minimum_C >= limits.minimum &&
    m.nominal.battery_maximum_C <= limits.maximum
  const complete = strategy.accepted_scenarios === strategy.scenarios
  return (
    <section
      className="findings"
      aria-label="Passive design findings"
      data-tour-active={active}
    >
      <Metric
        label="Battery minimum gain"
        value={(p.improvement > 0 ? '+' : '') + fmt(p.improvement)}
        unit="K"
        detail={
          'Selected minus baseline battery minimum across their final simulated orbits. The dashed line marks the assumed ' +
          limits.minimum +
          ' °C lower limit.'
        }
        comparison={
          <>
            <span className="from">{fmt(m.original.battery_minimum_C)} °C</span>
            <ArrowRight />
            <span>{fmt(m.nominal.battery_minimum_C)} °C</span>
          </>
        }
      >
        <Profile m={m} />
      </Metric>
      <Metric
        label="Swing reduction"
        value={p.reduction === null ? '—' : fmt(p.reduction, 0)}
        unit="%"
        comparison={fmt(p.baseline) + ' → ' + fmt(p.selected) + ' K'}
        detail="Reduction in the battery’s peak-to-peak temperature range relative to the baseline. A smaller swing means less thermal cycling."
      />
      <Metric
        label="Cases accepted"
        value={strategy.accepted_scenarios}
        unit={'/ ' + strategy.scenarios}
        status={complete ? 'pass' : 'caution'}
        comparison={complete ? 'All tested cases' : 'Partial coverage'}
        detail={
          'Discrete robustness screening for the selected design. Worst thermal margin ' +
          fmt(strategy.worst_thermal_margin_K) +
          ' K. This is not a reliability estimate.'
        }
      />
      <Metric
        label="Added heating"
        value={p.additional}
        unit="W"
        status={within ? 'pass' : 'violation'}
        comparison={within ? 'Within limits' : 'Outside limits'}
        detail={
          'Added heater power only. The selected battery remains within the assumed ' +
          limits.minimum +
          ' to ' +
          limits.maximum +
          ' °C range in the nominal simulation. Internal dissipation is separate.'
        }
      />
      <Metric
        label="Simulations"
        value={p.simulations}
        comparison="Design study"
        detail={
          p.sweep +
          ' sensitivity evaluations (' +
          m.sensitivity.length +
          ' variables × ' +
          m.configs.optimization.sensitivity.samples_per_variable +
          ' samples), ' +
          m.grid.length +
          ' design points and ' +
          m.cases.length +
          ' robustness cases. Excludes COMSOL runs.'
        }
      />
    </section>
  )
})

export function Focus({ page, m }: { page: number; m: Mission }) {
  const { strategy } = findings(m)
  const data: MetricProps[] = [
    {
      label: 'Time in eclipse',
      value: fmt(m.eclipse / 60),
      unit: 'min',
      detail: 'Analytical shadow duration from the circular orbit model.',
      comparison:
        fmt((100 * m.eclipse) / m.period, 1) +
        '% of each orbit without direct sunlight.',
    },
    {
      label: 'Baseline battery minimum',
      value: fmt(m.original.battery_minimum_C),
      unit: '°C',
      status: 'violation',
      detail: 'Final orbit of the baseline ten-node network.',
      comparison:
        fmt(
          m.configs.thermal_network.temperature_limits.battery.minimum -
            m.original.battery_minimum_C,
        ) + ' K below the assumed lower limit.',
    },
    {
      label: 'Worst tested margin',
      value: fmt(strategy.worst_thermal_margin_K),
      unit: 'K',
      status: strategy.worst_thermal_margin_K >= 0 ? 'pass' : 'violation',
      detail:
        'Smallest component margin across the selected design’s tested cases.',
      comparison:
        strategy.accepted_scenarios +
        ' of ' +
        strategy.scenarios +
        ' selected-design scenarios accepted.',
    },
    {
      label: 'Level A RMSE',
      value: fmt(m.errors.rmse_K, 6),
      unit: 'K',
      status: 'pass',
      detail:
        'Root mean square difference between Python and the equivalent COMSOL body.',
      comparison: 'Level C · ' + levelCStatus,
    },
  ]
  return (
    <section className="focus-line">
      <Metric {...data[page - 1]} />
    </section>
  )
}
