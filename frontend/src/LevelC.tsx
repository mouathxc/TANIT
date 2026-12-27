import { CircleCheck, TriangleAlert } from 'lucide-react'
import { fmt, human, levelCStatus, type Mission } from './mission'
import './levelC.css'

export function LevelC({ m }: { m: Mission }) {
  const battery = m.levelC.find((c) => c.component === 'battery')!
  const agreement = m.levelC.every((c) => c.thermal_status_agreement)
  const periodic = m.levelC.every((c) => c.periodic_convergence)
  return (
    <div role="group" className="level-c" aria-label="COMSOL Level C">
      <h3>Level C · {levelCStatus}</h3>
      <strong className="good">
        <CircleCheck aria-hidden />
        Simulation execution · Completed
      </strong>
      <p>
        The baseline finite-element model integrates the battery, electronics
        and payload across{' '}
        <b>{m.levelCTetrahedra.toLocaleString('en-US')} tetrahedral elements</b>{' '}
        and {battery.orbit} orbital periods.
      </p>
      <p>
        The battery reached <b>{fmt(battery.coldest_point_C)} °C</b> locally
        against an assumed {battery.lower_limit_C} °C minimum. Its maximum
        simultaneous temperature spread of{' '}
        <b>{fmt(battery.maximum_spatial_spread_K)} K</b> reveals spatial
        gradients hidden by a single network node.
      </p>
      <dl>
        <dt>Component-level thermal assessment</dt>
        <dd>Completed</dd>
        <dt>Qualitative Python–COMSOL agreement</dt>
        <dd>{agreement ? 'Achieved' : 'Mixed'}</dd>
      </dl>
      <strong className="warn">
        <TriangleAlert aria-hidden />
        Verification limitations
      </strong>
      <dl>
        <dt>Periodic convergence</dt>
        <dd>
          {periodic ? 'Achieved' : 'Not achieved within the simulated duration'}
        </dd>
        <dt>Mesh independence</dt>
        <dd>Not established</dd>
        <dt>Optimized 3D design verification</dt>
        <dd>Outside the current completed scope</dd>
        <dt>Experimental validation</dt>
        <dd>Not performed</dd>
      </dl>
      <details>
        <summary>Temperature distributions and verification details</summary>
        <p>
          Orbit {battery.orbit} · Local extrema span the orbit. Spread measures
          the largest same-time difference within each component. Periodic error
          compares successive orbits against{' '}
          {m.configs.baseline.simulation.periodic_tolerance} K. RMSE compares
          the Python node with the COMSOL spatial mean on the matched orbit.
        </p>
        {m.levelC.map((c) => (
          <p key={c.component}>
            <b>{human(c.component)}</b> · {fmt(c.coldest_point_C)} to{' '}
            {fmt(c.hottest_point_C)} °C · peak spread{' '}
            {fmt(c.maximum_spatial_spread_K)} K<br />
            Periodic error {fmt(c.periodic_error_K, 5)} K · RMSE {fmt(c.rmse_K)}{' '}
            K
          </p>
        ))}
        <small>
          Sources · CubeSat_Level_C.mph, level_c_summary.csv and
          matched_orbit_summary.csv
        </small>
      </details>
    </div>
  )
}
