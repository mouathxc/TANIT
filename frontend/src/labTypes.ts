export type Config = { model: string } & Record<string, string | number>
export type Values = Record<string, number[]>
export type Result = {
  config: Config
  stats: Record<string, Record<string, number>>
  series: Values
  eclipse_s?: number
  period_s: number
  orbits: number
  converged: boolean
  errors_K: number[]
  energy_error_pct: number
  residual_J: number
}
export type Job = {
  id: string
  name: string
  config: Config
  status: string
  created: string
  version: string
  input_hash: string
  evaluations: Pick<Result, 'stats' | 'config' | 'converged'>[]
  orbit_errors_K: number[]
  completed: number
  iterations: number
  elapsed_s: number
  message: string
  case: number
  cases: number
  notes?: string
  tags?: string
  study?: unknown
}
export type Data = { job: Job; results: Result[]; warnings: string[] }
export type Field = { minimum: number; maximum: number; type: string }
export type Catalog = {
  presets: Record<string, Config>
  fields: Record<string, Field>
}
export const finished = (j: Job) =>
  ['Completed', 'Failed', 'Cancelled', 'Saved'].includes(j.status)
export async function api<T>(
  path: string,
  body?: unknown,
  method = body === undefined ? 'GET' : 'POST',
): Promise<T> {
  const response = await fetch('/api/' + path, {
    method,
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
  const data = await response.json().catch(() => null)
  if (!response.ok || !data)
    throw Error(
      Array.isArray(data?.detail)
        ? data.detail
            .map(
              (x: { loc: string[]; msg: string }) =>
                x.loc.slice(1).join(' ') + ' ' + x.msg,
            )
            .join(' · ')
        : data?.detail || 'Engine unavailable. Start the local server.',
    )
  return data
}
export const units = (k: string) =>
  k
    .replace('_cp_J_kgK', ' specific heat (J/kg·K)')
    .replace('_conductance', ' conductance (W/K)')
    .replace('_W_m2', ' (W/m²)')
    .replace('_deg', ' (°)')
    .replace('_km', ' (km)')
    .replace('_s', ' s')
    .replace('_C', ' (°C)')
    .replace('_K', ' (K)')
    .replace('_W', ' (W)')
    .replaceAll('_', ' ')

import type { Mission } from './mission'
export function missionFor(
  m: Mission,
  c: Result['config'],
  period: number,
  base = m.curves.base,
) {
  return {
    ...m,
    period,
    configs: {
      ...m.configs,
      baseline: {
        ...m.configs.baseline,
        orbit: {
          altitude: +c.altitude_km * 1000,
          inclination_deg: +c.inclination_deg,
          beta_angle_deg: +c.beta_deg,
        },
      },
    },
    curves: { ...m.curves, base },
  }
}
