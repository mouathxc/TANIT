import { useLayoutEffect, useRef } from 'react'
import type { Step } from './learning'
export default function Tour({
  steps,
  index,
  change,
  close,
}: {
  steps: Step[]
  index: number
  change: (i: number) => void
  close: (done: boolean) => void
}) {
  const ref = useRef<HTMLDialogElement>(null)
  const current = steps[index]
  const last = index === steps.length - 1
  useLayoutEffect(() => {
    const dialog = ref.current!
    dialog.showModal()
    return () => dialog.close()
  }, [])
  useLayoutEffect(() => {
    const dialog = ref.current!
    const target = document.querySelector<HTMLElement>(
      '[data-tour-active="true"]',
    )
    if (!target) return
    function position() {
      const rect = target!.getBoundingClientRect()
      const gap = 14
      const dw = dialog.offsetWidth,
        dh = dialog.offsetHeight
      const beside =
        innerWidth - rect.right > dw + 2 * gap || rect.left > dw + 2 * gap
      const top = beside
        ? Math.max(gap, (innerHeight - rect.height) / 2)
        : Math.max(gap, (innerHeight - dh - rect.height) / 2)
      window.scrollBy({ top: rect.top - top, behavior: 'instant' })
      const box = target!.getBoundingClientRect()
      const x = beside
        ? innerWidth - box.right > dw + 2 * gap
          ? box.right + gap
          : box.left - dw - gap
        : (innerWidth - dw) / 2
      const y = beside ? box.top + (box.height - dh) / 2 : box.bottom + gap
      dialog.style.left = x + 'px'
      dialog.style.top = Math.max(8, Math.min(y, innerHeight - dh - 10)) + 'px'
    }
    position()
    dialog.querySelector('h2')?.focus({ preventScroll: true })
    const observer = new ResizeObserver(position)
    observer.observe(target)
    observer.observe(dialog)
    window.addEventListener('resize', position)
    return () => {
      observer.disconnect()
      window.removeEventListener('resize', position)
    }
  }, [index])
  function next() {
    if (last) close(true)
    else change(index + 1)
  }
  return (
    <dialog
      className="tour"
      ref={ref}
      aria-labelledby="tour-title"
      aria-describedby="tour-copy"
      onCancel={(e) => {
        e.preventDefault()
        close(false)
      }}
      onKeyDown={(e) => {
        if (e.key === 'ArrowRight') {
          e.preventDefault()
          next()
        }
        if (e.key === 'ArrowLeft' && index > 0) {
          e.preventDefault()
          change(index - 1)
        }
      }}
    >
      <div key={index} className="tour-copy">
        <small>
          Guided tour · {index + 1} of {steps.length}
        </small>
        <progress
          value={index + 1}
          max={steps.length}
          aria-label="Tour progress"
        />
        <h2 id="tour-title" tabIndex={-1}>
          {current.title}
        </h2>
        <p id="tour-copy">{current.text}</p>
      </div>
      <div className="tour-actions">
        <button onClick={() => close(false)}>Skip</button>
        <button disabled={!index} onClick={() => change(index - 1)}>
          Previous
        </button>
        <button className="primary" onClick={next}>
          {last ? 'Finish' : 'Next'}
        </button>
      </div>
    </dialog>
  )
}
