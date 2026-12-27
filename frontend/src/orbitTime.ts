import { createContext } from 'react'

// Guide plots retain their own scrub position outside the dashboard provider.
export const OrbitTime = createContext<number | null>(null)

export const RecordedTime = createContext<number | null>(null)
