import { memo, useState } from 'react'
import { fmt, nearest, type Mission, type Series } from './mission'

function ThermalNetwork({
  m,
  series,
  elapsed,
  config,
  kelvin = false,
}: {
  m: Mission
  series: Series
  elapsed: number
  config?: Record<string, string | number>
  kelvin?: boolean
}) {
  const [selected, pick] = useState('battery')
  const i = nearest(series.time_s, elapsed)
  const temp = (name: string) => series[(config ? '' : 'T_') + name + '_C'][i]
  const display = (v: number) =>
    fmt(v + (kelvin ? 273.15 : 0)) + (kelvin ? ' K' : ' °C')
  const center = temp('structure')
  const links = m.configs.thermal_network.connections.map(
    ([from, to, g], j) => {
      const k = Number(config?.[from + '_conductance'] ?? g)
      const q = k * (temp(from) - temp(to))
      const x = j < 6 ? 65 + j * 114 : 151 + (j - 6) * 200,
        y = j < 6 ? 46 : 314
      const w = Math.abs(q)
      return {
        from,
        to,
        x,
        y,
        k,
        q,
        w,
        description:
          from +
          ' ' +
          display(temp(from)) +
          ' · ' +
          fmt(k, 5) +
          ' W/K · ' +
          fmt(w, 4) +
          ' W ' +
          (q > 0 ? 'to ' : q < 0 ? 'from ' : '↔ ') +
          to,
      }
    },
  )
  const node = (name: string, x: number, y: number, description: string) => {
    const hue = 220 * (1 - Math.max(0, Math.min(1, (temp(name) + 40) / 120)))
    return (
      <g
        key={name}
        tabIndex={0}
        role="button"
        aria-label={description}
        onClick={() => pick(name)}
        onFocus={() => pick(name)}
        onPointerEnter={() => pick(name)}
        onKeyDown={(e) => {
          if (e.key === 'Enter' || e.key === ' ') {
            e.preventDefault()
            pick(name)
          }
        }}
      >
        <title>{description}</title>
        <rect
          x={x - 54}
          y={y - 31}
          width={108}
          height={62}
          rx="14"
          stroke={name === selected ? 'white' : '#45607a'}
          fill={`hsl(${hue} 62% 23%)`}
        />
        <text x={x} y={y - 4}>
          {name}
        </text>
        <text x={x} y={y + 18}>
          {display(temp(name))}
        </text>
      </g>
    )
  }
  return (
    <section className="thermal-net">
      <h3>Conductive heat flow · {fmt(series.time_s[i])} s</h3>
      <p>
        Heat travels from warmer nodes to cooler ones. Select a node to inspect
        its link.
      </p>
      <div className="network-scroll">
        <svg viewBox="0 0 700 360" aria-label="Ten-node thermal network">
          {links.map(({ from, x, y, q, w, description }) => (
            <g key={from}>
              <title>{description}</title>
              <path
                d={`M${x} ${y} L350 180`}
                stroke="#547083"
                strokeWidth="2"
              />
              {w > 0 && (
                <path
                  className="heat-flow"
                  d={q > 0 ? `M${x} ${y} L350 180` : `M350 180 L${x} ${y}`}
                  stroke={w >= 5 ? '#fbbf24' : '#62d4ff'}
                  strokeWidth={1 + Math.min(w, 8) * 0.55}
                  strokeDasharray="7 9"
                />
              )}
              <text
                x={(x + 350) / 2}
                y={(y + 180) / 2}
                stroke="#08182b"
                strokeWidth="5"
                paintOrder="stroke"
              >
                {q === 0 ? '–' : q > 0 === y < 180 ? '↓' : '↑'}
              </text>
            </g>
          ))}
          {links.map((l) => node(l.from, l.x, l.y, l.description))}
          {node('structure', 350, 180, 'Structure · ' + display(center))}
        </svg>
      </div>
      <b>
        {links.find((l) => l.from === selected)?.description ??
          'Structure · ' +
            display(center) +
            ' · ' +
            fmt(
              links.reduce((s, l) => s + l.q, 0),
              4,
            ) +
            ' W net conduction into structure'}
      </b>
      <small>
        Blue to red · −40 to 80 °C, saturated outside. Link width scales to 8 W.
        Amber ≥5 W. Flow = conductance × temperature difference. Dash speed is
        illustrative.
      </small>
    </section>
  )
}

export default memo(
  ThermalNetwork,
  (a, b) =>
    a.series === b.series &&
    a.m === b.m &&
    a.config === b.config &&
    a.kelvin === b.kelvin &&
    nearest(a.series.time_s, a.elapsed) === nearest(b.series.time_s, b.elapsed),
)
