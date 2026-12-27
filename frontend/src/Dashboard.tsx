import { MotionAllowed, useMotion } from './motion'
import { levelCStatus } from './mission.ts'
import { lazy, Suspense, useEffect, useMemo, useRef, useState } from 'react'
import {
  BookOpen,
  Route,
  LayoutDashboard,
  Orbit,
  Thermometer,
  SlidersHorizontal,
  ShieldCheck,
  PanelLeft,
  Settings2,
  GripVertical,
  Maximize2,
  Minimize2,
  ArrowLeft,
  ArrowRight,
  Columns2,
  EyeOff,
  RotateCcw,
} from 'lucide-react'
const Starfield = lazy(() =>
  import('./visualizations/Starfield').then((s) => ({ default: s.Starfield })),
)
import { OrbitTime } from './orbitTime'
import './flux.css'
import Timeline from './Timeline'
import { usePlayback } from './playback'
import { RecordedTime } from './orbitTime'
import './motion.css'
import { move, type Mission } from './mission'
import { panels, type Panel } from './Panels'

import Guide, { Intro, Explain } from './Guide'
import Tour from './Tour'
import { notes, firstVisit, rememberTour, tourSteps } from './learning'
import './guide.css'
import { Findings, Focus } from './Metrics'
import './hierarchy.css'

const Lab = lazy(() => import('./Lab'))
const pages = [
  'Overview',
  'Orbital Mechanics',
  'Thermal Analysis',
  'Passive Optimization',
  'Scientific Verification',
  'Research & Guide',
  'Simulation Lab',
]
const icons = [
  LayoutDashboard,
  Orbit,
  Thermometer,
  SlidersHorizontal,
  ShieldCheck,
  BookOpen,
  SlidersHorizontal,
]
const empty = {
  order: [] as string[],
  hidden: [] as string[],
  wide: [] as string[],
}
function saved(key: string) {
  try {
    const data = JSON.parse(localStorage.getItem(key) ?? 'null')
    if (
      data &&
      Object.keys(empty).every(
        (k) =>
          Array.isArray(data[k]) &&
          data[k].every((x: unknown) => typeof x === 'string'),
      )
    )
      return data as typeof empty
  } catch {
    /* Session-only layout */
  }
  return empty
}
function Grid({
  items,
  page,
  edit,
  target,
  info,
}: {
  items: Panel[]
  page: number
  edit: boolean
  target?: string
  info: ReturnType<typeof notes>
}) {
  const key = 'mission-layout-v1-' + page
  const [layout, update] = useState(() => saved(key))
  const [large, expand] = useState('')
  const dialog = useRef<HTMLDialogElement>(null)
  const names = items.map((i) => i[0])
  const order = [...new Set([...layout.order, ...names])].filter((k) =>
    names.includes(k),
  )
  const visible = order.filter(
    (k) => k === target || !layout.hidden.includes(k),
  )
  function change(next: typeof empty) {
    update(next)
    try {
      localStorage.setItem(key, JSON.stringify(next))
    } catch {
      /* Storage unavailable */
    }
  }
  function toggle(k: string, field: 'wide' | 'hidden') {
    const list = layout[field]
    change({
      ...layout,
      [field]: list.includes(k) ? list.filter((n) => n !== k) : [...list, k],
    })
  }
  function reorder(from: string, to: string) {
    change({ ...layout, order: move(order, from, to) })
  }
  useEffect(() => {
    if (large) dialog.current?.showModal()
  }, [large])
  return (
    <>
      {edit && (
        <section className="editor">
          <button onClick={() => change(empty)}>
            <RotateCcw /> Reset layout
          </button>
          {order.map((n) => (
            <label key={n}>
              <input
                type="checkbox"
                checked={visible.includes(n)}
                onChange={() => toggle(n, 'hidden')}
              />
              {n}
            </label>
          ))}
        </section>
      )}
      {!visible.length && <p>Open Layout to restore widgets.</p>}
      <div
        className="grid"
        data-default={
          !edit &&
          !layout.order.length &&
          !layout.hidden.length &&
          !layout.wide.length
        }
        data-page={page}
      >
        {visible.map((n, i) => {
          const [, content, width] = items.find((a) => a[0] === n)!
          return (
            <article
              key={n}
              data-tour-active={target === n}
              data-widget={n}
              style={{ animationDelay: Math.min(i, 5) * 38 + 'ms' }}
              className={
                (width === 2) !== layout.wide.includes(n) ? 'wide' : ''
              }
              onPointerMove={(e) => {
                const r = e.currentTarget.getBoundingClientRect()
                e.currentTarget.style.setProperty(
                  '--spot',
                  `${e.clientX - r.left}px ${e.clientY - r.top}px`,
                )
              }}
              onDragOver={(e) => e.preventDefault()}
              onDrop={(e) => {
                e.preventDefault()
                reorder(e.dataTransfer.getData('text/plain'), n)
              }}
            >
              <header>
                <button
                  className="grip"
                  title="Drag widget or use left and right arrows"
                  draggable
                  onKeyDown={(e) => {
                    if (e.key === 'ArrowLeft' || e.key === 'ArrowRight')
                      reorder(n, visible[i + (e.key === 'ArrowLeft' ? -1 : 1)])
                  }}
                  onDragStart={(e) => e.dataTransfer.setData('text/plain', n)}
                >
                  <GripVertical />
                </button>
                <h2>{n}</h2>
                <button title={'Expand ' + n} onClick={() => expand(n)}>
                  <Maximize2 />
                </button>
              </header>
              {edit && (
                <div className="tools">
                  <button
                    title="Earlier"
                    disabled={!i}
                    onClick={() => reorder(n, visible[i - 1])}
                  >
                    <ArrowLeft />
                  </button>
                  <button
                    title="Later"
                    disabled={i === visible.length - 1}
                    onClick={() => reorder(n, visible[i + 1])}
                  >
                    <ArrowRight />
                  </button>
                  <button
                    className="resize"
                    title="Toggle width"
                    onClick={() => toggle(n, 'wide')}
                  >
                    <Columns2 />
                  </button>
                  <button
                    title="Hide widget"
                    onClick={() => toggle(n, 'hidden')}
                  >
                    <EyeOff />
                  </button>
                </div>
              )}
              {large === n ? (
                <div className="skeleton" />
              ) : (
                <>
                  {content}
                  <Explain note={info[n]} />
                </>
              )}
            </article>
          )
        })}
      </div>
      {large && (
        <dialog aria-label={large} ref={dialog} onClose={() => expand('')}>
          <header>
            <h2>{large}</h2>
            <button title="Restore" onClick={() => dialog.current?.close()}>
              <Minimize2 />
            </button>
          </header>
          {items.find((a) => a[0] === large)?.[1]}
          <Explain note={info[large]} />
        </dialog>
      )}
    </>
  )
}

