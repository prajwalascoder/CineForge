import { useEffect, useRef, useState } from "react";
import * as T from "three";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";
import { Camera, Crosshair, Maximize, Scan, Waypoints } from "lucide-react";
type Point = number[];
type MeshGroup = { name: string; color: string; points: Point };
type Plane = {
  name: string;
  position: Point;
  track?: Point[];
  family: string;
  stand: string;
  yaw: number;
  airline: string;
};
export function sample(points: Point[], frame: number) {
  let left = 0,
    right = points.length - 1;
  while (left + 1 < right) {
    const mid = (left + right) >> 1;
    if (points[mid][0] > frame) right = mid;
    else left = mid;
  }
  const a = points[left],
    b = points[right],
    u = T.MathUtils.clamp((frame - a[0]) / (b[0] - a[0] || 1), 0, 1);
  return a.slice(1).map((v, i) => v + (b[i + 1] - v) * u);
}
function planeMesh(p: Plane) {
  const sizes: Record<string, number[]> = {
    "737-8": [39, 36],
    "777-300ER": [74, 65],
    "787-9": [63, 60],
    "A380-800": [73, 80],
    "A350-900": [67, 65],
    A320neo: [38, 36],
  };
  const [l, w] = sizes[p.family] || [42, 40];
  const s = new T.Shape();
  s.moveTo(0, 0);
  for (const [x, y] of [
    [-0.09, 0.045],
    [-0.37, 0.045],
    [-0.61, 0.5],
    [-0.66, 0.5],
    [-0.56, 0.045],
    [-0.86, 0.045],
    [-0.95, 0.15],
    [-1, 0.15],
    [-0.98, 0],
    [-1, -0.15],
    [-0.95, -0.15],
    [-0.86, -0.045],
    [-0.56, -0.045],
    [-0.66, -0.5],
    [-0.61, -0.5],
    [-0.37, -0.045],
    [-0.09, -0.045],
  ])
    s.lineTo(x * l, y * w);
  const obj = new T.Mesh(
    new T.ExtrudeGeometry(s, { depth: 3, bevelEnabled: false }),
    new T.MeshBasicMaterial({
      color:
        p.stand === "F8" ? 0x56ffd0 : p.airline === "EK" ? 0xffc992 : 0xf2f5ff,
    }),
  );
  obj.name = p.airline + " · " + p.family + " / " + p.stand;
  return obj;
}
export function WorldViewport(props: {
  url: string;
  report: any;
  frame: number;
  edit: (data: any) => void;
}) {
  const host = useRef<HTMLDivElement>(null);
  const latest = useRef(props);
  latest.current = props;
  const [msg, message] = useState("Reading world geometry…");
  const [select, pick] = useState<{ point: Point; name: string; d: number }>();
  const [clean, clear] = useState(false),
    [film, show] = useState(false),
    [draw, setDraw] = useState(false);
  const flags = useRef({ clean, film, draw });
  flags.current = { clean, film, draw };
  const view = useRef<() => void>(() => {});
  useEffect(() => {
    const div = host.current!;
    let engine: T.WebGLRenderer;
    try {
      engine = new T.WebGLRenderer({ antialias: true, alpha: false });
    } catch {
      message(
        "WebGL unavailable. Use the numerical camera controls and Preview.",
      );
      return;
    }
    div.append(engine.domElement);
    engine.setPixelRatio(Math.min(devicePixelRatio, 1.45));
    const scene = new T.Scene(),
      eye = new T.PerspectiveCamera(46, 1, 1, 30000),
      shot = new T.PerspectiveCamera(55, 1, 0.1, 17500);
    eye.up.set(0, 0, 1);
    eye.position.set(660, 1430, 1070);
    const orbit = new OrbitControls(eye, engine.domElement);
    orbit.maxDistance = 11500;
    orbit.minDistance = 5;
    orbit.maxPolarAngle = Math.PI * 0.496;
    orbit.update();
    const bg = new T.Color(0x35485a);
    scene.background = bg;
    scene.fog = new T.FogExp2(bg, 0.00023);
    const sun = new T.DirectionalLight(0xffedde, 2.1);
    scene.add(sun, new T.AmbientLight(0xc7d9ff, 1.4));
    const grid = new T.GridHelper(6000, 60, 0x77a5b7, 0x40525c);
    grid.rotateX(Math.PI / 2);
    grid.position.z = -1.4;
    const guides = new T.Group(),
      helper = new T.CameraHelper(shot);
    guides.add(grid, helper);
    scene.add(guides);
    const marker = new T.Mesh(
      new T.SphereGeometry(6),
      new T.MeshBasicMaterial({ color: 0x55ffc4, depthTest: false }),
    );
    marker.visible = false;
    marker.renderOrder = 3;
    guides.add(marker);
    const path = new T.Line(
      new T.BufferGeometry(),
      new T.LineBasicMaterial({ color: 0x54ffcb, depthTest: false }),
    );
    path.renderOrder = 2;
    guides.add(path);
    const targets: T.Object3D[] = [],
      flights = new T.Group();
    scene.add(flights);
    const abort = new AbortController();
    message("Reading world geometry…");
    fetch(props.url + "/proxy", { signal: abort.signal })
      .then((r) => {
        if (!r.ok) throw Error("Proxy unavailable");
        return r.json();
      })
      .then((groups: MeshGroup[]) => {
        if (abort.signal.aborted) return;
        for (const g of groups) {
          const geom = new T.BufferGeometry();
          geom.setAttribute(
            "position",
            new T.Float32BufferAttribute(g.points, 3),
          );
          geom.scale(0.1, 0.1, 0.1);
          geom.computeVertexNormals();
          const m = new T.Mesh(
            geom,
            new T.MeshLambertMaterial({
              side: T.DoubleSide,
              color: "#" + g.color,
            }),
          );
          m.name = g.name;
          scene.add(m);
          targets.push(m);
        }
        message("");
        dirty = true;
      })
      .catch((e) => {
        if (!abort.signal.aborted) message(e.message);
      });
    let keys = new Set<string>(),
      originX = 0,
      originY = 0;
    const down = (e: KeyboardEvent) => {
      if (e.target === engine.domElement) keys.add(e.code);
    };
    const up = (e: KeyboardEvent) => keys.delete(e.code);
    engine.domElement.tabIndex = 0;
    engine.domElement.onblur = () => keys.clear();
    window.addEventListener("keydown", down);
    window.addEventListener("keyup", up);
    engine.domElement.onpointerdown = (e) => {
      engine.domElement.focus();
      originX = e.clientX;
      originY = e.clientY;
    };
    engine.domElement.onclick = (e) => {
      if (Math.hypot(e.clientX - originX, e.clientY - originY) > 5) return;
      const bounds = engine.domElement.getBoundingClientRect(),
        rc = new T.Raycaster(),
        camera = flags.current.film ? shot : eye;
      rc.setFromCamera(
        new T.Vector2(
          (2 * (e.clientX - bounds.left)) / bounds.width - 1,
          1 - (2 * (e.clientY - bounds.top)) / bounds.height,
        ),
        camera,
      );
      const hit = rc.intersectObjects(
        [...flights.children, ...targets],
        false,
      )[0];
      if (!hit) return;
      marker.position.copy(hit.point);
      marker.visible = true;
      dirty = true;
      const point = hit.point.toArray().map((v) => +v.toFixed(2));
      pick({ point, name: hit.object.name, d: Math.round(hit.distance) });
      if (flags.current.draw) latest.current.edit({ point });
    };
    view.current = () => {
      const dir = eye.getWorldDirection(new T.Vector3());
      latest.current.edit({
        position: eye.position.toArray(),
        yaw: (Math.atan2(dir.x, dir.y) * 180) / Math.PI,
        pitch: (-Math.asin(dir.z) * 180) / Math.PI,
        shift: 0,
        tracking: false,
        lens:
          36 / (2 * Math.tan(T.MathUtils.degToRad(eye.fov / 2)) * eye.aspect),
      });
    };
    let dirty = true,
      oldReport: any,
      prevFrame = -1,
      prevFlags = "",
      id = 0;
    const resize = new ResizeObserver(() => (dirty = true));
    resize.observe(div);
    orbit.addEventListener("change", () => (dirty = true));
    const dispose = (obj: T.Object3D) =>
      obj.traverse((item) => {
        if (item instanceof T.Mesh || item instanceof T.Line) {
          item.geometry.dispose();
          item.material.dispose();
        }
      });
    let last = performance.now();
    const paint = (now: number) => {
      id = requestAnimationFrame(paint);
      const { report: r, frame } = latest.current,
        { film, clean } = flags.current;
      if (!r) return;
      const dt = Math.min(0.05, (now - last) / 1000);
      last = now;
      if (keys.size && !film) {
        const d = eye.getWorldDirection(new T.Vector3()),
          delta = d
            .clone()
            .multiplyScalar(
              Number(keys.has("KeyW")) - Number(keys.has("KeyS")),
            );
        delta.addScaledVector(
          d.cross(eye.up).normalize(),
          Number(keys.has("KeyD")) - Number(keys.has("KeyA")),
        );
        delta.z += Number(keys.has("KeyE")) - Number(keys.has("KeyQ"));
        delta.multiplyScalar(230 * dt);
        eye.position.add(delta);
        orbit.target.add(delta);
        orbit.update();
        dirty = true;
      }
      const flag = String(clean) + film;
      if (
        !dirty &&
        oldReport === r &&
        frame === prevFrame &&
        flag === prevFlags
      )
        return;
      dirty = false;
      prevFlags = flag;
      prevFrame = frame;
      orbit.enabled = !film;
      const segment =
        r.shots.find((s: any) => frame <= s.last) || r.shots.at(-1);
      const cam = r.plan.shots[segment.index].camera;
      if (oldReport !== r) {
        dispose(flights);
        flights.clear();
        r.planes.forEach((p: Plane) => flights.add(planeMesh(p)));
        path.geometry.dispose();
        path.geometry = new T.BufferGeometry().setFromPoints(
          r.shots.flatMap((s: any) =>
            s.points.map((pt: Point) => new T.Vector3(pt[1], pt[2], pt[3])),
          ),
        );
        sun.position.fromArray(r.sun.vector);
        sun.intensity =
          r.sun.elevation < 0
            ? 0
            : 2.7 * (1 - (r.weather.render?.clouds || 0) / 150);
        bg.setHex(r.sun.elevation < 0 ? 0x081420 : 0x586b7c);
        scene.fog = new T.FogExp2(
          bg,
          1.6 / (r.weather.render?.visibility || 12000),
        );
        oldReport = r;
      }
      r.planes.forEach((p: Plane, i: number) => {
        const [x, y, yaw] = p.track
          ? sample(p.track, frame)
          : [p.position[0], p.position[1], p.yaw];
        const obj = flights.children[i];
        obj.position.set(x, y, 1);
        obj.rotation.z = yaw;
      });
      const [x, y, z, yaw, pitch, roll] = sample(segment.points, frame),
        rad = Math.PI / 180;
      shot.position.set(x, y, z);
      shot.far = r.kind === "dxb" && cam.position[2] < 7000 ? 17500 : 100000;
      shot.rotation.set((90 - pitch) * rad, 0, -yaw * rad, "XYZ");
      shot.quaternion.setFromEuler(
        new T.Euler((90 - pitch) * rad, 0, -yaw * rad, "ZYX"),
      );
      shot.rotateZ(roll * rad);
      shot.aspect = r.size[0] / r.size[1];
      shot.fov =
        (2 * Math.atan(cam.sensor / shot.aspect / (2 * cam.lens))) / rad;
      shot.updateProjectionMatrix();
      shot.projectionMatrix.elements[9] = 2 * cam.shift * shot.aspect;
      shot.projectionMatrixInverse.copy(shot.projectionMatrix).invert();
      shot.updateMatrixWorld();
      helper.update();
      guides.visible = !clean && !film;
      const w = div.clientWidth,
        h = div.clientHeight;
      if (!h || !w) return;
      eye.aspect = w / h;
      eye.updateProjectionMatrix();
      engine.setSize(
        film ? Math.min(w, h * shot.aspect) : w,
        film ? Math.min(h, w / shot.aspect) : h,
      );
      const guidesEl =
        div.parentElement?.querySelector<HTMLElement>(".wGuides");
      if (guidesEl) {
        guidesEl.style.width = engine.domElement.style.width;
        guidesEl.style.height = engine.domElement.style.height;
      }
      engine.render(scene, film ? shot : eye);
    };
    id = requestAnimationFrame(paint);
    return () => {
      abort.abort();
      cancelAnimationFrame(id);
      window.removeEventListener("keydown", down);
      window.removeEventListener("keyup", up);
      resize.disconnect();
      orbit.dispose();
      dispose(scene);
      engine.dispose();
      engine.domElement.remove();
    };
  }, [props.url]);
  return (
    <div className="wStage">
      <div className="wToolbar">
        <button className={!film ? "selected" : ""} onClick={() => show(false)}>
          Explore
        </button>
        <button className={film ? "selected" : ""} onClick={() => show(true)}>
          <Camera /> Through lens
        </button>
        {!film && (
          <>
            <button
              title="Use the current viewport pose"
              onClick={() => view.current()}
            >
              Set camera
            </button>
            <button
              className={draw ? "selected" : ""}
              title="Click geometry to draw a path"
              onClick={() => setDraw(!draw)}
            >
              <Waypoints /> Draw
            </button>
          </>
        )}
        <div style={{ flex: 1 }} />
        <button onClick={() => clear(!clean)}>
          <Scan />
          {clean ? "Guides" : "Clean"}
        </button>
        <button
          title="Fullscreen"
          onClick={() =>
            document.fullscreenElement
              ? document.exitFullscreen()
              : host.current?.parentElement?.requestFullscreen()
          }
        >
          <Maximize />
        </button>
      </div>
      <div className="wCanvas" ref={host} />
      {msg && <div className="wMessage">{msg}</div>}
      {!clean && film && (
        <div
          className="wGuides"
          style={{ aspectRatio: props.report.size[0] / props.report.size[1] }}
        />
      )}
      {!clean && (
        <div className="wReadout">
          {select ? (
            <>
              <span>
                {select.name} · {select.point.join(" / ")} m · {select.d} m away
              </span>
              <button
                onClick={() =>
                  props.edit({ target: select.point, tracking: true, shift: 0 })
                }
              >
                <Crosshair /> Target
              </button>
            </>
          ) : (
            <span>
              {film
                ? "Camera proxy • guides excluded from renders"
                : "Orbit • Shift drag to pan • WASD + QE • Grid 100 m • World +Y"}
            </span>
          )}
        </div>
      )}
    </div>
  );
}
