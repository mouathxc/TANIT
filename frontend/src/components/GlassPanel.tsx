
import type { HTMLAttributes } from 'react'
import '../styles/glass.css'

interface GlassPanelProps
  extends HTMLAttributes<HTMLDivElement> {
  interactive?: boolean
  elevated?: boolean
}

export function GlassPanel({
  children,
  className = '',
  interactive = false,
  elevated = false,
  ...props
}: GlassPanelProps) {
  const classes = [
    'glass-panel',
    interactive && 'glass-interactive',
    elevated && 'glass-elevated',
    className,
  ].filter(Boolean).join(' ')

  return (
    <div className={classes} {...props}>
      {children}
    </div>
  )
}
