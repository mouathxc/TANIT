import { Moon, Sun, Pause, Play, RotateCcw } from 'lucide-react'
import type { Playback } from './playback'
import { fmt } from './mission'
export default function Timeline({
  clock: c,
  eclipse,
  lab = false,
}: {
  clock: Playback
  eclipse?: number
  lab?: boolean
}) {
  const [id, percent] = [lab ? 'lab-time' : 'time', (100 * c.time) / c.duration]
  const display = c.done ? '100' : Math.min(99.9, percent).toFixed(1)
  const known = eclipse != null
  eclipse = eclipse ?? 0
  const shadow = Math.abs(c.phase - c.period / 2) < eclipse / 2
  return (
    <div className="transport">
      <section
        className="clock"
        aria-label="Recorded simulation playback"
        data-running={c.running}
        data-done={c.done}
      >
        <button
          title={
            c.done
              ? 'Replay orbit'
              : c.playing
                ? 'Pause simulation'
                : 'Play simulation'
          }
          aria-label={
            c.playing ? 'Pause simulated playback' : 'Start simulated playback'
          }
          onClick={c.toggle}
        >
          {c.done ? <RotateCcw /> : c.playing ? <Pause /> : <Play />}
        </button>
        <label htmlFor={id}>
          Simulated playback · {c.speed}×
          <b>
            {fmt(c.time / 60)} / {fmt(c.duration / 60)} min
          </b>
        </label>
        <div className="flux">
          <div className="track">
            <div className="fill" style={{ width: percent + '%' }} />
          </div>
          {Array.from({ length: Math.round(c.duration / c.period) }, (_, i) => (
            <div
              className="shadow-band"
              key={i}
              style={{
                left:
                  (100 * ((i + 0.5) * c.period - eclipse / 2)) / c.duration +
                  '%',
                width: (100 * eclipse) / c.duration + '%',
              }}
            />
          ))}
          <input
            id={id}
            type="range"
            min={0}
            max={c.duration}
            step="any"
            value={c.time}
            aria-valuetext={
              display + '% · orbit ' + c.orbit + ' · ' + fmt(c.elapsed) + ' s'
            }
            onChange={(e) => c.seek(e.target.valueAsNumber)}
          />
        </div>
        <strong className="percentage">{display}%</strong>
        <span>
          {!known ? 'No shadow data' : shadow ? <Moon /> : <Sun />}
          {known && (shadow ? 'Eclipse' : 'Sunlight')}
        </span>
      </section>
      <div className="transport-tools">
        <button onClick={() => c.seek(0)}>Restart</button>
        <select
          aria-label="Playback speed"
          value={c.speed}
          onChange={(e) => c.rate(+e.target.value)}
        >
          {[0.25, 0.5, 1, 2, 5, 10, 120].map((n) => (
            <option value={n} key={n}>
              {n}×
            </option>
          ))}
        </select>
        <button aria-pressed={c.loop} onClick={() => c.repeat(!c.loop)}>
          Loop
        </button>
        <button onClick={c.switchScope}>
          {c.all ? 'Show final orbit' : 'Show full history'}
        </button>
        <output>
          Orbit {c.orbit} · {fmt((100 * c.phase) / c.period, 1)}% phase ·{' '}
          {fmt(c.elapsed, 1)} s {c.done ? ' · Complete' : ''}
        </output>
      </div>
      <small>
        {lab
          ? 'Stored solver output'
          : 'Baseline network clock · final-orbit comparisons use phase'}{' '}
        · Marker moves continuously. Values use nearest recorded samples.
      </small>
    </div>
  )
}
