// This surface exists before React. Keep it mounted across data loading and replay.
const screen = document.querySelector<HTMLElement>('#startup')!
const root = document.getElementById('root')!
const skip = screen.querySelector<HTMLButtonElement>('#skip-intro')!
const status = screen.querySelector<HTMLElement>('#startup-status')!
const errorPanel = screen.querySelector<HTMLElement>('#startup-error')!
const retry = errorPanel.querySelector('button')!
const reduced = matchMedia('(prefers-reduced-motion: reduce)')
const duration = 8000

export function replayStartup() {
  for (const key of ['exit', 'skipped', 'failed', 'waiting'])
    delete screen.dataset[key]
  root.inert = true
  screen.dataset.start = String(performance.now())
  screen.hidden = false
  skip.hidden = false
  skip.focus({ preventScroll: true })
}

export function showFailure(reason: string, retryAction: () => void) {
  delete screen.dataset.exit
  root.inert = true
  screen.hidden = false
  screen.dataset.failed = 'true'
  skip.hidden = true
  status.hidden = true
  errorPanel.hidden = false
  errorPanel.querySelector('p')!.textContent = reason
  retry.onclick = () => {
    retry.onclick = null
    errorPanel.hidden = true
    delete screen.dataset.failed
    screen.dataset.skipped = 'true'
    status.hidden = false
    status.textContent = 'Retrying workspace initialization...'
    retryAction()
  }
  retry.focus({ preventScroll: true })
}

export function runStartup(
  ready: boolean,
  replay: boolean,
  finish: () => void,
) {
  let timer: number
  function done() {
    screen.hidden = true
    delete screen.dataset.exit
    root.inert = false
    finish()
    const focus = replay ? '#workspace-help' : 'h1'
    root.querySelector<HTMLElement>(focus)?.focus({ preventScroll: true })
  }
  function update() {
    window.clearTimeout(timer)
    const elapsed = performance.now() - Number(screen.dataset.start)
    const bypass = !!screen.dataset.skipped || (reduced.matches && !replay)
    if (bypass || elapsed >= duration) {
      if (ready) {
        done()
        return
      }
      screen.dataset.waiting = 'true'
      status.textContent = 'Initializing simulation workspace...'
      return
    }
    if (ready && elapsed >= 7000 && !reduced.matches) {
      status.textContent = 'Entering mission control...'
      screen.style.setProperty('--exit-time', duration - elapsed + 'ms')
      screen.dataset.exit = 'true'
    } else if (elapsed >= 5000) {
      status.textContent = replay
        ? 'Scientific workspace'
        : 'Preparing scientific workspace...'
    } else if (elapsed >= 2000) {
      status.textContent = replay
        ? 'Orbital Thermal Intelligence'
        : 'Initializing simulation workspace...'
    } else {
      status.textContent = replay
        ? 'TANIT · Startup replay'
        : 'Starting TANIT...'
    }
    const next =
      elapsed < 2000
        ? 2000
        : elapsed < 5000
          ? 5000
          : elapsed < 7000
            ? 7000
            : duration
    timer = window.setTimeout(update, Math.ceil(next - elapsed))
  }
  screen.addEventListener('skip', update)
  reduced.addEventListener('change', update)
  update()
  return () => {
    window.clearTimeout(timer)
    screen.removeEventListener('skip', update)
    reduced.removeEventListener('change', update)
  }
}
