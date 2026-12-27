import { useEffect, useState } from 'react'
import { fmt, nearest } from './mission'
import { api, type Config, type Result } from './labTypes'
import Plot from './ScientificPlot'

type Table = { time_s: number[]; temperature_C: number[]; component: string }
type Info = {
  reason: string
  batch_detected: boolean
  java_detected: boolean
  storage_GB: number
}
export default function Exchange({
  config,
  result,
  warn,
}: {
  config: Config
  result?: Result
  warn: (m: string) => void
}) {
  const [info, detect] = useState<Info>(),
    [template, choose] = useState('C'),
    [periods, count] = useState(10)
  const [component, select] = useState('battery'),
    [table, load] = useState<Table>(),
    [busy, lock] = useState(false)
  useEffect(() => {
    api<Info>('comsol/capabilities')
      .then(detect)
      .catch((e) => warn(e.message))
  }, [warn])
  async function download() {
    lock(true)
    try {
      const response = await fetch('/api/comsol/boundary', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ config, template, periods }),
      })
      if (!response.ok)
        throw Error('Check draft parameters and period count (1–20).')
      const link = document.createElement('a')
      link.href = URL.createObjectURL(await response.blob())
      link.download = 'TANIT-Level-' + template + '-flux.zip'
      link.click()
      setTimeout(() => URL.revokeObjectURL(link.href), 10000)
    } catch (e) {
      warn(String(e))
    } finally {
      lock(false)
    }
  }
  const y = result?.series[component + '_C'],
    time = result?.series.time_s
  const matched =
    table &&
    y &&
    time &&
    table.time_s[0] >= time[0] &&
    table.time_s.at(-1)! <= time.at(-1)! + 1e-6
      ? table.time_s.map((t) => y[nearest(time, t)])
      : null
  return (
    <article>
      <h2>COMSOL · manual exchange</h2>
      {info && (
        <p>
          6.3 batch {info.batch_detected ? 'detected' : 'unavailable'} · Java
          tools {info.java_detected ? 'detected' : 'unavailable'} ·{' '}
          {fmt(info.storage_GB, 1)} GB free. {info.reason}
        </p>
      )}
      <p>
        Export the current draft’s six absorbed inward fluxes in W/m². Use a
        separate model copy. Verify body-face assignments, material settings,
        power and study duration manually. Do not apply absorptivity or
        emissivity again.
      </p>
      <div className="lab-row">
        <label>
          Target
          <select value={template} onChange={(e) => choose(e.target.value)}>
            {['A', 'B', 'C'].map((v) => (
              <option key={v} value={v}>
                Level {v}
              </option>
            ))}
          </select>
        </label>
        <label>
          Periods
          <input
            type="number"
            min="1"
            max="20"
            value={periods}
            onChange={(e) => count(+e.target.value)}
          />
        </label>
        <button disabled={busy} onClick={download}>
          {busy ? 'Preparing…' : 'Download flux ZIP'}
        </button>
      </div>
      <h3>Import spatial average</h3>
      <p>
        CSV header “Time (s),Temperature (K)” · up to 900 kB. Select a completed
        Python case in the Library for an overlay. Confirm the same time origin,
        component and physical inputs yourself. Import is session-only and
        cannot establish convergence.
      </p>
      <select
        value={component}
        aria-label="Imported component"
        onChange={(e) => {
          select(e.target.value)
          load(undefined)
        }}
      >
        {['battery', 'electronics', 'payload', 'bulk'].map((k) => (
          <option key={k}>{k}</option>
        ))}
      </select>
      <input
        key={component}
        type="file"
        aria-label="Temperature CSV"
        accept=".csv"
        onChange={async (e) => {
          const file = e.target.files?.[0]
          load(undefined)
          if (!file) return
          if (file.size > 900000) return warn('Table too large')
          api<Table>('comsol/import', { component, csv: await file.text() })
            .then(load)
            .catch((e) => warn(e.message))
        }}
      />
      {table && (
        <>
          <Plot
            title={component + ' · imported COMSOL table'}
            x={table.time_s}
            y={
              matched
                ? { COMSOL: table.temperature_C, Python: matched }
                : { COMSOL: table.temperature_C }
            }
            follow={matched?"seconds":undefined} axis="Elapsed seconds"
            unit="Temperature (°C)"
          />
          <p>
            {matched
              ? 'Nearest Python sample RMSE ' +
                fmt(
                  Math.sqrt(
                    matched.reduce(
                      (s, v, i) => s + (v - table.temperature_C[i]) ** 2,
                      0,
                    ) / matched.length,
                  ),
                  4,
                ) +
                ' K · descriptive only'
              : 'Overlay requires a matching node and full time coverage.'}
          </p>
        </>
      )}
    </article>
  )
}
