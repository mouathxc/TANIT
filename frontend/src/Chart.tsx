import { memo, useCallback, useRef, useState, useEffect, useMemo } from 'react'
import { Download, ImageDown, ZoomIn, ZoomOut } from 'lucide-react'
import { fmt, nearest, type Series } from './mission'

const colors = [
  '#38BDF8',
  '#C4B5FD',
  '#F1AD85',
  '#91D8E3',
  '#FFACD7',
  '#EDF4FF',
  '#A6BDF3',
]
const limit = (name: string) => name.endsWith(' limit')
function download(data: string, file: string, type: string) {
  const a = document.createElement('a')
  a.href = URL.createObjectURL(new Blob([data], { type }))
  a.download = file
  a.click()
  setTimeout(() => URL.revokeObjectURL(a.href), 1000)
}
interface Props {
  x: number[]
  lines: Series
  unit: string
  axis?: string
  absolute?: boolean
  cursor?: number
  seek?: (value: number) => void
}
function Plot({ x, lines, unit, axis = 'min', cursor, seek, absolute }: Props) {
  const [kelvin, changeTemp] = useState(false)
  const [seconds, changeTime] = useState(false)
  const temp = unit === '°C' && kelvin
  const value = (n: number) => (temp ? n + 273.15 : n)
  const displayUnit = temp ? 'K' : unit
  const timeUnit = axis === 'min' && seconds ? 's' : axis
  const tick = (n: number) => (timeUnit === 's' ? n * 60 : n)
  const svg = useRef<SVGSVGElement>(null)
  const [size, setSize] = useState([450, 205])
  const battery = !!lines.Baseline && !!lines.Selected
  const [hidden, hide] = useState<string[]>(() =>
    battery ? ['Upper limit'] : [],
  )
  const color = (n: string) =>
    limit(n)
      ? '#B9C8DA'
      : battery && n === 'Baseline'
        ? '#FB7185'
        : battery
          ? '#38BDF8'
          : colors[Object.keys(lines).indexOf(n)]
  const yLabel =
    unit === '°C'
      ? 'Temperature (' + displayUnit + ')'
      : unit === 'W'
        ? 'Power (W)'
        : unit === 'cos θ'
          ? 'Incidence (cos θ)'
          : unit === '0 / 1'
            ? 'Shadow (0 / 1)'
            : axis === 'orbit'
              ? 'Mismatch (K)'
              : 'Temperature (K)'
  const xLabel =
    axis === 'orbit'
      ? 'Orbit number'
      : cursor !== undefined && !absolute
        ? 'Time in orbit (' + timeUnit + ')'
        : 'Elapsed time (' + timeUnit + ')'
  const [hover, setHover] = useState<number>()
  const [zoom, setZoom] = useState(1)
  const [center, setCenter] = useState(0.5)
  useEffect(() => {
    const observer = new ResizeObserver(([e]) =>
      setSize([
        Math.max(230, e.contentRect.width),
        Math.max(160, e.contentRect.height),
      ]),
    )
    observer.observe(svg.current!)
    return () => observer.disconnect()
  }, [])
  const [w, h] = size
  const names = Object.keys(lines)
  const visible = useMemo(
    () => Object.keys(lines).filter((n) => !hidden.includes(n)),
    [lines, hidden],
  )
  const range = (x.at(-1)! - x[0]) / zoom
  const start = x[0] + (x.at(-1)! - x[0] - range) * center
  const end = start + range
  const left = 61,
    right = w - 23
  const X = useCallback(
    (v: number) => left + ((v - start) / range) * (right - left),
    [start, range, right],
  )
  const lo = nearest(x, start),
    hi = nearest(x, end)
  const { min, max, paths } = useMemo(() => {
    let a = Infinity,
      b = -Infinity
    for (const n of visible)
      for (let i = lo; i <= hi; i++) {
        a = Math.min(a, lines[n][i])
        b = Math.max(b, lines[n][i])
      }
    const pad = (b - a || 1) * (lines.Baseline ? 0.14 : 0.1)
    const min = a - pad,
      max = b + pad
    const paths = visible.map((n) =>
      lines[n]
        .slice(lo, hi + 1)
        .map(
          (v, i) =>
            fmt(X(x[i + lo]), 1) +
            ',' +
            fmt(13 + ((max - v) / (max - min)) * (h - 43), 1),
        )
        .join(' '),
    )
    return { min, max, paths }
  }, [lines, x, lo, hi, h, visible, X])
  const selected =
    hover ?? (cursor === undefined ? undefined : nearest(x, cursor))
  const sample = Math.max(lo, Math.min(hi, selected ?? lo))
  const precision = max - min < 0.1 ? 4 : max - min < 2 ? 2 : 1
  function index(e: React.PointerEvent<SVGSVGElement>) {
    const px = e.clientX - e.currentTarget.getBoundingClientRect().left
    return nearest(
      x,
      start + range * Math.min(1, Math.max(0, (px - left) / (right - left))),
    )
  }
  return (
    <div className="chart">
      <div className="tools">
        {names.map((n) => (
          <button
            key={n}
            style={{ color: color(n) }}
            aria-pressed={!hidden.includes(n)}
            onClick={() =>
              hide(
                hidden.includes(n)
                  ? hidden.filter((k) => k !== n)
                  : visible.length > 1
                    ? [...hidden, n]
                    : hidden,
              )
            }
          >
            {limit(n) || n === 'Baseline' ? '┄' : '━'} {n}
            {limit(n) ? ' ' + fmt(value(lines[n][0])) + ' ' + displayUnit : ''}
          </button>
        ))}
      </div>
      <input
        className="sample"
        type="range"
        aria-label={'Inspect samples · ' + names.join(', ')}
        min={lo}
        max={hi}
        step={1}
        value={sample}
        aria-valuetext={[
          fmt(tick(x[sample])) + ' ' + timeUnit,
          ...visible.map(
            (n) =>
              n +
              ' ' +
              fmt(value(lines[n][sample]), Math.max(precision, 2)) +
              ' ' +
              displayUnit,
          ),
        ].join(', ')}
        onFocus={() => setHover(sample)}
        onBlur={() => setHover(undefined)}
        onKeyDown={(e) => {
          if (e.key === 'Escape') setHover(undefined)
        }}
        onChange={(e) => {
          const i = Number(e.target.value)
          setHover(i)
          seek?.(x[i])
        }}
      />
      <div className="axis-title">{yLabel}</div>
      <svg
        ref={svg}
        role="img"
        aria-label={visible.join(', ') + ' · ' + yLabel + ' · ' + xLabel}
        onPointerMove={(e) => setHover(index(e))}
        onPointerLeave={() => setHover(undefined)}
        onPointerDown={(e) => seek?.(x[index(e)])}
        width="100%"
        height="100%"
        viewBox={`0 0 ${w} ${h}`}
      >
        {[0, 1, 2, 3, 4].map((i) => (
          <g
            key={i}
            transform={'translate(0 ' + (13 + ((h - 43) * i) / 4) + ')'}
          >
            <path
              d={`M${left} 0 H${right}`}
              stroke="#34465e"
              strokeDasharray="3 4"
            />
            <text x={left - 7} y={4} textAnchor="end">
              {fmt(value(max - ((max - min) * i) / 4), precision)}
            </text>
          </g>
        ))}
        {(w < 335 ? [0, 0.5, 1] : [0, 0.25, 0.5, 0.75, 1]).map((k) => (
          <text key={k} x={X(start + k * range)} y={h - 9} textAnchor="middle">
            {fmt(tick(start + k * range), range < 10 ? 1 : 0)}
          </text>
        ))}
        {paths.map((p, i) => (
          <polyline
            key={visible[i]}
            points={p}
            stroke={color(visible[i])}
            strokeDasharray={
              limit(visible[i])
                ? '6 5'
                : visible[i] === 'Baseline'
                  ? '9 3'
                  : undefined
            }
            strokeWidth={limit(visible[i]) ? 1.25 : 2.25}
            fill="none"
            strokeLinejoin="round"
          />
        ))}
        {battery &&
          ['Baseline', 'Selected']
            .filter((n) => visible.includes(n))
            .map((n) => {
              const v = Math.min(...lines[n]),
                j = lines[n].indexOf(v)
              if (j < lo || j > hi) return null
              const px = X(x[j]),
                py = 13 + ((max - v) / (max - min)) * (h - 43)
              return (
                <g key={n} fill={color(n)}>
                  <circle
                    cx={px}
                    cy={py}
                    r={4.5}
                    stroke="#071424"
                    strokeWidth="2"
                  />
                  <text
                    x={px}
                    y={py - 16}
                    textAnchor={
                      px > w - 90 ? 'end' : px < 120 ? 'start' : 'middle'
                    }
                  >
                    {fmt(value(v))} {displayUnit}
                  </text>
                </g>
              )
            })}
        {selected !== undefined &&
          x[selected] >= start &&
          x[selected] <= end && (
            <path
              d={`M${X(x[selected])} 8 V${h - 30}`}
              stroke="#fff"
              strokeOpacity=".72"
              strokeDasharray="4 3"
            />
          )}
      </svg>
      {hover !== undefined && (
        <div
          className="tip"
          style={{ [X(x[hover]) > w / 2 ? 'left' : 'right']: 10 }}
        >
          {fmt(tick(x[hover]))} {timeUnit}
          {visible.map((n) => (
            <div key={n}>
              {n} {fmt(value(lines[n][hover]), Math.max(precision, 2))}{' '}
              {displayUnit}
            </div>
          ))}
        </div>
      )}
      <div className="tools chart-axis">
        <span>{xLabel}</span>
        {unit === '°C' && (
          <button
            title="Switch temperature units"
            onClick={() => changeTemp(!kelvin)}
          >
            {displayUnit}
          </button>
        )}
        {axis === 'min' && (
          <button
            title="Switch time units"
            onClick={() => changeTime(!seconds)}
          >
            {timeUnit}
          </button>
        )}
        {zoom > 1 && (
          <input
            type="range"
            aria-label="Pan"
            min="0"
            max="1"
            step=".01"
            value={center}
            onChange={(e) => setCenter(+e.target.value)}
          />
        )}
        <button
          title="Zoom in"
          disabled={zoom >= 8 || hi - lo < 6}
          onClick={() => setZoom(zoom * 2)}
        >
          <ZoomIn />
        </button>
        <button
          title="Zoom out"
          disabled={zoom === 1}
          onClick={() => setZoom(zoom / 2)}
        >
          <ZoomOut />
        </button>
        <button
          title="Export plotted samples as CSV"
          onClick={() =>
            download(
              [
                [axis, ...visible.map((n) => n + ' (' + unit + ')')],
                ...x
                  .slice(lo, hi + 1)
                  .map((v, i) => [v, ...visible.map((n) => lines[n][i + lo])]),
              ]
                .map((r) => r.join(','))
                .join('\n'),
              'samples.csv',
              'text/csv',
            )
          }
        >
          <Download />
        </button>
        <button
          title="Export SVG chart"
          onClick={() =>
            download(
              `<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h + 50}" style="background:#091424;fill:white;font:11px monospace"><text x="8" y="14">${yLabel} · ${xLabel}</text><g transform="translate(0 24)">${svg.current!.innerHTML}</g>${visible.map((n, i) => `<text x="${5 + (i * w) / visible.length}" y="${h + 42}" fill="${color(n)}">${n}</text>`).join('')}</svg>`,
              'plot.svg',
              'image/svg+xml',
            )
          }
        >
          <ImageDown />
        </button>
      </div>
    </div>
  )
}

// Input data is immutable for the lifetime of the loaded mission.
export const Chart = memo(
  Plot,
  (a, b) =>
    a.cursor === b.cursor &&
    a.unit === b.unit &&
    a.axis === b.axis &&
    a.x.length === b.x.length &&
    Object.keys(a.lines).join() === Object.keys(b.lines).join(),
)
