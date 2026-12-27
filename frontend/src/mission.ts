export type Series = Record<string, number[]>
export interface Scenario {
  strategy: string
  accepted: boolean
  minimum_thermal_margin_K: number
  battery_power_factor: number
  environmental_power_factor: number
  battery_conductance_factor: number
}
export interface Mission {
  version: number
  period: number
  velocity: number
  eclipse: number
  sources: Record<string, string>
  configs: {
    baseline: {
      earth: { radius: number }
      orbit: {
        altitude: number
        inclination_deg: number
        beta_angle_deg: number
      }
      spacecraft: {
        mass: number
        dimensions: Record<string, number>
        internal_power: number
      }
      simulation: { periodic_tolerance: number }
    }
    thermal_network: {
      connections: [string, string, number][]
      temperature_limits: Record<string, { minimum: number; maximum: number }>
    }
    optimization: { sensitivity: { samples_per_variable: number } }
    optimized_design: {
      design_name: string
      nominal_performance: { additional_heating_W: number }
    }
  }
  curves: Record<string, Series> & { sun: Series & { eclipse: boolean[] } }
  original: Record<string, number>
  nominal: Record<string, number>
  energy: Record<string, number>
  errors: Record<string, number>
  cases: Scenario[]
  strategies: {
    strategy: string
    scenarios: number
    accepted_scenarios: number
    worst_thermal_margin_K: number
  }[]
  grid: {
    battery_conductance: number
    side_emissivity: number
    feasible: boolean
    accepted: boolean
    minimum_thermal_margin_K: number
  }[]
  sensitivity: {
    parameter: string
    battery_minimum_range_K: number
    min: number
    max: number
  }[]
  levels: {
    model: string
    compared_orbit: number
    periodic_error_K: number
    periodic_convergence: boolean
  }[]
  levelCTetrahedra: number
  levelC: {
    maximum_spatial_spread_K: number
    lower_limit_C: number
    rmse_K: number
    thermal_status_agreement: boolean
    component: string
    orbit: number
    periodic_error_K: number
    periodic_convergence: boolean
    coldest_point_C: number
    hottest_point_C: number
  }[]
}

export function parseMission(m: Mission) {
  if (
    m.version !== 1 ||
    !(m.period > 0) ||
    !m.sources ||
    !m.configs?.baseline ||
    !Number.isInteger(
      m.configs.optimization?.sensitivity?.samples_per_variable,
    ) ||
    !m.strategies?.some(
      (s) => s.strategy === m.configs.optimized_design.design_name,
    ) ||
    !m.cases?.length ||
    !m.grid?.length ||
    !Number.isSafeInteger(m.levelCTetrahedra) ||
    m.levelCTetrahedra < 1 ||
    !parts.every((p) =>
      m.levelC?.some(
        (c) =>
          c.component === p &&
          Number.isFinite(c.maximum_spatial_spread_K) &&
          Number.isFinite(c.lower_limit_C) &&
          Number.isFinite(c.rmse_K) &&
          typeof c.thermal_status_agreement === 'boolean',
      ),
    )
  )
    throw Error('Incompatible mission snapshot')
  for (const key of [
    'sun',
    'best',
    'base',
    'single',
    'network',
    'loads',
    'overlay',
    'matched',
    'ab',
    'convergence',
    'A',
    'B',
  ]) {
    const columns = Object.values(m.curves[key] ?? {})
    if (
      !columns.length ||
      columns.some(
        (c) => !Array.isArray(c) || !c.length || c.length !== columns[0].length,
      )
    )
      throw Error('Invalid data for ' + key)
  }
  return m
}

export function nearest(a: number[], x: number) {
  let l = 0,
    r = a.length - 1
  while (l < r) {
    const mid = (l + r) >> 1
    if (a[mid] < x) l = mid + 1
    else r = mid
  }
  return l && x - a[l - 1] < a[l] - x ? l - 1 : l
}

export function move(order: string[], from: string, to: string) {
  if (!order.includes(from) || !order.includes(to)) return order
  const next = order.filter((x) => x !== from)
  next.splice(order.indexOf(to), 0, from)
  return next
}
export const fmt = (x: number, n = 2) => x.toFixed(n)
export const faces = ['+X', '-X', '+Y', '-Y', '+Z', '-Z']
export const parts = ['battery', 'electronics', 'payload']
export const human = (s: string) =>
  s[0].toUpperCase() + s.slice(1).replaceAll('_', ' ')

export function performanceSummary(m: Mission) {
  const swing = (row: Record<string, number>) =>
    row.battery_maximum_C - row.battery_minimum_C
  const baseline = swing(m.original)
  const selected = swing(m.nominal)
  const sweep =
    m.sensitivity.length *
    m.configs.optimization.sensitivity.samples_per_variable
  const improvement = m.nominal.battery_minimum_C - m.original.battery_minimum_C
  return {
    baseline,
    selected,
    improvement,
    sweep,
    reduction: baseline > 0 ? (1 - selected / baseline) * 100 : null,
    simulations: sweep + m.grid.length + m.cases.length,
    additional:
      m.configs.optimized_design.nominal_performance.additional_heating_W,
  }
}

export const levelCStatus = 'Completed — Preliminary 3D Thermal Assessment'
export const levelCDescription =
  'COMSOL Level C provides a completed three-dimensional component-level thermal assessment of the baseline CubeSat. The model confirms the battery overcooling problem identified by the Python thermal network. Further periodic convergence and discretization studies would be required to establish quantitative predictive accuracy.'
