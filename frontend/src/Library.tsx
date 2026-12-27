import { useState } from 'react'
import { fmt, type Mission } from './mission'
import {
  api,
  finished,
  units,
  type Catalog,
  type Job,
  type Data,
  type Config,
  type Values,
} from './labTypes'
import Plot from './ScientificPlot'

type Profile = { name: string; config: Config; data: Values; metrics: string }
export default function Library({
  m,
  cat,
  jobs,
  open,
  copy,
  refresh,
  warn,
}: {
  m: Mission
  cat: Catalog
  jobs: Job[]
  open: (r?: Data) => void
  copy: (c: Config, n: string) => void
  refresh: () => void
  warn: (s: string) => void
}) {
  const [search, query] = useState(''),
    [filter, select] = useState(''),
    [check, toggle] = useState<string[]>([]),
    [rows, compare] = useState<Profile[]>([]),
    [key, field] = useState('battery_C')
  async function load() {
    const selected: Profile[] = []
    for (const id of check) {
      if (id === 'baseline' || id === 'optimized') {
        const d = m.curves[id === 'baseline' ? 'base' : 'best']
        const data: Values = Object.fromEntries(
          Object.entries(d).map(([k, v]) => [k.replace(/^T_/, ''), v]),
        )
        selected.push({
          name: 'Research · ' + id,
          config: cat.presets[id],
          data,
          metrics:
            'Archived final orbit · periodic · energy and loads not in this profile',
        })
      } else {
        const d = await api<Data>('experiments/' + id)
        for (const [i, r] of d.results.entries()) {
          const start = Math.round(
            ((r.series.time_s.length - 1) * (r.orbits - 1)) / r.orbits,
          )
          const data = Object.fromEntries(
            Object.entries(r.series).map(([k, v]) => [k, v.slice(start)]),
          )
          selected.push({
            name: d.job.name + ' · ' + id.slice(0, 5) + ' / ' + (i + 1),
            config: r.config,
            data,
            metrics:
              (r.converged ? 'Periodic' : 'Transient') +
              ' · ' +
              r.orbits +
              ' orbits · energy error ' +
              fmt(r.energy_error_pct, 5) +
              '%',
          })
        }
      }
    }
    compare(selected)
  }
  const eligible = rows.filter((r) => r.data[key])
  return (
    <>
      <article>
        <h2>Experiment Library</h2>
        <div className="lab-row">
          <input
            aria-label="Search experiments"
            placeholder="Name, tag or note"
            value={search}
            onChange={(e) => query(e.target.value)}
          />
          <select
            aria-label="Filter status"
            onChange={(e) => select(e.target.value)}
          >
            <option value="">All statuses</option>
            {[...new Set(jobs.map((j) => j.status))].map((s) => (
              <option key={s}>{s}</option>
            ))}
          </select>
          <button onClick={refresh}>Refresh</button>
        </div>
        {[
          'baseline',
          'optimized',
          ...jobs
            .filter(
              (j) =>
                (!filter || filter === j.status) &&
                [j.name, j.notes, j.tags]
                  .join(' ')
                  .toLowerCase()
                  .includes(search.toLowerCase()),
            )
            .map((j) => j.id),
        ].map((id) => {
          const j = jobs.find((x) => x.id === id)
          return (
            <div key={id} className="lab-row">
              <input
                aria-label={'Compare ' + id}
                type="checkbox"
                disabled={j && j.status !== 'Completed'}
                checked={check.includes(id)}
                onChange={(e) =>
                  toggle(
                    e.target.checked
                      ? [...check, id]
                      : check.filter((x) => x !== id),
                  )
                }
              />
              {!j ? (
                <b>Research · {id} · Read only</b>
              ) : (
                <>
                  <button
                    onClick={() =>
                      api<Data>('experiments/' + id)
                        .then(open)
                        .catch((e) => warn(e.message))
                    }
                  >
                    {j.name} · {j.status}
                  </button>
                  <small>
                    {j.created.slice(0, 16)} UTC · {j.tags}
                  </small>
                  <button
                    onClick={() =>
                      copy(j.config, j.name.slice(0, 57) + ' copy')
                    }
                  >
                    Duplicate
                  </button>
                  {finished(j) && (
                    <>
                      <a href={'/api/experiments/' + id + '/export'}>JSON</a>
                      {j.status === 'Completed' && (
                        <>
                          <a
                            href={
                              '/api/experiments/' +
                              id +
                              '/export?format=metrics.csv'
                            }
                          >
                            Metrics CSV
                          </a>
                          <a
                            href={
                              '/api/experiments/' + id + '/export?format=csv'
                            }
                          >
                            History CSV
                          </a>
                        </>
                      )}
                      <button
                        onClick={async () => {
                          if (
                            confirm(
                              'Delete ' + j.name + ' and all its results?',
                            )
                          )
                            try {
                              await api(
                                'experiments/' + id + '?confirm=true',
                                undefined,
                                'DELETE',
                              )
                              toggle([])
                              compare([])
                              open()
                              refresh()
                            } catch (e) {
                              warn(String(e))
                            }
                        }}
                      >
                        Delete
                      </button>
                      <details>
                        <summary>Notes and tags</summary>
                        <form
                          onSubmit={(e) => {
                            e.preventDefault()
                            api(
                              'experiments/' + id,
                              Object.fromEntries(new FormData(e.currentTarget)),
                              'PUT',
                            )
                              .then(refresh)
                              .catch((err) => warn(err.message))
                          }}
                        >
                          <input
                            aria-label="Tags"
                            name="tags"
                            maxLength={120}
                            defaultValue={j.tags}
                          />
                          <textarea
                            aria-label="Notes"
                            name="notes"
                            maxLength={2000}
                            defaultValue={j.notes}
                          />
                          <button>Update notes</button>
                        </form>
                      </details>
                    </>
                  )}
                </>
              )}
            </div>
          )
        })}
        <button
          disabled={check.length < 2 || check.length > 4}
          onClick={() => load().catch((e) => warn(e.message))}
        >
          Compare 2–4 experiments
        </button>
      </article>
      {rows.length > 0 && (
        <article>
          <h2>Final-orbit comparison</h2>
          <select
            aria-label="Comparison quantity"
            value={key}
            onChange={(e) => field(e.target.value)}
          >
            {[...new Set(rows.flatMap((r) => Object.keys(r.data)))]
              .filter((k) => k !== 'time_s')
              .map((k) => (
                <option value={k} key={k}>
                  {units(k)}
                </option>
              ))}
          </select>
          <p>
            Orbit durations may differ. Each trace uses its own final orbit,
            normalized from 0 to 100%. Missing quantities are omitted. Transient
            extrema may still drift.
          </p>
          {eligible.length > 0 && (
            <Plot
              title={units(key)}
              follow="phase" axis="Orbital phase (%)"
              unit={key.endsWith('_C') ? 'Temperature (°C)' : 'Power (W)'}
              x={Array.from({ length: 101 }, (_, i) => i)}
              y={Object.fromEntries(
                eligible.map((r) => [
                  r.name,
                  Array.from(
                    { length: 101 },
                    (_, i) =>
                      r.data[key][
                        Math.round((i * (r.data[key].length - 1)) / 100)
                      ],
                  ),
                ]),
              )}
            />
          )}
          {rows.map((r) => {
            const a = r.data[key],
              lo = a && Math.min(...a),
              hi = a && Math.max(...a),
              part = key.slice(0, -2)
            const min = r.config[part + '_min_C'],
              max = r.config[part + '_max_C']
            return (
              <details key={r.name} open>
                <summary>{r.name}</summary>
                {r.metrics}
                <p>
                  {a
                    ? fmt(lo) +
                      ' to ' +
                      fmt(hi) +
                      ' · swing ' +
                      fmt(hi - lo) +
                      (min !== undefined
                        ? ' · margin ' +
                          fmt(Math.min(lo - Number(min), Number(max) - hi)) +
                          ' K'
                        : '')
                    : 'Quantity unavailable'}
                </p>
                {Object.keys(r.config)
                  .filter((k) => rows.some((b) => b.config[k] !== r.config[k]))
                  .map((k) => (
                    <small key={k}>
                      {units(k)} · {r.config[k]}{' '}
                    </small>
                  ))}
              </details>
            )
          })}
        </article>
      )}
    </>
  )
}
