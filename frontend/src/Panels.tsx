import { levelCStatus } from './mission.ts'
/* Panel tuples are descriptors. Grid supplies keys when rendering their content. */
/* oxlint-disable react/jsx-key, react/only-export-components */
import {
  useContext,
  type ComponentProps,
  lazy,
  Suspense,
  type ReactNode,
} from 'react'
import { Chart as Plot } from './Chart'
import ThermalNetwork from './ThermalNetwork'
import { OrbitTime, RecordedTime } from './orbitTime'

function Network({ m }: { m: Mission }) {
  const elapsed = useContext(RecordedTime)
  return (
    <ThermalNetwork m={m} series={m.curves.network} elapsed={elapsed ?? 0} />
  )
}
function History(props: ComponentProps<typeof Plot> & { periodic: boolean }) {
  const elapsed = useContext(RecordedTime)
  const phase = useContext(OrbitTime)
  const t = props.periodic ? phase : elapsed
  return (
    <Plot
      {...props}
      absolute
      cursor={
        t !== null && t <= props.x.at(-1)! * 60 + 1e-6 ? t / 60 : undefined
      }
    />
  )
}
function PhasePlot(props: ComponentProps<typeof Plot>) {
  const seconds = useContext(OrbitTime)
  return (
    <Plot {...props} cursor={seconds === null ? props.cursor : seconds / 60} />
  )
}
function Chart(props: ComponentProps<typeof Plot>) {
  return props.cursor === undefined ? (
    <Plot {...props} />
  ) : (
    <PhasePlot {...props} />
  )
}
function Scene(props: ComponentProps<typeof Model>) {
  const seconds = useContext(OrbitTime)
  const elapsed = useContext(RecordedTime)
  return (
    <Model
      {...props}
      time={seconds ?? props.time}
      historyTime={elapsed ?? undefined}
    />
  )
}
import { Matrix, Status, Maturity, Strategies } from './Analysis'
import { faces, parts, fmt, human, type Mission, type Series } from './mission'
const Model = lazy(() => import('./Scene'))
function WidgetLoader() {
  return (
    <div role="status" className="skeleton">
      <i className="spinner" aria-hidden="true" />
      Loading visualization…
    </div>
  )
}
const minutes = (s: number[]) => s.map((t) => t / 60)
const named = (data: Series, names: string[], prefix = 'T_', suffix = '_C') =>
  Object.fromEntries(names.map((n) => [human(n), data[prefix + n + suffix]]))
