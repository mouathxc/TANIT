import { levelCStatus } from './mission.ts'
import { fmt, human, type Mission } from './mission.ts'

export const glossary = {
  CubeSat:
    'A small satellite built to a modular size standard. The unit describes the size class, not the mission.',
  '3U': 'A three-unit CubeSat. The modeled body measures 100 × 100 × 340 mm.',
  'Orbital inclination':
    'The angle between the orbital plane and Earth’s equatorial plane. It affects which latitudes the satellite passes over.',
  'Beta angle':
    'The signed angle of the Sun direction above the orbital plane. Larger absolute angles can shorten the time in shadow.',
  'Nadir pointing':
    'Keeping a chosen axis toward Earth’s center. Here +Z points down and +X follows the direction of flight.',
  Eclipse:
    'The part of the orbit when Earth blocks direct sunlight. The model uses a cylindrical shadow.',
  'Solar irradiance':
    'Sunlight power per square metre of surface facing the Sun, before reflection or absorption.',
  'Earth albedo':
    'The fraction of incoming sunlight reflected by Earth. A satellite can absorb some of this reflected light.',
  'Infrared radiation':
    'Thermal energy carried by electromagnetic waves. Earth emits infrared radiation even on the night side.',
  Absorptivity:
    'The fraction of incoming energy absorbed in a wavelength band. Here solar absorptivity applies to direct and reflected sunlight.',
  Emissivity:
    'The ratio of emitted thermal radiation to that of an ideal blackbody at the same temperature. A lower value also reduces absorbed Earth infrared in this model.',
  'Thermal conductance':
    'Heat flow per kelvin of temperature difference across a connection, in W/K. More conductance means stronger thermal coupling.',
  'Thermal capacitance':
    'Energy needed to raise a body by one kelvin, in J/K. More capacitance slows temperature changes for a given net power.',
  'Lumped thermal model':
    'A model that assigns one temperature to each represented body. A single node cannot resolve internal hot or cold spots.',
  'Periodic convergence':
    'Successive orbits repeat within a specified temperature tolerance at matching orbital phases. Temperatures can still vary greatly during one orbit.',
  RMSE: 'Root mean square error. Square the paired temperature differences, take their mean, then take the square root. Large deviations count more heavily.',
  'Energy balance':
    'Incoming power plus generated power minus outgoing power equals the rate of energy storage. A residual measures the mismatch after integration.',
  'Passive thermal control':
    'Controlling temperatures through properties such as coatings and conductive paths without actively powering extra heating or cooling.',
  'Sensitivity analysis':
    'Varying an input to see how strongly an output responds. Here one parameter changes at a time over a chosen interval.',
  'Thermal margin':
    'Distance to the nearest operating limit. A negative margin indicates a violation. One kelvin of difference equals one Celsius degree of difference.',
  Robustness:
    'Whether a design still satisfies the criteria under the tested input variations. A scenario count alone cannot predict reliability.',
} as const

export function findings(m: Mission) {
  const strategy = m.strategies.find(
    (s) => s.strategy === m.configs.optimized_design.design_name,
  )!
  const limits = m.configs.thermal_network.temperature_limits.battery
  const range = (row: Record<string, number>) =>
    fmt(row.battery_minimum_C) + ' to ' + fmt(row.battery_maximum_C) + ' °C'
  return {
    strategy,
    limits,
    before: range(m.original),
    after: range(m.nominal),
  }
}

