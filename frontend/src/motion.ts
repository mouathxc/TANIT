import { createContext } from 'react'
export const MotionAllowed = createContext(true)
import { useEffect, useState, type RefObject } from 'react'

export function useVisibility(ref: RefObject<Element | null>) {
  const [visible, show] = useState(false)
  useEffect(() => {
    const node = ref.current
    if (!node) return
    let inside = false
    const update = () => show(inside && !document.hidden)
    const watcher = new IntersectionObserver(([entry]) => {
      inside = entry.isIntersecting
      update()
    })
    watcher.observe(node)
    document.addEventListener('visibilitychange', update)
    return () => {
      watcher.disconnect()
      document.removeEventListener('visibilitychange', update)
    }
  }, [ref])
  return visible
}
export function useMotion() {
  const [enabled, toggle] = useState(() => {
    try {
      return localStorage.getItem('tanit-motion') !== 'off'
    } catch {
      return true
    }
  })
  const [reduced, reduce] = useState(
    () => matchMedia('(prefers-reduced-motion: reduce)').matches,
  )
  const motion = enabled && !reduced
  useEffect(() => {
    const media = matchMedia('(prefers-reduced-motion: reduce)')
    const change = () => reduce(media.matches)
    media.addEventListener('change', change)
    return () => media.removeEventListener('change', change)
  }, [])
  useEffect(() => {
    const el = document.documentElement
    el.dataset.motion = motion ? 'on' : 'off'
    const visibility = () => el.classList.toggle('inactive', document.hidden)
    document.addEventListener('visibilitychange', visibility)
    const observer = new IntersectionObserver((entries) => {
      for (const e of entries) {
        e.target.classList.toggle('in-view', e.isIntersecting)
        if (e.isIntersecting) e.target.classList.add('seen')
      }
    })
    const selector =
      '.bar,.chart,.thermal-net,.matrix,.metric,.study-map,.science-plot'
    const observe = (node: Element, add: boolean) => {
      const register = (e: Element) =>
        add ? observer.observe(e) : observer.unobserve(e)
      if (node.matches(selector)) register(node)
      if (!node.closest('.js-plotly-plot'))
        node.querySelectorAll(selector).forEach(register)
    }
    observe(document.body, true)
    const changes = new MutationObserver((entries) => {
      for (const entry of entries) {
        if (
          entry.target instanceof Element &&
          entry.target.closest('.js-plotly-plot')
        )
          continue
        entry.addedNodes.forEach((n) => {
          if (n instanceof Element) observe(n, true)
        })
        entry.removedNodes.forEach((n) => {
          if (n instanceof Element) observe(n, false)
        })
      }
    })
    changes.observe(document.body, { childList: true, subtree: true })
    return () => {
      observer.disconnect()
      changes.disconnect()
      document.removeEventListener('visibilitychange', visibility)
    }
  }, [motion])
  return {
    motion,
    reduced,
    toggle: () => {
      toggle(!enabled)
      try {
        localStorage.setItem('tanit-motion', enabled ? 'off' : 'on')
      } catch {
        /* session only */
      }
    },
  }
}