export type Panel = [string, ReactNode, number?]
export function panels(
  m: Mission,
  page: number,
  time: number,
  set: (s: number) => void,
): Panel[] {
  const c = m.curves
  const extent = Math.max(
    ...m.sensitivity.flatMap((s) => [Math.abs(s.min), Math.abs(s.max)]),
  )
  const { spacecraft, orbit } = m.configs.baseline
  const {
    battery_conductance,
    side_emissivity,
    battery_minimum_C,
    battery_maximum_C,
  } = m.nominal
  const limits = m.configs.thermal_network.temperature_limits.battery
  const sync = { cursor: time / 60, seek: (v: number) => set(v * 60) }
  const history = (data: Series, lines: Series, unit = '°C') => (
    <History
      x={minutes(data.time_s)}
      lines={lines}
      unit={unit}
      periodic={data === c.loads}
    />
  )
  const earth: Panel = [
    'Orbital position',
    <Suspense fallback={<WidgetLoader />}>
      <Scene m={m} time={time} earth />
    </Suspense>,
  ]
  const craft: Panel = [
    'Spacecraft',
    <Suspense fallback={<WidgetLoader />}>
      <Scene m={m} time={time} />
    </Suspense>,
  ]
  const battery: Panel = [
    'Battery · final orbits',
    <Chart
      x={minutes(c.base.time_s)}
      lines={{
        Baseline: c.base.T_battery_C,
        Selected: c.best.T_battery_C,
        'Lower limit': c.base.time_s.map(() => limits.minimum),
        'Upper limit': c.base.time_s.map(() => limits.maximum),
      }}
      unit="°C"
      {...sync}
    />,
  ]
  const mission: Panel = [
    'Mission parameters',
    <>
      {Object.entries({
        'Orbit altitude': orbit.altitude / 1000 + ' km',
        Inclination: orbit.inclination_deg + ' °',
        'Orbital velocity': fmt(m.velocity / 1000, 3) + ' km/s',
        'Orbital period': fmt(m.period / 60) + ' min',
        Eclipse: fmt(m.eclipse / 60) + ' min',
        'Body (mm)': Object.values(spacecraft.dimensions)
          .map((v) => v * 1000)
          .join(' × '),
        Mass: spacecraft.mass + ' kg',
        Dissipation: spacecraft.internal_power + ' W',
      }).map(([k, v]) => (
        <div className="row" key={k}>
          {k}
          <b>
            {k === 'Body (mm)' ? (
              v
            ) : (
              <>
                {v.split(' ')[0]}{' '}
                <span className="unit">{v.split(' ').slice(1).join(' ')}</span>
              </>
            )}
          </b>
        </div>
      ))}
    </>,
  ]
  const status: Panel = ['Component ranges', <Status m={m} />]
  const verification: Panel = ['Verification status', <Maturity m={m} />, 2]
  const strategy: Panel = ['Robustness screening', <Strategies m={m} />]
  const energy: Panel = [
    'Network energy balance',
    <>
      <div className="row">
        Residual
        <b>
          {fmt(m.energy.energy_residual_J)} <span className="unit">J</span>
        </b>
      </div>
      <div className="row">
        Relative error
        <b>
          {fmt(m.energy.relative_energy_error_percent, 6)}{' '}
          <span className="unit">%</span>
        </b>
      </div>
      <p>Ten-node baseline · periodic error by orbit</p>
      <Chart
        x={c.convergence.orbit}
        lines={{ Network: c.convergence.periodic_error_K }}
        unit="K"
        axis="orbit"
      />
    </>,
  ]
  const selection: Panel = [
    'Maximum thermal margin',
    <>
      {Object.entries({
        'Battery coupling': fmt(battery_conductance, 5) + ' W/K',
        'Side emissivity': fmt(side_emissivity, 5),
        'Battery minimum': fmt(battery_minimum_C) + ' °C',
        'Battery maximum': fmt(battery_maximum_C) + ' °C',
        'Battery margin':
          fmt(
            Math.min(
              battery_minimum_C - limits.minimum,
              limits.maximum - battery_maximum_C,
            ),
          ) + ' K',
        'Additional heat':
          m.configs.optimized_design.nominal_performance.additional_heating_W +
          ' W',
      }).map(([k, v]) => (
        <div className="row" key={k}>
          {k}
          <b>
            {v.split(' ')[0]}{' '}
            <span className="unit">{v.split(' ').slice(1).join(' ')}</span>
          </b>
        </div>
      ))}
      <p>
        Reducing battery coupling and side emissivity raises the predicted cold
        minimum by {fmt(battery_minimum_C - m.original.battery_minimum_C)} K.
      </p>
    </>,
  ]
  switch (page) {
    case 0:
      return [
        [battery[0], battery[1], 2],
        craft,
        [earth[0], earth[1], 2],
        mission,
        [status[0], status[1], 2],
        selection,
        [strategy[0], strategy[1], 2],
        verification,
      ]
    case 1:
      return [
        [earth[0], earth[1], 2],
        mission,
        craft,
        [
          'Solar incidence · body faces',
          <Chart
            x={minutes(c.sun.time_s)}
            lines={named(c.sun, faces, 'incidence_', '')}
            unit="cos θ"
            {...sync}
          />,
          2,
        ],
        [
          'Eclipse timeline',
          <>
            <Chart
              x={minutes(c.sun.time_s)}
              lines={{ Shadow: c.sun.eclipse.map(Number) }}
              unit="0 / 1"
              {...sync}
            />
            <p>
              Shadow = 1. Circular orbit at β = {orbit.beta_angle_deg}°. No
              Earth-fixed epoch or ground track.
            </p>
          </>,
          2,
        ],
        [
          'Shadow timing',
          <>
            <div className="row">
              Entry
              <b>
                {fmt((m.period - m.eclipse) / 120)}{' '}
                <span className="unit">min</span>
              </b>
            </div>
            <div className="row">
              Exit
              <b>
                {fmt((m.period + m.eclipse) / 120)}{' '}
                <span className="unit">min</span>
              </b>
            </div>
            <div className="row">
              Total sunlight
              <b>
                {fmt((m.period - m.eclipse) / 60)}{' '}
                <span className="unit">min</span>
              </b>
            </div>
            <p>
              Direct sunlight stops during eclipse. Earth infrared heating and
              internal dissipation continue.
            </p>
            <small>
              Minutes from orbit start. The cylindrical shadow is centered at
              half a period for this Sun direction.
            </small>
          </>,
        ],
      ]
    case 2:
      return [
        [battery[0], battery[1], 2],
        status,
        craft,
        [
          'Single-node history',
          history(c.single, { Bulk: c.single.temperature_C }),
          2,
        ],
        ['Thermal network', <Network m={m} />, 2],
        [
          'Network history',
          history(c.network, named(c.network, [...parts, 'structure'])),
        ],
        [
          'Exterior panels · baseline',
          <Chart
            x={minutes(c.base.time_s)}
            lines={named(c.base, faces)}
            unit="°C"
            {...sync}
          />,
        ],
        [
          'Absorbed environment',
          history(
            c.loads,
            {
              Solar: c.loads.solar_total_W,
              Albedo: c.loads.albedo_total_W,
              Infrared: c.loads.ir_total_W,
            },
            'W',
          ),
        ],
        [
          'Single-node power balance',
          history(
            c.single,
            {
              Absorbed: c.single.environmental_power_W,
              Internal: c.single.internal_power_W,
              Radiated: c.single.radiated_power_W,
              Net: c.single.net_power_W,
            },
            'W',
          ),
        ],
        [energy[0], energy[1], 2],
      ]
    case 3:
      return [
        selection,
        [battery[0], battery[1], 2],
        strategy,
        ['Design space', <Matrix m={m} />, 2],
        [
          'Sensitivity · battery minimum',
          <>
            {m.sensitivity.map((s) => (
              <div key={s.parameter} className="bar">
                <div className="row">
                  {human(s.parameter)}
                  <b>
                    {fmt(s.min)} … {fmt(s.max)} K
                  </b>
                </div>
                <div className="tornado">
                  <i
                    style={{
                      marginLeft: 50 + (50 * s.min) / extent + '%',
                      width: (50 * (s.max - s.min)) / extent + '%',
                    }}
                  />
                </div>
              </div>
            ))}
            <small>Change from baseline · center line = 0 K</small>
          </>,
        ],
        ['Scenario margins · K', <Matrix m={m} robust />, 2],
      ]
    default:
      return [
        verification,
        [
          'Level A · homogeneous',
          <>
            {history(
              c.overlay,
              {
                Python: c.overlay.python_temperature_K,
                COMSOL: c.overlay.comsol_temperature_K,
              },
              'K',
            )}
            <p>
              RMSE {fmt(m.errors.rmse_K, 6)} K · MAE {fmt(m.errors.mae_K, 6)} K
              · peak {fmt(m.errors.maximum_absolute_error_K, 6)} K
            </p>
          </>,
          2,
        ],
        [
          'Level A and hollow enclosure',
          <Chart
            x={c.ab.orbital_time_min}
            lines={{ 'Level A': c.ab.T_A_avg_C, 'Level B': c.ab.T_B_avg_C }}
            unit="°C"
            {...sync}
          />,
          2,
        ],
        [energy[0], energy[1], 1],
        ...['A', 'B'].map(
          (k) =>
            [
              'Level ' + k + ' · periodic error',
              <Chart
                x={c[k].orbit}
                lines={{ Error: c[k].periodic_error_K }}
                unit="K"
                axis="orbit"
              />,
              k === 'A' ? 1 : 2,
            ] as Panel,
        ),
        ...parts.map(
          (p) =>
            [
              'Level C · ' + p,
              <>
                <Chart
                  x={c.matched.time_in_orbit_min}
                  lines={{
                    Python: c.matched['python_' + p + '_C'],
                    'COMSOL mean': c.matched['comsol_' + p + '_average_C'],
                  }}
                  unit="°C"
                  {...sync}
                />
                <small>
                  Matched orbit {m.levelC[0].orbit} · {levelCStatus}
                </small>
              </>,
            ] as Panel,
        ),
      ]
  }
}
