import { LabClock, usePlayback } from './playback'
import Plot from './ScientificPlot'
import { Studio, StudyResults } from './Studio'
import Exchange from './Exchange'
import Library from './Library'
import { useState, useEffect, lazy, Suspense, type ReactNode } from 'react'
import { fmt, type Mission } from './mission'
import {
  api,
  finished,
  units,
  type Catalog,
  type Config,
  type Data,
  type Job,
} from './labTypes'
import { missionFor } from './labTypes'
import LabResults from './LabResults'
import './lab.css'
function Player({
  period,
  count,
  enabled,
  children,
}: {
  period: number
  enabled: boolean
  count: number
  children: ReactNode
}) {
  const clock = usePlayback(period, count || 1, enabled)
  return (
    <LabClock.Provider value={count ? clock : null}>
      {children}
    </LabClock.Provider>
  )
}
const Scene = lazy(() => import('./Scene'))
const groups = {
  'Circular orbit': ['altitude_km', 'inclination_deg', 'beta_deg'],
  Spacecraft: ['initial_K', 'power_W', 'bulk_cp_J_kgK'],
  'Surface optics': [
    'side_absorptivity',
    'side_emissivity',
    'end_absorptivity',
    'end_emissivity',
  ],
  Environment: ['solar_W_m2', 'infrared_W_m2', 'albedo'],
  ...Object.fromEntries(
    ['battery', 'electronics', 'payload'].map((p) => [
      p,
      ['conductance', 'cp_J_kgK', 'min_C', 'max_C'].map((k) => p + '_' + k),
    ]),
  ),
  'Advanced solver': [
    'minimum_orbits',
    'maximum_orbits',
    'step_s',
    'periodic_K',
    'rtol',
    'atol',
  ],
}
type Preview = {
  period_s: number
  velocity_m_s: number
  eclipse_s: number
  sunlight_s: number
  eclipse_fraction: number
}
export default function Lab({
  m,
  interactive,
}: {
  m: Mission
  interactive: boolean
}) {
  const [cat, load] = useState<Catalog>(),
    [offline, fail] = useState(false)
  function connect() {
    fail(false)
    api<Catalog>('presets')
      .then(load)
      .catch(() => fail(true))
  }
  useEffect(() => {
    api<Catalog>('presets')
      .then(load)
      .catch(() => fail(true))
  }, [])
  if (!cat)
    return (
      <article role="status">
        {offline ? (
          <>
            <h2>Simulation engine offline</h2>
            <p>
              Start the local TANIT server. All research pages remain available.
            </p>
            <button onClick={connect}>Reconnect</button>
          </>
        ) : (
          <>
            <i className="spinner" /> Connecting to Python…
          </>
        )}
      </article>
    )
  return <Workspace cat={cat} m={m} interactive={interactive} />
}
function Workspace({
  cat,
  m,
  interactive,
}: {
  cat: Catalog
  m: Mission
  interactive: boolean
}) {
  const [config, set] = useState(cat.presets.baseline),
    [name, rename] = useState('Baseline run')
  const [tab, visit] = useState(0),
    [error, warn] = useState(''),
    [busy, lock] = useState(false)
  const [job, track] = useState<Job>(),
    [record, show] = useState<Data>(),
    [index, pick] = useState(0)
  const [reply, see] = useState<{
    forConfig: Config
    data?: Preview
    error?: string
  }>()
  const preview = reply?.forConfig === config ? reply.data : undefined,
    invalid = reply?.forConfig === config ? reply.error : undefined
  const [jobs, list] = useState<Job[]>([])
  const refresh = () =>
    api<Job[]>('experiments')
      .then(list)
      .catch((e) => warn(e.message))
  useEffect(() => {
    api<Job[]>('experiments')
      .then((rows) => {
        list(rows)
        track(rows.find((j) => !finished(j)))
      })
      .catch((e) => warn(e.message))
  }, [])
  useEffect(() => {
    let live = true

    const timer = setTimeout(
      () =>
        api<Preview>('preview', config)
          .then((v) => {
            if (live) see({ forConfig: config, data: v })
          })
          .catch((e) => {
            if (live) see({ forConfig: config, error: e.message })
          }),
      220,
    )
    return () => {
      live = false
      clearTimeout(timer)
    }
  }, [config])
  const active = job && !finished(job)
  useEffect(() => {
    if (!job || !active) return
    let live = true
    const id = setTimeout(async () => {
      try {
        const next = await api<Job>('jobs/' + job.id)
        if (!live) return
        if (finished(next)) {
          await refresh()
          if (next.status === 'Completed') {
            const d = await api<Data>('experiments/' + job.id)
            if (live) {
              show(d)
              pick(0)
            }
          }
        }
        if (live) track(next)
      } catch (e) {
        if (live) {
          warn(String(e))
          track(undefined)
        }
      }
    }, 600)
    return () => {
      live = false
      clearTimeout(id)
    }
  }, [job, active])
  async function send(path: string, extra: object = {}) {
    if (busy || active) return
    lock(true)
    warn('')
    try {
      const j = await api<Job>(path, { name, config, ...extra })
      track(j)
      show(undefined)
      await refresh()
    } catch (e) {
      warn(String(e))
    } finally {
      lock(false)
    }
  }
  function reset(c: Config, n: string) {
    set({ ...c })
    rename(n)
    show(undefined)
    warn('')
  }
  const disabled = busy || !!active || !preview || !name.trim()
  const result = record?.results[index]
  return (
    <div className="lab">
      <div className="lab-row">
        {[
          'Mission setup',
          'Experiment Library',
          'Parametric Studies',
          'Optimization Studio',
          'High-Fidelity COMSOL',
        ].map((s, i) => (
          <button key={s} aria-pressed={tab === i} onClick={() => visit(i)}>
            {s}
          </button>
        ))}
      </div>
      {tab >= 2 && (
        <p>
          Draft · {name} · {config.model} · up to {config.maximum_orbits} orbits
          · Edit in Mission setup. {invalid}
        </p>
      )}
      {error && <p role="alert">{error}</p>}
      {job && (
        <article aria-live="polite">
          <div className="lab-row">
            <b>
              {job.name} · {job.status}
            </b>{' '}
            {job.message} {fmt(job.elapsed_s, 1)} s · {job.completed}/
            {job.cases} solved · Case {job.case} · {job.iterations} completed
            orbits
            {active && (
              <button
                onClick={() =>
                  api('jobs/' + job.id + '/cancel', {}).catch((e) =>
                    warn(e.message),
                  )
                }
              >
                Cancel
              </button>
            )}
          </div>
          {active && (
            <div
              className="track pending"
              data-running="true"
              role="progressbar"
              aria-label="Computing"
            >
              <div className="fill" />
            </div>
          )}
        </article>
      )}
      {job && active && job.orbit_errors_K?.length > 0 && (
        <Plot
          title={'Live computation · case ' + job.case + ' · periodic error'}
          axis="Completed orbit"
          unit="Error (K)"
          x={job.orbit_errors_K.map((_, i) => i + 2)}
          y={{
            Error: job.orbit_errors_K,
            'Tolerance limit': job.orbit_errors_K.map(
              () => +job.config.periodic_K,
            ),
          }}
        />
      )}
      {job && active && !!job.study && job.evaluations?.length > 0 && (
        <StudyResults record={{ job, results: job.evaluations }} />
      )}
      {tab === 0 && (
        <>
          <div className="lab-grid">
            <article>
              <details open>
                <summary>Mission configuration</summary>
                <div className="lab-row">
                  <button
                    onClick={() => reset(cat.presets.baseline, 'Baseline run')}
                  >
                    Baseline
                  </button>
                  <button
                    onClick={() =>
                      reset(cat.presets.optimized, 'Passive design')
                    }
                  >
                    Optimized
                  </button>
                  <button onClick={() => reset(config, 'Custom mission')}>
                    Custom copy
                  </button>
                </div>
                <p>
                  3U · 4 kg · Nadir pointing · Fixed geometry. Optimized preset
                  is a Python candidate only.
                </p>
                <label>
                  Experiment name
                  <input
                    maxLength={64}
                    value={name}
                    onChange={(e) => rename(e.target.value)}
                  />
                </label>
                <label>
                  Thermal model
                  <select
                    value={config.model}
                    onChange={(e) => set({ ...config, model: e.target.value })}
                  >
                    <option value="network">10-node network</option>
                    <option value="single">Single node</option>
                  </select>
                </label>
                {Object.entries(groups).map(([g, keys]) => (
                  <details key={g} open={g === 'Circular orbit'}>
                    <summary>{g}</summary>
                    {g === 'Spacecraft' && (
                      <small>
                        Network power scales the original 10 / 60 / 30% battery,
                        electronics and payload split.
                      </small>
                    )}
                    {g === 'Advanced solver' && (
                      <small>
                        RK45 · step bounds solver and output spacing. rtol and
                        atol control integration error. Equal orbit counts fix
                        duration.
                      </small>
                    )}
                    {(keys as string[]).map((k) => {
                      if (
                        k === 'bulk_cp_J_kgK'
                          ? config.model !== 'single'
                          : config.model === 'single' &&
                            /^(battery|electronics|payload)_/.test(k)
                      )
                        return null
                      const f = cat.fields[k],
                        props = {
                          min: f.minimum,
                          max: f.maximum,
                          step: f.type === 'integer' ? 1 : 'any',
                          value: config[k],
                          onChange: (e: React.ChangeEvent<HTMLInputElement>) =>
                            set({
                              ...config,
                              [k]: e.target.value === '' ? '' : +e.target.value,
                            }),
                        }
                      return (
                        <div
                          key={k}
                          title={
                            units(k) + ' · ' + f.minimum + ' to ' + f.maximum
                          }
                        >
                          <label>
                            {units(k)}
                            <input type="number" {...props} />
                          </label>
                          <input
                            aria-label={units(k) + ' slider'}
                            type="range"
                            {...props}
                          />
                        </div>
                      )
                    })}
                  </details>
                ))}
              </details>
            </article>
            <div>
              <article>
                <h2>Analytical orbit preview</h2>
                {invalid ? (
                  <p role="alert">{invalid}</p>
                ) : preview ? (
                  <>
                    <div className="lab-stats">
                      {Object.entries({
                        'Period · min': preview.period_s / 60,
                        'Speed · km/s': preview.velocity_m_s / 1000,
                        'Shadow · min': preview.eclipse_s / 60,
                        'Sunlight · min': preview.sunlight_s / 60,
                        'Eclipse · %': preview.eclipse_fraction * 100,
                      }).map(([k, v]) => (
                        <div key={k}>
                          {k}
                          <b>{fmt(v)}</b>
                        </div>
                      ))}
                    </div>
                    <Suspense fallback={<i className="spinner" />}>
                      <Scene
                        earth
                        lab
                        time={0}
                        m={missionFor(m, config, preview.period_s)}
                      />
                    </Suspense>
                  </>
                ) : (
                  <i className="spinner" />
                )}
                <p>
                  Circular orbit · cylindrical shadow · No thermal solution
                  until you run the solver.
                </p>
                <div className="lab-row">
                  <button
                    className="run"
                    disabled={disabled}
                    onClick={() => send('jobs')}
                  >
                    Run Simulation
                  </button>
                  <button
                    disabled={disabled}
                    onClick={() => send('experiments')}
                  >
                    Save configuration
                  </button>
                  <button
                    onClick={() => reset(cat.presets.baseline, 'Baseline run')}
                  >
                    Reset
                  </button>
                </div>
              </article>
            </div>
          </div>
        </>
      )}
      {(tab === 2 || tab === 3) && (
        <Studio
          key={tab}
          opt={tab === 3}
          c={config}
          send={send}
          disabled={disabled}
        />
      )}
      <Player
        enabled={interactive}
        key={(record?.job.id ?? 'draft') + index}
        period={result?.period_s ?? m.period}
        count={result?.orbits ?? 0}
      >
        {tab === 1 && (
          <Library
            m={m}
            cat={cat}
            jobs={jobs}
            warn={warn}
            open={(d) => {
              show(d)
              pick(0)
            }}
            copy={(c, n) => {
              reset(c, n)
              visit(0)
            }}
            refresh={refresh}
          />
        )}
        {tab === 4 && <Exchange config={config} result={result} warn={warn} />}
        {record && (
          <article>
            <h2>
              {record.job.name} · {record.job.status}
            </h2>
            <small>
              {record.job.created} · {record.job.id}
            </small>
            <details>
              <summary>Stored inputs · independent of draft</summary>
              <small>
                Model {record.job.version} · Input {record.job.input_hash}
              </small>
              {Object.entries(record.job.config).map(([k, v]) => (
                <p key={k}>
                  {units(k)} · {v}
                </p>
              ))}
            </details>
          </article>
        )}
        {!!record?.job.study && (
          <>
            <StudyResults record={record} pick={pick} />
            <label>
              Evaluation
              <select value={index} onChange={(e) => pick(+e.target.value)}>
                {record.results.map((_, i) => (
                  <option key={i} value={i}>
                    Case {i + 1}
                  </option>
                ))}
              </select>
            </label>
            {['Cancelled', 'Failed'].includes(record.job.status) && (
              <button
                disabled={!!active}
                onClick={() => {
                  if (confirm('Resume checkpointed study?'))
                    api<Job>(
                      'jobs/' + record.job.id + '/resume?confirm=true',
                      {},
                    )
                      .then(track)
                      .catch((e) => warn(e.message))
                }}
              >
                Resume study
              </button>
            )}
          </>
        )}
        {result && (
          <details>
            <summary>Evaluated inputs · case {index + 1}</summary>
            {Object.entries(result.config).map(([k, v]) => (
              <small key={k}>
                {units(k)} · {v}
              </small>
            ))}
            <button
              onClick={() => {
                reset(result.config, 'Candidate copy')
                visit(0)
              }}
            >
              Duplicate case
            </button>
          </details>
        )}
        {result && <LabResults key={record.job.id + index} m={m} r={result} />}
      </Player>
    </div>
  )
}
