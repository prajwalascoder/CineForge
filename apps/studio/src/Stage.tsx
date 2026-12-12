import { useState } from "react";
import { Canvas } from "@react-three/fiber";
import { type Scene, useStore } from "./model";
function Geometry({ s, t }: { s: Scene; t: number }) {
  const a = s.objects[0],
    character = useStore((st) =>
      st.p.characters.find((c) => c.id === a?.asset_id),
    );
  const person = s.template === "character";
  const aircraft = s.template === "aircraft";
  const box = (
    p: [number, number, number],
    d: [number, number, number],
    color: string,
    angle = 0,
  ) => (
    <mesh position={p} rotation={[0, angle, 0]}>
      <boxGeometry args={d} />
      <meshStandardMaterial color={color} />
    </mesh>
  );
  const ball = (
    p: [number, number, number],
    d: [number, number, number],
    color: string,
  ) => (
    <mesh position={p} scale={d}>
      <sphereGeometry />
      <meshStandardMaterial color={color} />
    </mesh>
  );
  const u = t / s.duration_seconds;
  const c = a?.color || "#dce6f2",
    g = "#172638",
    coat = character?.coat || g;
  return (
    <group
      scale={s.camera.focal_length_mm / 50}
      rotation={[
        0.16,
        s.camera.preset === "Orbit" ? u * 6.28 : -0.5 + u * 0.5,
        aircraft ? Math.sin(u * Math.PI) * 0.17 : 0,
      ]}
    >
      {aircraft ? (
        <>
          {ball([0, 0, 0], [3, 0.34, 0.34], c)}
          {[-1, 1].map((i) => (
            <group key={i}>
              {box([-0.35, 0, i * 1.47], [0.7, 0.1, 3], c, -i * 0.44)}
              {ball([0.2, -0.27, i * 1.24], [0.58, 0.25, 0.25], g)}
              {Array.from({ length: 26 }, (_, j) => (
                <mesh
                  position={[
                    (j - 12) * 0.16,
                    0.05,
                    i * 0.316 * Math.sqrt(1 - (((j - 12) * 0.16) / 3) ** 2),
                  ]}
                  key={j}
                >
                  <sphereGeometry args={[0.045]} />
                  <meshBasicMaterial color={g} />
                </mesh>
              ))}
            </group>
          ))}
          {box([-2.35, 0.48, 0], [0.48, 0.98, 0.12], g)}
        </>
      ) : person ? (
        <>
          {ball([0, 1.37, 0], [0.24, 0.31, 0.23], character?.skin || "#c38d65")}
          {ball([0, 0.42, 0], [0.45, 0.74, 0.32], coat)}
          {[-1, 1].map((i) => (
            <group key={i}>
              {box([i * 0.19, -0.87, 0], [0.32, 1.4, 0.34], g)}
              <group
                position={[i * 0.46, 0.9, 0]}
                rotation={[
                  0,
                  0,
                  i === 1 && a?.animation !== "static"
                    ? 2 + 0.36 * Math.sin(4 * t)
                    : -0.18,
                ]}
              >
                {ball([0, -0.49, 0], [0.146, 0.6, 0.15], coat)}
              </group>
            </group>
          ))}
        </>
      ) : s.template === "vehicle" ? (
        <>
          {box([0, 0, 0], [3.8, 0.82, 1.6], c)}
          {box([0, 0.67, 0], [2, 0.67, 1.43], g)}
          {[-1, 1].map((i) => (
            <group key={i}>
              {ball([i * 1.17, -0.45, 0.8], [0.46, 0.46, 0.19], g)}
              {ball([i * 1.17, -0.45, -0.8], [0.46, 0.46, 0.19], g)}
            </group>
          ))}
        </>
      ) : (
        box([0, 0, 0], [2, 2, 2], c)
      )}
    </group>
  );
}
export default function Stage({ scene, time }: { scene: Scene; time: number }) {
  const [available] = useState(
    () => !!document.createElement("canvas").getContext("webgl2"),
  );
  return (
    <div className="stage">
      {available && (
        <Canvas frameloop="demand" camera={{ position: [0, 1, 7], fov: 36 }}>
          <ambientLight intensity={1.5} />
          <directionalLight
            position={[2, 4, 3]}
            intensity={scene.lighting.intensity / 32}
            color="#ffdda7"
          />
          <Geometry s={scene} t={time} />
        </Canvas>
      )}
      <small>
        {available ? "3D blocking proxy" : "WebGL unavailable"} · Export scene
        for Blender output
      </small>
    </div>
  );
}
