import { memo } from 'react'
import { useContext } from 'react'
import { MotionAllowed, useVisibility } from './motion'
import { useCallback, useMemo, useState, useRef } from 'react'
import { Canvas } from '@react-three/fiber'
import { OrbitControls, Line } from '@react-three/drei'
import { Vector3, Matrix4, Color, Quaternion } from 'three'
import { RotateCcw } from 'lucide-react'
import { faces, fmt, nearest, type Mission } from './mission'
import { Spacecraft } from './visualizations/CubeSat3D'

const webgl = !!document.createElement('canvas').getContext('webgl2')
const tau = 2 * Math.PI
const radians = Math.PI / 180
// Map inertial (x,y,z) to Three (x,z,-y) with a right-handed rotation.
function Earth({ m, time }: { m: Mission; time: number }) {
  const { orbit, earth } = m.configs.baseline
  const i = orbit.inclination_deg * radians,
    b = orbit.beta_angle_deg * radians
  const r = 1 + orbit.altitude / earth.radius
  const t = (tau * time) / m.period
  const normal = new Vector3(0, Math.cos(i), Math.sin(i))
  const sun = normal
    .clone()
    .multiplyScalar(Math.sin(b))
    .add(new Vector3(Math.cos(b), 0, 0))
  const point = useCallback(
    (a: number) =>
      new Vector3(
        Math.cos(a),
        Math.sin(i) * Math.sin(a),
        -Math.cos(i) * Math.sin(a),
      ),
    [i],
  )
  const pos = point(t)
  const orientation = new Matrix4().makeBasis(
    point(t + Math.PI / 2),
    normal.negate(),
    pos.clone().negate(),
  )
  const track = useMemo(
    () =>
      Array.from({ length: 361 }, (_, j) =>
        point((j * tau) / 360).multiplyScalar(r),
      ),
    [r, point],
  )
  return (
    <>
      <ambientLight intensity={0.26} />
      <directionalLight position={sun.multiplyScalar(5)} intensity={3} />
      <mesh>
        <sphereGeometry args={[1, 96, 64]} />
        <meshPhongMaterial color="#145998" specular="#418bc2" shininess={12} />
      </mesh>
      <mesh>
        <sphereGeometry args={[1.002, 36, 18]} />
        <meshBasicMaterial
          color="#74dafa"
          transparent
          opacity={0.14}
          wireframe
        />
      </mesh>
      <mesh>
        <sphereGeometry args={[1.014, 96, 64]} />
        <shaderMaterial
          transparent
          depthWrite={false}
          vertexShader="varying float edge; void main(){vec4 p=modelViewMatrix*vec4(position,1.);edge=1.-max(0.,dot(normalMatrix*normal,normalize(-p.xyz)));gl_Position=projectionMatrix*p;}"
          fragmentShader="varying float edge;void main(){gl_FragColor=vec4(.22,.77,1.,pow(edge,3.)*.85);}"
        />
      </mesh>
      <Line points={track} color="#59eaff" lineWidth={1.7} />
      <Line
        points={track}
        color="#7fcaef"
        transparent
        opacity={0.35}
        dashed
        dashSize={0.03}
        gapSize={0.03}
        depthTest={false}
      />
      <group
        position={pos.multiplyScalar(r)}
        quaternion={new Quaternion().setFromRotationMatrix(orientation)}
      >
        <mesh>
          <boxGeometry args={[0.035, 0.035, 0.116]} />
          <meshBasicMaterial color="#ffcc74" />
        </mesh>
        <mesh>
          <sphereGeometry args={[0.069, 24, 16]} />
          <meshBasicMaterial transparent opacity={0.25} color="#ffca70" />
        </mesh>
      </group>
    </>
  )
}