type Note = [
  source: string,
  meaning: string,
  result: string,
  caution: string,
  term: keyof typeof glossary,
]
export function notes(m: Mission) {
  const { strategy, limits, before, after } = findings(m)
  const c = m.curves
  const range = (a: number[]) =>
    fmt(Math.min(...a)) + ' to ' + fmt(Math.max(...a))
  const first = m.sensitivity[0]
  const info: Record<string, Note> = {
    'Battery · final orbits': [
      'optimization/baseline_profiles.csv · optimization/final_design/optimized_profiles.csv · config/thermal_network.yaml',
      'Compare the battery temperature at the same minute of each design’s final orbit. Crossing the lower line signals a cold violation.',
      'Baseline ' +
        before +
        ' stays below ' +
        limits.minimum +
        ' °C. The selected design reaches ' +
        after +
        '.',
      'The limits are assumptions. These node temperatures cannot resolve local cold spots.',
      'Thermal margin',
    ],
    'Solar incidence · body faces': [
      'orbital_illumination.csv',
      'The factor runs from zero for no direct light to one for a face square to the Sun. It scales the direct heating of each panel.',
      'At β = ' +
        m.configs.baseline.orbit.beta_angle_deg +
        '°, the ±Y faces receive effectively zero direct light while −Z reaches ' +
        fmt(Math.max(...c.sun['incidence_-Z'])) +
        '.',
      'This geometry excludes reflected light. It assumes nadir pointing.',
      'Beta angle',
    ],
    'Eclipse timeline': [
      'orbital_illumination.csv · src/solar.py',
      'The upper state marks loss of direct sunlight, a recurring cooling interval.',
      'Earth blocks the Sun for ' +
        fmt(m.eclipse / 60) +
        ' min of each ' +
        fmt(m.period / 60) +
        ' min orbit.',
      'Duration is analytical. The sampled trace uses a sharp shadow without penumbra.',
      'Eclipse',
    ],
    'Single-node history': [
      'single_node_temperature.csv',
      'One temperature represents the entire satellite. Follow the cooling from the initial condition into a repeating cycle.',
      'The bulk temperature spans ' +
        range(c.single.temperature_C) +
        ' °C over this run.',
      'A whole-body average cannot establish battery compliance.',
      'Lumped thermal model',
    ],
    'Thermal network': [
      'multinode_temperature.csv · config/thermal_network.yaml',
      'Each link transfers heat down its temperature gradient.',
      'The battery exchanges heat through its mount to the structure.',
      'Conductance is constant. Internal radiative exchange is omitted.',
      'Thermal conductance',
    ],
    'Network history': [
      'multinode_temperature.csv',
      'Separate traces reveal how internal heat generation and mounting paths affect components.',
      'The battery reaches ' +
        fmt(Math.min(...c.network.T_battery_C)) +
        ' °C while the structure reaches ' +
        fmt(Math.min(...c.network.T_structure_C)) +
        ' °C.',
      'These histories include startup. Each component still has only one temperature.',
      'Thermal conductance',
    ],
    'Exterior panels · baseline': [
      'optimization/baseline_profiles.csv',
      'Face temperatures respond to sunlight and heat conducted through the structure. Larger excursions can increase thermal cycling.',
      'The −X panel spans ' +
        range(c.base['T_-X_C']) +
        ' °C in the final orbit.',
      'Panel nodes represent whole faces. Local gradients are unresolved.',
      'Nadir pointing',
    ],
    'Absorbed environment': [
      'environmental_loads.csv',
      'These are watts absorbed across the spacecraft. The direct and reflected solar contributions vary with geometry.',
      'Direct heating peaks at ' +
        fmt(Math.max(...c.loads.solar_total_W)) +
        ' W and falls to zero. Earth infrared remains near ' +
        fmt(c.loads.ir_total_W[0]) +
        ' W.',
      'Uniform Earth properties and a fixed attitude simplify real variations.',
      'Earth albedo',
    ],
    'Single-node power balance': [
      'single_node_temperature.csv',
      'Positive net power warms the satellite. Subtract outgoing radiation from absorbed and internally generated heat.',
      'Net power swings from ' +
        range(c.single.net_power_W) +
        ' W despite constant internal dissipation.',
      'This instantaneous balance describes the bulk model. A negative interval alone does not imply a cold limit violation.',
      'Energy balance',
    ],
    'Network energy balance': [
      'multinode_convergence.csv · multinode_verification.csv',
      'The curve tracks the largest temperature mismatch between consecutive orbits. The energy residual above checks conservation separately.',
      'The final mismatch is ' +
        fmt(c.convergence.periodic_error_K.at(-1)!, 5) +
        ' K against ' +
        m.configs.baseline.simulation.periodic_tolerance +
        ' K.',
      'A repeating solution can still violate battery limits.',
      'Periodic convergence',
    ],
    'Sensitivity · battery minimum': [
      'optimization/sensitivity_results.csv · optimization/sensitivity_ranking.csv',
      'Read left and right from zero to see how much colder or warmer the minimum battery temperature gets as each parameter varies.',
      human(first.parameter) +
        ' has the largest sampled span at ' +
        fmt(first.battery_minimum_range_K) +
        ' K.',
      'The ranking depends on the chosen bounds and excludes interactions.',
      'Sensitivity analysis',
    ],
    'Design space': [
      'optimization/design_space/design_space_results.csv',
      'Columns increase battery coupling in W/K. Rows decrease dimensionless side emissivity. Focus a cell to inspect its smallest component margin.',
      m.grid.filter((r) => r.accepted).length +
        ' of ' +
        m.grid.length +
        ' grid points passed all screening criteria.',
      'Meeting component limits alone does not guarantee acceptance. Untested combinations can perform differently.',
      'Emissivity',
    ],
    'Scenario margins · K': [
      'optimization/robustness/robustness_results.csv',
      'Each cell gives the smallest remaining margin across components. The three factors multiply battery power, environmental loads and battery conductance.',
      'For maximum thermal margin, the least clearance is ' +
        fmt(strategy.worst_thermal_margin_K) +
        ' K. Switch strategy to compare other candidates.',
      'The combinations are deterministic tests with no probabilities assigned.',
      'Robustness',
    ],
    'Level A · homogeneous': [
      'comsol_python_comparison.csv · comsol_comparison_metrics.csv',
      'Near-overlapping curves test whether Python and COMSOL solve the equivalent homogeneous case consistently.',
      'The paired temperatures differ by ' +
        fmt(m.errors.rmse_K, 6) +
        ' K RMS.',
      'Both models share assumptions. This is numerical cross-verification without experimental measurements.',
      'RMSE',
    ],
    'Level A and hollow enclosure': [
      'level_ab_20orbits/level_ab_orbital_profiles.csv',
      'Compare average body temperatures at the same orbital phase. The hollow shell stores less heat and has no internal generation.',
      'The shell reaches ' +
        fmt(Math.min(...c.ab.T_B_avg_C)) +
        ' °C versus ' +
        fmt(Math.min(...c.ab.T_A_avg_C)) +
        ' °C for the homogeneous model.',
      'Geometry and heating both change, so the difference cannot be attributed to one cause. Mesh independence remains open.',
      'Thermal capacitance',
    ],
  }
  for (const k of ['A', 'B']) {
    const a = c[k]
    info['Level ' + k + ' · periodic error'] = [
      'level_ab_20orbits/level_ab_periodic_convergence.csv',
      'Smaller phase-matched changes indicate that initial conditions have less influence on the predicted cycle.',
      'Orbit ' +
        a.orbit.at(-1) +
        ' reaches ' +
        fmt(a.periodic_error_K.at(-1)!, 6) +
        ' K against the ' +
        m.configs.baseline.simulation.periodic_tolerance +
        ' K tolerance.',
      k === 'A'
        ? 'Missing early samples restrict comparisons to orbit ' +
          a.orbit[0] +
          ' onward.'
        : 'A repeating orbit does not establish independence from mesh size.',
      'Periodic convergence',
    ]
  }
  for (const row of m.levelC) {
    const p = row.component
    info['Level C · ' + p] = [
      'level_c_comparison/matched_orbit_profiles.csv · level_c/level_c_summary.csv',
      'Compare the ' +
        p +
        ' node with a spatial average in COMSOL. A local extreme can be more severe than the mean.',
      'The coldest COMSOL point is ' +
        fmt(row.coldest_point_C) +
        ' °C. The periodic error is ' +
        fmt(row.periodic_error_K, 4) +
        ' K.',
      'Orbit ' +
        row.orbit +
        ' did not reach periodic convergence. Agreement concerns component limits, not quantitative accuracy.',
      'Periodic convergence',
    ]
  }
  return info
}

