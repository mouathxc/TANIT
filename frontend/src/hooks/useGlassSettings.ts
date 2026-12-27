
import { useState, useEffect } from 'react'
import type { CSSProperties } from 'react'

export interface GlassSettings {
  blur: number
  opacity: number
  saturation: number
  edgeLight: number
  radius: number
  tint: string
  theme: 'dark' | 'light'
}

export const DEFAULT_GLASS: GlassSettings = {
  blur: 8,
  opacity: 12,
  saturation: 110,
  edgeLight: 80,
  radius: 29,
  tint: '#ffffff',
  theme: 'dark',
}

export const GLASS_PRESETS = {
  Clear: {
    blur: 8,
    opacity: 12,
    saturation: 110,
    edgeLight: 80,
  },
  Frosted: {
    blur: 22,
    opacity: 30,
    saturation: 120,
    edgeLight: 60,
  },
  Solid: {
    blur: 32,
    opacity: 86,
    saturation: 100,
    edgeLight: 35,
  },
} as const

export type GlassPreset = keyof typeof GLASS_PRESETS

const STORAGE_KEY = 'cubesat-glass-settings'

function loadSettings(): GlassSettings {
  return { ...DEFAULT_GLASS }
}
export function useGlassSettings() {
  const [settings, setSettings] =
    useState<GlassSettings>(loadSettings)

  useEffect(() => {
    try {
      localStorage.setItem(
        STORAGE_KEY,
        JSON.stringify(settings),
      )
    } catch {
      // Appearance remains usable without storage.
    }
  }, [settings])

  function update<K extends keyof GlassSettings>(
    key: K,
    value: GlassSettings[K],
  ) {
    setSettings(previous => ({
      ...previous,
      [key]: value,
    }))
  }

  function applyPreset(preset: GlassPreset) {
    setSettings(previous => ({
      ...previous,
      ...GLASS_PRESETS[preset],
    }))
  }

  function reset() {
    setSettings({ ...DEFAULT_GLASS })
  }

  const glassStyle = {
    '--glass-blur': `${settings.blur}px`,
    '--glass-opacity': settings.opacity / 100,
    '--glass-saturation': `${settings.saturation}%`,
    '--glass-edge': settings.edgeLight / 100,
    '--glass-radius': `${settings.radius}px`,
    '--glass-tint': settings.tint,
  } as CSSProperties

  return {
    settings,
    update,
    applyPreset,
    reset,
    glassStyle,
  }
}
