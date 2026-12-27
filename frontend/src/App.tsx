import {
  Component,
  useEffect,
  useLayoutEffect,
  useState,
  type ReactNode,
} from 'react'
import { parseMission, type Mission } from './mission'
import { replayStartup, runStartup, showFailure } from './startup'

type Workspace = {
  Dashboard: typeof import('./Dashboard').default
  mission: Mission
}

class Boundary extends Component<{
  children: ReactNode
  onFailure: () => void
}> {
  state = { failed: false }
  static getDerivedStateFromError() {
    return { failed: true }
  }
  componentDidCatch() {
    this.props.onFailure()
  }
  render() {
    return this.state.failed ? null : this.props.children
  }
}

async function readMission(signal: AbortSignal) {
  const response = await fetch('./mission.json', { signal, cache: 'no-cache' })
  if (!response.ok) throw Error('Snapshot unavailable')
  return parseMission(await response.json())
}

export default function App() {
  const [workspace, ready] = useState<Workspace>()
  const [error, fail] = useState('')
  const [attempt, retry] = useState(0)
  const [intro, setIntro] = useState<'launch' | 'replay' | 'off'>('launch')

  useEffect(() => {
    const controller = new AbortController()
    const signal = controller.signal
    // Fonts have system fallbacks. Widget-specific modules load independently.
    const fonts = Promise.allSettled([
      document.fonts.load('600 14px Inter', 'TANIT'),
      document.fonts.load('13px "JetBrains Mono"', '0123456789'),
    ])
    Promise.all([
      readMission(signal).catch(() => {
        throw Error(
          'Missing or incompatible mission.json. Check the connection or regenerate the snapshot with export_dashboard.py.',
        )
      }),
      import('./Dashboard').catch(() => {
        throw Error(
          'Dashboard resources unavailable. Check the connection and retry.',
        )
      }),
      fonts,
    ])
      .then(([mission, module]) => {
        if (!signal.aborted) ready({ mission, Dashboard: module.default })
      })
      .catch((e: Error) => {
        if (!signal.aborted) fail(e.message)
      })
    return () => controller.abort()
  }, [attempt])

  useLayoutEffect(() => {
    if (error) {
      showFailure(error, () => {
        ready(undefined)
        setIntro('launch')
        fail('')
        retry((n) => n + 1)
      })
      return
    }
    if (intro !== 'off')
      return runStartup(!!workspace, intro === 'replay', () => setIntro('off'))
  }, [workspace, intro, error])

  if (!workspace || error) return null
  const { Dashboard, mission } = workspace
  return (
    <Boundary
      key={attempt}
      onFailure={() =>
        fail(
          'Unable to display the workspace. Check mission.json and browser graphics support.',
        )
      }
    >
      <Dashboard
        m={mission}
        interactive={intro === 'off'}
        replay={() => {
          replayStartup()
          setIntro('replay')
        }}
      />
    </Boundary>
  )
}