export interface Step {
  page: number
  target: string
  title: string
  text: string
}
export function tourSteps(m: Mission): Step[] {
  const { before, after, strategy } = findings(m)
  return [
    {
      page: 0,
      target: 'Passive design findings',
      title: 'Define the mission',
      text:
        'Follow a ' +
        m.configs.baseline.spacecraft.mass +
        ' kg CubeSat around Earth. Its electronics produce heat even in darkness. Can the battery stay warm without an extra heater?',
    },
    {
      page: 1,
      target: 'Orbital position',
      title: 'Follow the spacecraft',
      text:
        'Each orbit lasts ' +
        fmt(m.period / 60) +
        ' minutes. Earth blocks direct sunlight for ' +
        fmt(m.eclipse / 60) +
        ' minutes. The enlarged marker points its long axis toward Earth.',
    },
    {
      page: 2,
      target: 'Absorbed environment',
      title: 'Trace the incoming heat',
      text: 'Direct sunlight disappears in shadow. Reflected sunlight varies too, but Earth still emits infrared energy. The curves show the power absorbed by the spacecraft.',
    },
    {
      page: 2,
      target: 'Network history',
      title: 'Look inside the thermal model',
      text: 'A single average can hide a cold battery. Ten connected nodes let the structure, panels and components heat and cool at different rates. Follow the traces past startup.',
    },
    {
      page: 2,
      target: 'Battery · final orbits',
      title: 'Find the cold violation',
      text:
        'The baseline battery stays at ' +
        before +
        ', below its assumed lower limit throughout the final orbit. The upper curve shows the selected passive solution.',
    },
    {
      page: 3,
      target: 'Design space',
      title: 'Choose a passive solution',
      text:
        'Weaker battery coupling and lower side emissivity lift the battery to ' +
        after +
        '. The selected design passed ' +
        strategy.accepted_scenarios +
        ' of ' +
        strategy.scenarios +
        ' tested scenarios. These cases do not predict reliability.',
    },
    {
      page: 4,
      target: 'Verification status',
      title: 'Weigh the evidence',
      text:
        'Level C · ' +
        levelCStatus +
        '. Both models identify baseline battery overcooling. Periodic convergence and mesh independence remain unestablished. Optimized 3D verification and experiments are outside this study. Open Simulation Lab to run separate Python predictions.',
    },
  ]
}

const key = 'tanit-tour-v1'
export function firstVisit() {
  try {
    return localStorage.getItem(key) === null ? 0 : -1
  } catch {
    return -1
  }
}
export function rememberTour(finished: boolean) {
  try {
    localStorage.setItem(key, finished ? 'finished' : 'skipped')
  } catch {
    /* Manual restart remains available. */
  }
}