export default function Dashboard({
  m,
  interactive,
  replay,
}: {
  m: Mission
  interactive: boolean
  replay: () => void
}) {
  const motion = useMotion()
  const [help, setHelp] = useState(false)
  const [selected, navigate] = useState(0)
  const [step, change] = useState(firstVisit)
  const steps = useMemo(() => tourSteps(m), [m])
  const info = useMemo(() => notes(m), [m])
  const currentStep = interactive ? steps[step] : undefined
  const page = currentStep?.page ?? selected
  const launch = useRef<HTMLButtonElement>(null)
  function visit(i: number) {
    navigate(i)
    customize(false)
    if (innerWidth < 900) collapse(true)
    window.scrollTo(0, 0)
    requestAnimationFrame(() =>
      document.querySelector('h1')?.focus({ preventScroll: true }),
    )
  }
  function start() {
    customize(false)
    play(false)
    if (innerWidth < 900) collapse(true)
    change(0)
  }
  function close(done: boolean) {
    rememberTour(done)
    change(-1)
    window.scrollTo(0, 0)
    requestAnimationFrame(() => launch.current?.focus({ preventScroll: true }))
  }
  const [collapsed, collapse] = useState(innerWidth < 1150)
  const [edit, customize] = useState(false)
  const clock = usePlayback(
    m.period,
    Math.round(m.curves.network.time_s.at(-1)! / m.period),
    interactive && page < 5,
  )
  const { play, seek } = clock
  const grid = useMemo(
    () =>
      page >= 5 ? null : (
        <Grid
          key={page}
          target={currentStep?.target}
          info={info}
          items={panels(m, page, 0, seek)}
          page={page}
          edit={edit}
        />
      ),
    [m, page, currentStep, info, edit, seek],
  )
  return (
    <MotionAllowed.Provider value={motion.motion}>
      <div className={collapsed ? 'shell compact' : 'shell'}>
        {canRender && (
          <Suspense fallback={null}>
            <Starfield animate={motion.motion} />
          </Suspense>
        )}
        <aside>
          <button
            title="Toggle sidebar"
            aria-expanded={!collapsed}
            onClick={() => collapse(!collapsed)}
            aria-label="Toggle sidebar"
          >
            <img src="/tanit.svg" alt="TANIT" width="26" height="26" />
            <span className="nav-title">TANIT</span>
            <PanelLeft />
          </button>
          <nav aria-label="Mission views">
            <i style={{ transform: 'translateY(' + page * 52 + 'px)' }} />
            {pages.map((p, i) => {
              const Icon = icons[i]
              return (
                <button
                  key={p}
                  title={p}
                  aria-label={p}
                  aria-current={i === page ? 'page' : undefined}
                  onClick={() => visit(i)}
                >
                  <Icon />
                  <span>{p}</span>
                </button>
              )
            })}
          </nav>
        </aside>
        <main>
          <div className="brand">
            <div className="identity">
              <img src="/tanit-wordmark.svg" alt="TANIT" />
              <span>
                {page === 6
                  ? 'Simulation workspace'
                  : 'Research Workspace · Orbital Thermal Intelligence'}
              </span>
            </div>
            <a download href="./mission.json">
              Source snapshot ↓
            </a>
          </div>
          <header className="heading">
            <h1 tabIndex={-1}>{pages[page]}</h1>
            <div
              className="help"
              onBlur={(event) => {
                if (!event.currentTarget.contains(event.relatedTarget))
                  setHelp(false)
              }}
              onKeyDown={(event) => {
                if (event.key === 'Escape') {
                  setHelp(false)
                  launch.current?.focus()
                }
              }}
            >
              <button
                id="workspace-help"
                ref={launch}
                aria-expanded={help}
                aria-controls="help-actions"
                onClick={() => setHelp(!help)}
              >
                <Route /> Help
              </button>
              <div id="help-actions" hidden={!help}>
                <button
                  disabled={motion.reduced}
                  aria-pressed={motion.motion}
                  onClick={motion.toggle}
                >
                  Graph animations · {motion.motion ? 'On' : 'Off'}
                </button>
                <button
                  onClick={() => {
                    setHelp(false)
                    start()
                  }}
                >
                  Guided tour
                </button>
                <button
                  onClick={() => {
                    setHelp(false)
                    replay()
                  }}
                >
                  Replay Startup
                </button>
              </div>
            </div>
            {page < 5 && (
              <button aria-pressed={edit} onClick={() => customize(!edit)}>
                <Settings2 /> Layout
              </button>
            )}
          </header>
          {page === 6 ? (
            <Suspense
              fallback={
                <p role="status">
                  <i className="spinner" /> Opening Lab…
                </p>
              }
            >
              <Lab m={m} interactive={interactive} />
            </Suspense>
          ) : page === 5 ? (
            <Guide m={m} info={info} start={start} open={visit} />
          ) : (
            <>
              {page === 0 && (
                <Intro m={m} start={start} read={() => visit(5)} />
              )}
              {page === 0 ? (
                <Findings m={m} active={interactive && step === 0} />
              ) : (
                <Focus page={page} m={m} />
              )}
              <Timeline clock={clock} eclipse={m.eclipse} />
              <RecordedTime.Provider value={clock.elapsed}>
                <OrbitTime.Provider value={clock.phase}>
                  {grid}
                </OrbitTime.Provider>
              </RecordedTime.Provider>
            </>
          )}
          <footer>
            <div className="credit">
              <img src="/tanit-wordmark.svg" alt="TANIT" />
              <span>Developed by Mouath Chouchane</span>
            </div>
            <span>
              {page === 6
                ? 'Python predictions · No inherited verification'
                : 'COMSOL Level C · ' + levelCStatus}
            </span>
          </footer>
        </main>
        {currentStep && (
          <Tour steps={steps} index={step} change={change} close={close} />
        )}
      </div>
    </MotionAllowed.Provider>
  )
}
const canRender = !!document.createElement('canvas').getContext('webgl2')
