import { useRef } from 'react'
import { useFrame } from '@react-three/fiber'

import * as THREE from 'three'

interface SpacecraftProps {
  rotating: boolean
  speed: number
  colors: Record<string, string>
  select: (face: string) => void
}

export function Spacecraft({
  rotating,
  speed,
  colors,
  select,
}: SpacecraftProps) {
  const group = useRef<THREE.Group>(null)

  useFrame(({ clock }, delta) => {
    if (!group.current || !rotating) return

    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return

    group.current.rotation.y += delta * speed
    group.current.position.y = Math.sin(clock.elapsedTime * 0.75) * 0.065
    group.current.rotation.x += delta * speed * 0.25
  })

  return (
    <group ref={group} rotation={[0, 0, 0]}>
      {/* Main spacecraft enclosure */}
      <mesh>
        <boxGeometry args={[1, 1, 3.4]} />
        <meshStandardMaterial
          color="#64748b"
          metalness={colors['+X'] ? 0 : 0.85}
          roughness={0.35}
        />
      </mesh>

      {/* Four longitudinal aluminum rails */}
      {[-0.49, 0.49].flatMap((x) =>
        [-0.49, 0.49].map((y) => (
          <mesh key={`${x}-${y}`} position={[x, y, 0]}>
            <boxGeometry args={[0.07, 0.07, 3.42]} />
            <meshStandardMaterial
              color="#dce3eb"
              metalness={0.9}
              roughness={0.25}
            />
          </mesh>
        )),
      )}

      {/* Four solar-panel faces */}
      {[0, Math.PI / 2, Math.PI, Math.PI * 1.5].map((angle, face) => (
        <group
          onClick={(e) => {
            e.stopPropagation()
            select(['+Y', '-X', '-Y', '+X'][face])
          }}
          key={face}
          rotation={[0, 0, angle]}
        >
          <mesh position={[0, 0.507, 0]}>
            <boxGeometry args={[0.87, 0.025, 3.15]} />
            <meshStandardMaterial color="#080f20" />
          </mesh>

          {Array.from({ length: 8 }, (_, row) =>
            [-0.21, 0.21].map((x, column) => (
              <mesh
                key={`${row}-${column}`}
                position={[x, 0.525, -1.365 + row * 0.39]}
              >
                <boxGeometry args={[0.39, 0.015, 0.36]} />
                {colors['+X'] ? (
                  <meshBasicMaterial
                    toneMapped={false}
                    color={colors[['+Y', '-X', '-Y', '+X'][face]]}
                  />
                ) : (
                  <meshStandardMaterial
                    color="#215da7"
                    metalness={0.55}
                    roughness={0.22}
                  />
                )}
              </mesh>
            )),
          )}
        </group>
      ))}

      {/* Aluminum end plates */}
      {[-1.7, 1.7].map((z) => (
        <mesh
          onClick={(e) => {
            e.stopPropagation()
            select(z > 0 ? '+Z' : '-Z')
          }}
          key={z}
          position={[0, 0, z]}
        >
          <boxGeometry args={[1.02, 1.02, 0.045]} />
          {colors['+Z'] ? (
            <meshBasicMaterial
              toneMapped={false}
              color={colors[z > 0 ? '+Z' : '-Z']}
            />
          ) : (
            <meshStandardMaterial
              color="#b9c4d0"
              metalness={0.85}
              roughness={0.3}
            />
          )}
        </mesh>
      ))}
    </group>
  )
}
