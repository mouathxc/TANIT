import { LabClock } from './playback'
import { useContext } from 'react'
import { useVisibility } from './motion'
import { useRef, useEffect, useState } from 'react'
import Plotly from 'plotly.js-basic-dist-min'
import type { Values } from './labTypes'
export default function ScientificPlot({
  x,
  y,
  title,
  axis,
  unit,
  cursor: position,
  follow,
  bar = false,
}: {
  x: number[] | string[]
  y: Values
  title: string
  axis: string
  unit: string
  follow?: 'phase' | 'seconds'
  cursor?: number
  bar?: boolean
}) {
  const clock = useContext(LabClock)
  const cursor =
    follow && clock
      ? follow === 'phase'
        ? (100 * clock.phase) / clock.period
        : clock.elapsed
      : position
  const ref = useRef<HTMLDivElement>(null)
  const card = useRef<HTMLElement>(null)
  const marker = useRef<HTMLDivElement>(null)
  const visible = useVisibility(card)
  const mounted = useRef(false)
  const prior = useRef('')
  const [frame, setFrame] = useState<{
    left: number
    top: number
    height: number
    width: number
    range: number[]
  }>()
  useEffect(() => {
    const el = ref.current!
    return () => {
      Plotly.purge(el)
      mounted.current = false
    }
  }, [])
  useEffect(() => {
    const el = ref.current!
    const revision = title + ' ' + axis + ' ' + unit
    if (
      prior.current &&
      prior.current !== revision &&
      document.documentElement.dataset.motion === 'on' &&
      el.closest('.in-view')
    )
      el.animate([{ opacity: 0.35 }, { opacity: 1 }], { duration: 600 })
    prior.current = revision
    const traces = Object.entries(y).map(([name, values]) => ({
      name,
      type: bar ? 'bar' : 'scatter',
      orientation: bar ? 'h' : undefined,
      x: bar ? values : x,
      y: bar ? x : values,
      mode: x.length > 80 ? 'lines' : 'lines+markers',
      marker: { size: x.length > 80 ? 0 : 6 },
      line: { width: 2, dash: name.includes('limit') ? 'dot' : 'solid' },
    }))
    const style = { gridcolor: '#243a53', automargin: true }
    void Plotly.react(
      el,
      traces,
      {
        paper_bgcolor: 'transparent',
        plot_bgcolor: 'transparent',
        font: { color: '#c3d8ec', family: 'Inter' },
        colorway: [
          '#38bdf8',
          '#fbbf24',
          '#34d399',
          '#fb7185',
          '#b794ff',
          '#edf4ff',
          '#d569ce',
        ],
        margin: { t: 30, l: 60, b: 52, r: 20 },
        height: 345,
        legend: { orientation: 'h', y: -0.28 },
        xaxis: { ...style, title: { text: bar ? unit : axis } },
        yaxis: { ...style, title: { text: bar ? axis : unit } },
        hovermode: 'x unified',
        uirevision: revision,
        transition: { duration: 0 },
      },
      {
        responsive: true,
        displaylogo: false,
        toImageButtonOptions: { filename: 'TANIT-' + title },
      },
    )
    const graph = el as HTMLDivElement & {
      on: (event: string, fn: () => void) => void
      _fullLayout?: {
        xaxis: { _offset: number; _length: number; range: number[] }
        yaxis: { _offset: number; _length: number }
      }
    }
    if (!mounted.current) {
      const measure = () => {
        const axes = graph._fullLayout
        if (axes)
          setFrame({
            left: axes.xaxis._offset,
            top: axes.yaxis._offset,
            height: axes.yaxis._length,
            width: axes.xaxis._length,
            range: axes.xaxis.range.slice(),
          })
      }
      graph.on('plotly_afterplot', measure)
      measure()
      mounted.current = true
    }
  }, [x, y, title, axis, unit, bar])
  const ratio =
    frame && cursor !== undefined
      ? (cursor - frame.range[0]) / (frame.range[1] - frame.range[0])
      : -1
  function csv() {
    const quote = (v: string | number) =>
      typeof v === 'string' ? '"' + v.replaceAll('"', '""') + '"' : v
    const cols = Object.values(y)
    const rows = [
      [axis, ...Object.keys(y).map((n) => n + ' · ' + unit)],
      ...x.map((v, i) => [v, ...cols.map((a) => a[i])]),
    ]
    const a = document.createElement('a')
    a.href = URL.createObjectURL(
      new Blob([rows.map((r) => r.map(quote).join(',')).join('\n')], {
        type: 'text/csv',
      }),
    )
    a.download = 'TANIT-chart.csv'
    a.click()
    setTimeout(() => URL.revokeObjectURL(a.href), 1000)
  }
  return (
    <article ref={card} className="science-plot">
      <h3>{title}</h3>
      <div style={{ position: 'relative' }}>
        <div ref={ref} aria-label={title} />
        {visible && frame && ratio >= 0 && ratio <= 1 && (
          <div
            ref={marker}
            aria-hidden
            className="graph-cursor"
            data-position={cursor}
            style={{
              position: 'absolute',
              pointerEvents: 'none',
              top: frame.top,
              height: frame.height,
              left: frame.left,
              width: 1,
              background: '#edf4ff',
              transform: 'translateX(' + ratio * frame.width + 'px)',
            }}
          />
        )}
      </div>
      <div className="plot-actions">
        <button onClick={csv}>Chart CSV</button>
        <button
          onClick={() =>
            document.fullscreenElement
              ? document.exitFullscreen()
              : card.current?.requestFullscreen()
          }
        >
          Toggle fullscreen
        </button>
      </div>
      <small>Drag to zoom · Double-click to reset · Camera exports PNG</small>
    </article>
  )
}