type SceneInput = {
  m: Mission
  time: number
  earth?: boolean
  lab?: boolean
  historyTime?: number
}
export default function Scene(props: SceneInput) {
  const container = useRef<HTMLDivElement>(null)
  const visible = useVisibility(container)
  return (
    <div className="scene" ref={container}>
      <Renderer {...props} visible={visible} />
    </div>
  )
}
const Renderer = memo(
  function RenderScene({
    visible,
    m,
    time,
    earth = false,
    lab = false,
    historyTime,
  }: SceneInput & { visible: boolean }) {
    const [thermal, setThermal] = useState(lab && !earth)
    const [face, select] = useState('+X')
    const [rotate, setRotate] = useState(
      !lab && !matchMedia('(prefers-reduced-motion: reduce)').matches,
    )
    const animated = useContext(MotionAllowed)
    const control = useRef<React.ComponentRef<typeof OrbitControls>>(null)
    const data =
        historyTime !== undefined && !earth ? m.curves.network : m.curves.base,
      index = nearest(data.time_s, historyTime ?? time)
    const [low, high] = useMemo(() => {
      const values = faces.flatMap((f) => data['T_' + f + '_C'])
      return [
        Math.floor(values.reduce((a, b) => Math.min(a, b), Infinity)),
        Math.ceil(values.reduce((a, b) => Math.max(a, b), -Infinity)),
      ]
    }, [data])
    const value = (f: string) => data['T_' + f + '_C'][index]
    const colors = thermal
      ? Object.fromEntries(
          faces.map((f) => [
            f,
            new Color()
              .setHSL(
                (0.65 * (high - value(f))) / (high - low || 1),
                0.95,
                0.56,
              )
              .getStyle(),
          ]),
        )
      : {}
    return (
      <>
        {webgl ? (
          <div className="view">
            <Canvas
              dpr={[1, 1.5]}
              frameloop={
                !visible
                  ? 'never'
                  : earth || !rotate || !animated
                    ? 'demand'
                    : 'always'
              }
              camera={{
                position: earth ? [0.72, -0.85, 3.8] : [4, 3, 3],
                fov: earth ? 39 : 42,
              }}
            >
              {earth ? (
                <Earth m={m} time={time} />
              ) : (
                <>
                  <ambientLight intensity={1.65} />
                  <directionalLight position={[4, 6, 4]} intensity={3} />
                  <directionalLight
                    position={[-4, -3, -3]}
                    intensity={2}
                    color="#82caff"
                  />
                  <Spacecraft
                    rotating={rotate && animated}
                    speed={0.16}
                    colors={colors}
                    select={select}
                  />
                </>
              )}
              <OrbitControls
                ref={control}
                enablePan={false}
                minDistance={earth ? 1.5 : 2.3}
                maxDistance={11}
              />
            </Canvas>
          </div>
        ) : (
          <p>WebGL 2 unavailable. Use the numerical profiles below.</p>
        )}
        <div className="tools">
          {earth ? (
            <span>
              Inertial frame · β {m.configs.baseline.orbit.beta_angle_deg}° ·
              marker enlarged
            </span>
          ) : (
            <>
              <button
                aria-pressed={thermal}
                onClick={() => {
                  setThermal(!thermal)
                  setRotate(false)
                }}
              >
                Thermal
              </button>
              <button aria-pressed={rotate} onClick={() => setRotate(!rotate)}>
                Spin
              </button>
              <select
                aria-label="Panel"
                value={face}
                onChange={(e) => select(e.target.value)}
              >
                {faces.map((f) => (
                  <option key={f}>{f}</option>
                ))}
              </select>
              <span>{fmt(value(face))} °C</span>
            </>
          )}
          <button title="Reset camera" onClick={() => control.current?.reset()}>
            <RotateCcw />
          </button>
        </div>
        {thermal && (
          <div className="scale">
            {low} °C <i />
            {high} °C
          </div>
        )}
        <small>
          {earth
            ? 'Spherical Earth · dashed far track · drag to orbit'
            : 'Illustrative 3U · select a panel · body frame'}
        </small>
      </>
    )
  },
  (a, b) => {
    if (
      a.visible !== b.visible ||
      a.m !== b.m ||
      a.earth !== b.earth ||
      a.lab !== b.lab
    )
      return false
    if (!b.visible) return true
    if (b.earth) return a.time === b.time
    const series =
      b.historyTime === undefined ? b.m.curves.base : b.m.curves.network
    return (
      nearest(series.time_s, a.historyTime ?? a.time) ===
      nearest(series.time_s, b.historyTime ?? b.time)
    )
  },
)
