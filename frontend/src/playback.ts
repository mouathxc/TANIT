import { createContext } from 'react'
import { useCallback, useEffect, useState } from 'react'

export function usePlayback(period: number, orbits: number, enabled = true) {
  const [all, scope] = useState(false),
    [speed, rate] = useState(120),
    [loop, repeat] = useState(false)
  const [requested, play] = useState(false),
    [time, set] = useState(0)
  const duration = period * (all ? orbits : 1)
  const done = time >= duration
  const playing = requested && !done
  const running = playing && enabled
  const offset = all ? 0 : (orbits - 1) * period
  const elapsed = offset + time
  const orbit = all ? Math.min(orbits, Math.floor(time / period) + 1) : orbits
  const phase = done ? period : time % period
  const seek = useCallback(
    (t: number) => {
      play(false)
      set(Math.max(0, Math.min(duration, t)))
    },
    [duration],
  )
  useEffect(() => {
    if (!running) return
    let id: number,
      previous = performance.now()
    function frame(now: number) {
      const dt = (Math.max(0, now - previous) * speed) / 1000
      previous = now
      if (!document.hidden)
        set((t) => (loop ? (t + dt) % duration : Math.min(t + dt, duration)))
      id = requestAnimationFrame(frame)
    }
    function reset() {
      previous = performance.now()
    }
    document.addEventListener('visibilitychange', reset)
    id = requestAnimationFrame(frame)
    return () => {
      cancelAnimationFrame(id)
      document.removeEventListener('visibilitychange', reset)
    }
  }, [duration, speed, loop, running])
  return {
    playing,
    running,
    play,
    seek,
    time,
    period,
    duration,
    done,
    all,
    elapsed,
    orbit,
    phase,
    speed,
    rate,
    loop,
    repeat,
    toggle: () => {
      if (done) set(0)
      play(!playing)
    },
    switchScope: () => {
      play(false)
      set(all ? phase : elapsed)
      scope(!all)
    },
  }
}
export type Playback = ReturnType<typeof usePlayback>

export const LabClock = createContext<Playback | null>(null)
