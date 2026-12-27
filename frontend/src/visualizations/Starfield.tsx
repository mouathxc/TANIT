import { useEffect, useMemo, useRef } from 'react'
import { Canvas, useFrame } from '@react-three/fiber'
import * as THREE from 'three'

function Stars({ theme }: { theme: string }) {
  const group = useRef<THREE.Group>(null)

  const layers = useMemo(() => {
    let seed = 42

    const random = () => {
      seed = (seed * 16807) % 2147483647
      return (seed - 1) / 2147483646
    }

    return [1800, 700, 150].map((count) => {
      const positions = new Float32Array(count * 3)

      for (let i = 0; i < count; i++) {
        const radius = 30 + random() * 70
        const theta = random() * Math.PI * 2
        const phi = Math.acos(2 * random() - 1)

        positions[i * 3] = radius * Math.sin(phi) * Math.cos(theta)

        positions[i * 3 + 1] = radius * Math.sin(phi) * Math.sin(theta)

        positions[i * 3 + 2] = radius * Math.cos(phi)
      }

      return positions
    })
  }, [])

  const reducedMotion = useMemo(
    () => window.matchMedia('(prefers-reduced-motion: reduce)').matches,
    [],
  )

  const pointer = useMemo(() => new THREE.Vector2(), [])
  useEffect(() => {
    if (reducedMotion) return
    const move = (e: PointerEvent) =>
      pointer.set(
        (2 * e.clientX) / innerWidth - 1,
        1 - (2 * e.clientY) / innerHeight,
      )
    window.addEventListener('pointermove', move)
    return () => window.removeEventListener('pointermove', move)
  }, [pointer, reducedMotion])
  useFrame(({ clock }, delta) => {
    if (!group.current || reducedMotion) return

    const t = clock.elapsedTime

    group.current.rotation.y = THREE.MathUtils.damp(
      group.current.rotation.y,
      t * 0.003 + pointer.x * 0.025,
      1.5,
      delta,
    )

    group.current.rotation.x = THREE.MathUtils.damp(
      group.current.rotation.x,
      pointer.y * 0.015,
      1.5,
      delta,
    )

    group.current.children.forEach((child, i) => {
      const material = (child as THREE.Points).material as THREE.PointsMaterial

      material.opacity =
        (theme === 'light' ? 0.2 : 0.65) +
        Math.sin(t * (0.35 + i * 0.2) + i) * 0.12
    })
  })

  return (
    <group ref={group}>
      {layers.map((positions, i) => (
        <points key={i}>
          <bufferGeometry>
            <bufferAttribute
              attach="attributes-position"
              args={[positions, 3]}
            />
          </bufferGeometry>

          <pointsMaterial
            color={['#8ca6c9', '#dbeafe', '#ffffff'][i]}
            size={[0.065, 0.12, 0.22][i]}
            transparent
            opacity={theme === 'light' ? 0.2 : 0.65}
            sizeAttenuation
            depthWrite={false}
          />
        </points>
      ))}
    </group>
  )
}

export function Starfield({
  theme = 'dark',
  animate = true,
}: {
  theme?: string
  animate?: boolean
}) {
  return (
    <div className="space-background" aria-hidden="true">
      <Canvas
        frameloop={
          !animate || matchMedia('(prefers-reduced-motion: reduce)').matches
            ? 'demand'
            : 'always'
        }
        camera={{
          position: [0, 0, 0],
          fov: 75,
          near: 0.1,
          far: 150,
        }}
        dpr={[1, 1.5]}
        gl={{ alpha: true, antialias: true }}
      >
        <Stars theme={theme} />
      </Canvas>
    </div>
  )
}
