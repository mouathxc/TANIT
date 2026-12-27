
import { Settings2, X, Sun, Moon, RotateCcw } from 'lucide-react'
import { GlassPanel } from './GlassPanel'
import {
  GLASS_PRESETS,
  type GlassPreset,
  type useGlassSettings,
} from '../hooks/useGlassSettings'

type GlassSettingsProps = {
  appearance: ReturnType<typeof useGlassSettings>
  onClose: () => void
}

const controls = [
  { key: 'blur', label: 'Blur', min: 0, max: 40, step: 1, unit: 'px' },
  { key: 'opacity', label: 'Opacity', min: 8, max: 90, step: 1, unit: '%' },
  { key: 'saturation', label: 'Saturation', min: 50, max: 200, step: 5, unit: '%' },
  { key: 'edgeLight', label: 'Edge lighting', min: 0, max: 100, step: 5, unit: '%' },
  { key: 'radius', label: 'Corner radius', min: 4, max: 32, step: 1, unit: 'px' },
] as const

export function GlassSettings({
  appearance,
  onClose,
}: GlassSettingsProps) {
  const { settings, update, applyPreset, reset } = appearance

  return (
    <GlassPanel
      elevated
      className="w-full max-w-[340px] p-5"
      role="region"
      aria-label="Glass appearance settings"
    >
      <div className="flex items-center justify-between mb-2">
        <div className="flex items-center gap-2">
          <Settings2 size={18} />
          <h2 className="font-semibold">Glass appearance</h2>
        </div>

        <button
          type="button"
          onClick={onClose}
          aria-label="Close appearance settings"
          className="p-2 rounded-lg hover:bg-white/10"
        >
          <X size={18} />
        </button>
      </div>

      <p className="text-xs opacity-60 mb-5">
        Customize your engineering workspace.
      </p>

      <GlassPanel className="p-5 mb-5 text-center">
        <span className="text-xs opacity-60">
          Live material preview
        </span>
        <div className="text-2xl font-medium mt-2">
          CubeSat
        </div>
      </GlassPanel>

      <div className="grid grid-cols-3 gap-2 mb-6">
        {(Object.keys(GLASS_PRESETS) as GlassPreset[]).map(preset => (
          <button
            key={preset}
            type="button"
            onClick={() => applyPreset(preset)}
            className="rounded-lg border border-current/15 p-2 text-xs hover:bg-white/10"
          >
            {preset}
          </button>
        ))}
      </div>

      <div className="space-y-5">
        {controls.map(control => (
          <label key={control.key} className="block">
            <div className="flex justify-between text-xs mb-2">
              <span>{control.label}</span>
              <output className="font-mono opacity-70">
                {settings[control.key]} {control.unit}
              </output>
            </div>

            <input
              type="range"
              min={control.min}
              max={control.max}
              step={control.step}
              value={settings[control.key]}
              onChange={event =>
                update(control.key, Number(event.target.value))
              }
              className="w-full accent-sky-400 cursor-pointer"
            />
          </label>
        ))}
      </div>

      <div className="flex items-center justify-between mt-6">
        <label htmlFor="glass-tint" className="text-xs">
          Glass tint
        </label>

        <input
          id="glass-tint"
          type="color"
          value={settings.tint}
          onChange={event => update('tint', event.target.value)}
          className="w-10 h-7 cursor-pointer bg-transparent"
        />
      </div>

      <div className="grid grid-cols-2 gap-2 mt-5">
        <button
          type="button"
          aria-pressed={settings.theme === 'dark'}
          onClick={() => update('theme', 'dark')}
          className={`flex items-center justify-center gap-2 rounded-lg p-3 text-xs border ${
            settings.theme === 'dark'
              ? 'border-sky-400 bg-sky-400/15'
              : 'border-current/15'
          }`}
        >
          <Moon size={15} />
          Dark
        </button>

        <button
          type="button"
          aria-pressed={settings.theme === 'light'}
          onClick={() => update('theme', 'light')}
          className={`flex items-center justify-center gap-2 rounded-lg p-3 text-xs border ${
            settings.theme === 'light'
              ? 'border-sky-400 bg-sky-400/15'
              : 'border-current/15'
          }`}
        >
          <Sun size={15} />
          Light
        </button>
      </div>

      <button
        type="button"
        onClick={reset}
        className="flex items-center justify-center gap-2 w-full rounded-lg border border-current/15 p-3 mt-5 text-xs hover:bg-white/10"
      >
        <RotateCcw size={14} />
        Reset appearance
      </button>
    </GlassPanel>
  )
}
