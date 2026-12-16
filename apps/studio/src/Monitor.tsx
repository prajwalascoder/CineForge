import {
  lazy,
  Suspense,
  useRef,
  useState,
  useEffect,
  type CSSProperties,
} from "react";
import {
  Monitor as Screen,
  Maximize,
  Minimize,
  Grid3X3,
  Play,
  Pause,
  SkipForward,
  SkipBack,
  StepBack,
  StepForward,
  Volume2,
  VolumeX,
  Repeat2,
  ChevronDown,
  PanelLeft,
  SlidersHorizontal,
} from "lucide-react";
import {
  api,
  previewDefaults,
  notify,
  page,
  useStore,
  set,
  show,
  state,
  media,
  seek,
  select,
  play,
  length,
  tc,
  locate,
  edit,
  type Scene,
  type Project,
} from "./model";
import { Icon } from "./ui";
const Stage = lazy(() => import("./Stage"));
export function useClock() {
  const { p, playing, speed, loop } = useStore();
  useEffect(() => {
    if (!playing) return;
    let raf = 0,
      start = performance.now(),
      initial = state().t;
    const end = length(p);
    const tick = (now: number) => {
      const time = ((now - start) * speed) / 1000 + initial;
      if (time >= end && !loop) {
        seek(end);
        return;
      }
      set({ t: time % end });
      raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [p, playing, speed, loop]);
}
function Track({
  src,
  at,
  level,
  loop = false,
  video = false,
}: {
  src: string;
  at: number;
  level: number;
  loop?: boolean;
  video?: boolean;
}) {
  const { playing, speed, muted } = useStore();
  const ref = useRef<HTMLMediaElement>(null);
  useEffect(() => {
    const audio = ref.current;
    return () => audio?.pause();
  }, []);
  useEffect(() => {
    const a = ref.current!;
    function sync() {
      if (!a.duration) return;
      const dest = loop ? at % a.duration : Math.min(at, a.duration);
      if (Math.abs(a.currentTime - dest) > (playing ? 0.18 : 0.02))
        a.currentTime = dest;
      a.volume = Math.min(1, level);
      a.playbackRate = speed;
      a.muted = muted || video;
      if (!playing || (!loop && at >= a.duration)) a.pause();
      else if (a.paused) void a.play().catch(() => {});
    }
    sync();
    a.onloadedmetadata = sync;
  }, [playing, muted, at, speed, src, level, loop, video]);
  return video ? (
    <video
      ref={ref as React.RefObject<HTMLVideoElement>}
      src={src}
      muted
      loop
      playsInline
    />
  ) : (
    <audio
      ref={ref as React.RefObject<HTMLAudioElement>}
      src={src}
      preload="auto"
      loop={loop}
    />
  );
}
export function motion(s: Scene, u: number, t: number): CSSProperties {
  const c = s.shots.filter((x) => x.start <= t).at(-1)?.camera || s.camera;
  const z: Record<string, number> = {
    "Dolly in": 1 + 0.18 * u,
    "Dolly out": 1.18 - 0.18 * u,
    Static: 1,
    "Close-up": 1.3,
    "Tracking shot": 1 + 0.065 * u,
  };
  const zoom =
    (z[c.preset] ?? 1.14) * Math.max(0.5, c.focal_length_mm / 50) ** 0.42;
  const x =
    c.preset === "Pan left"
      ? 1 - u
      : c.preset === "Pan right"
        ? u
        : c.preset === "Tracking shot"
          ? 0.5 + 0.2 * u
          : 0.5;
  return {
    transform: "scale(" + zoom + ")",
    transformOrigin: x * 100 + "% center",
    filter: "brightness(" + s.lighting.intensity + "%)",
  };
}
function Route({ s, u }: { s: Scene; u: number }) {
  const vertical = useStore((state) => state.p.settings.vertical);
  const [layer, setLayer] = useState<{
    points: number[][];
    background: string;
    color: string;
  }>();
  useEffect(() => {
    let ignore = false;
    api("route?vertical=" + vertical, s)
      .then((result) => {
        if (!ignore) setLayer(result);
      })
      .catch(notify);
    return () => {
      ignore = true;
    };
  }, [s, vertical]);
  const w = vertical ? 540 : 960,
    h = vertical ? 960 : 540;
  return (
    <svg className={"route " + s.theme} viewBox={["0 0", w, h].join(" ")}>
      {layer && (
        <>
          <image
            href={"data:image/png;base64," + layer.background}
            width={w}
            height={h}
          />
          <polyline
            points={layer.points.join(" ")}
            stroke={layer.color}
            strokeWidth={4}
            fill="none"
            pathLength={1}
            strokeDasharray={1}
            strokeDashoffset={1 - u}
          />
          {[
            layer.points[0],
            layer.points.at(-1)!,
            layer.points[
              Math.min(
                layer.points.length - 1,
                Math.round(u * (layer.points.length - 1)),
              )
            ],
          ].map(([x, y], i) => (
            <circle key={i} cx={x} cy={y} r={8} fill={layer.color} />
          ))}
          {s.asset_id === "land" && (
            <text x="30" y={h - 24} fill="#99aabb">
              Made with Natural Earth
            </text>
          )}
        </>
      )}
    </svg>
  );
}
function Chart({ s, u }: { s: Scene; u: number }) {
  const k = 1 - Math.max(0, 1 - 1.45 * u) ** 3,
    step = 800 / s.values.length;
  const points = s.values.map((v, i) => [
    100 + step * (i + 0.5),
    439 - (v / Math.max(1, ...s.values)) * k * 236,
  ]);
  return (
    <svg className="route" viewBox="0 0 1000 562" fill="white" fontSize="21">
      <text x="100" y="110" fontWeight="bold" fontSize="28">
        {s.title}
      </text>
      {s.chart === "Counter" ? (
        <text
          x="500"
          y="300"
          textAnchor="middle"
          fill="var(--mint)"
          fontSize="66"
        >
          {(s.values.at(-1)! * k).toFixed(1)}
        </text>
      ) : (
        <>
          {s.chart === "Line" && (
            <polyline
              points={points.join(" ")}
              stroke="var(--mint)"
              strokeWidth="4"
              fill="none"
            />
          )}
          {points.map(([x, y], i) => (
            <g key={i} textAnchor="middle">
              {s.chart === "Bars" ? (
                <rect
                  fill="var(--mint)"
                  x={x - step * 0.28}
                  y={y}
                  width={step * 0.56}
                  height={439 - y}
                />
              ) : (
                <circle cx={x} cy={y} r="7" />
              )}
              <text x={x} y={y - 16}>
                {s.values[i]}
              </text>
              <text x={x} y={475}>
                {s.labels[i] || i + 1}
              </text>
            </g>
          ))}
        </>
      )}
    </svg>
  );
}
function BlenderPreview({ p, s, at }: { p: Project; s: Scene; at: number }) {
  const [cache, update] = useState<
    { key: string; frames: number } | null | undefined
  >();
  const completed = useStore(
    (st) => st.jobs.find((j) => j.state === "complete")?.id,
  );
  const request = {
    project: {
      ...p,
      settings: {
        ...p.settings,
        profile: "Preview",
        fps: 12,
        ...previewDefaults(p),
      },
    },
    scene_id: s.scene_id,
  };
  useEffect(() => {
    let ignore = false;
    update(undefined);
    api("preview", request)
      .then((v) => {
        if (!ignore) update(v);
      })
      .catch((e) => {
        if (!ignore) {
          update(null);
          notify(e);
        }
      });
    return () => {
      ignore = true;
    };
  }, [p, s, completed]);
  if (cache)
    return (
      <div className="fill">
        <img
          src={
            "/api/frames/" +
            cache.key +
            "/" +
            Math.max(0, Math.min(cache.frames - 1, Math.floor(at * 12 + 1e-7)))
          }
          alt={s.title}
        />
      </div>
    );
  return (
    <div className="placeholder">
      {cache === undefined ? (
        "Checking preview frames…"
      ) : (
        <button
          style={{ pointerEvents: "auto" }}
          className="primary"
          onClick={() =>
            api("jobs", request)
              .then(() => page("Renders"))
              .catch(notify)
          }
        >
          {s.cinematic ? "Render 3D preview" : "Render shot preview"}
        </button>
      )}
    </div>
  );
}
function Visual({ p, s, at }: { p: Project; s: Scene; at: number }) {
  const t = at / s.duration_seconds,
    u = t * t * (3 - 2 * t);
  if (s.cinematic || s.direction)
    return (
      <div className="visual">
        <BlenderPreview p={p} s={s} at={at} />
      </div>
    );
  const style = motion(s, u, at);
  const tint: Record<string, string> = {
    "Low key": "#09112520",
    "Cool dusk": "#3463b51f",
    Moonlight: "#11275d22",
    Overcast: "#7c89961f",
    Studio: "#e1edff1f",
    "Golden hour": "#ff984306",
  };
  return (
    <div
      className="visual"
      style={{
        opacity:
          s.transition === "Fade"
            ? Math.max(0, Math.min(1, at * 3, (s.duration_seconds - at) * 3))
            : 1,
      }}
    >
      {s.template === "photo" || s.template === "video" ? (
        <>
          <div className="fill" style={style}>
            {s.template === "photo" ? (
              <img src={media(s.asset_id)} alt={s.title} />
            ) : (
              <Track
                video
                src={media(s.asset_id)!}
                at={s.media_offset + at}
                level={0}
                loop
              />
            )}
          </div>
          <div
            className="fill"
            style={{ background: tint[s.lighting.preset] }}
          />
        </>
      ) : s.template === "title" ? (
        <div className="titlecard">{s.title}</div>
      ) : s.template === "chart" ? (
        <Chart s={s} u={t} />
      ) : s.template === "route" ? (
        <Route s={s} u={t} />
      ) : (
        <Suspense
          fallback={<div className="placeholder">Loading 3D viewport…</div>}
        >
          <Stage scene={s} time={at} />
        </Suspense>
      )}
      {s.overlay && <div className="lower">{s.overlay}</div>}
      {p.settings.subtitles && s.narration && (
        <div className="captions">
          {s.narration
            .split(/\s+/)
            .slice(
              9 *
                Math.floor(t * Math.ceil(s.narration.split(/\s+/).length / 9)),
              9 *
                (1 +
                  Math.floor(
                    t * Math.ceil(s.narration.split(/\s+/).length / 9),
                  )),
            )
            .join(" ")}
        </div>
      )}
    </div>
  );
}
export function Monitor() {
  const { p, t, playing, speed, loop, muted, assets } = useStore();
  const [grid, G] = useState(false),
    [zoom, Z] = useState("Fit"),
    [full, F] = useState(false);
  const i = locate(p, t),
    s = p.scenes[i],
    at = t - length(p, i),
    fps = p.settings.fps;
  const track = p.timeline;
  const vo = assets.find((a) => a.id === s.voice);
  useEffect(() => {
    function exit(e: KeyboardEvent) {
      if (e.key === "Escape") F(false);
    }
    window.addEventListener("keydown", exit);
    return () => window.removeEventListener("keydown", exit);
  }, []);
  return (
    <section className={"monitor " + (full ? "full" : "")}>
      <div className="monitorbar bar">
        <Icon
          label="Scenes panel"
          className="mobile"
          onClick={() => show("Scenes")}
        >
          <PanelLeft />
        </Icon>
        <Screen className="desktop" size={16} />
        <b>Preview</b>
        <div className="grow" />
        <label className="tinyselect">
          {p.settings.vertical ? "9:16" : "16:9"}
          <ChevronDown size={13} />
          <select
            aria-label="Aspect ratio"
            value={p.settings.vertical ? "9:16" : "16:9"}
            onChange={(e) =>
              edit({
                settings: {
                  ...p.settings,
                  vertical: e.target.value === "9:16",
                },
              })
            }
          >
            <option>16:9</option>
            <option>9:16</option>
          </select>
        </label>
        <i className="line" />
        <label className="tinyselect">
          {zoom}
          <ChevronDown size={13} />
          <select
            aria-label="Preview zoom"
            value={zoom}
            onChange={(e) => Z(e.target.value)}
          >
            {["Fit", "75%", "125%", "150%", "200%"].map((k) => (
              <option key={k}>{k}</option>
            ))}
          </select>
        </label>
        <Icon
          className={grid ? "active" : ""}
          label="Composition grid"
          onClick={() => G(!grid)}
        >
          <Grid3X3 />
        </Icon>
        <Icon
          label={full ? "Exit fullscreen" : "Fullscreen"}
          onClick={() => F(!full)}
        >
          {full ? <Minimize /> : <Maximize />}
        </Icon>
        <Icon
          label="Inspector panel"
          className="mobile"
          onClick={() => show("Inspector")}
        >
          <SlidersHorizontal />
        </Icon>
      </div>
      <div className="viewport">
        <div
          className={"picture " + (p.settings.vertical ? "portrait" : "")}
          style={{
            transform:
              zoom === "Fit"
                ? undefined
                : "scale(" + parseInt(zoom) / 100 + ")",
          }}
        >
          <Visual p={p} s={s} at={at} />
          {grid && <div className="guides" />}
        </div>
      </div>
      <div className="transport">
        <div className="times">
          <span>{tc(t, fps)}</span>
          <span className="total"> / &nbsp;{tc(length(p), fps)}</span>
        </div>
        <div className="flex items-center controls">
          <Icon
            label="Previous scene"
            onClick={() => select(Math.max(i - 1, 0))}
          >
            <SkipBack fill="currentColor" />
          </Icon>
          <Icon label="Previous frame" onClick={() => seek(t - 1 / fps)}>
            <StepBack />
          </Icon>
          <Icon
            label={playing ? "Pause" : "Play"}
            className="play"
            onClick={play}
          >
            {playing ? (
              <Pause fill="currentColor" />
            ) : (
              <Play fill="currentColor" />
            )}
          </Icon>
          <Icon label="Next frame" onClick={() => seek(t + 1 / fps)}>
            <StepForward />
          </Icon>
          <Icon label="Next scene" onClick={() => select(i + 1)}>
            <SkipForward fill="currentColor" />
          </Icon>
        </div>
        <div className="justify-self-end flex items-center gap-1">
          <Icon
            label="Loop playback"
            className={(loop ? "active " : "") + "wide"}
            onClick={() => set({ loop: !loop })}
          >
            <Repeat2 />
          </Icon>
          <Icon
            label={muted ? "Unmute" : "Mute"}
            onClick={() => set({ muted: !muted })}
          >
            {muted ? <VolumeX /> : <Volume2 />}
          </Icon>
          <label className="tinyselect">
            {speed}x<ChevronDown size={13} />
            <select
              aria-label="Speed"
              value={speed}
              onChange={(e) => set({ speed: +e.target.value })}
            >
              {[0.5, 1, 1.5, 2].map((x) => (
                <option key={x} value={x}>
                  {x}x
                </option>
              ))}
            </select>
          </label>
        </div>
      </div>
      {s.voice && (
        <Track
          key={s.voice}
          src={media(s.voice)!}
          at={s.trim + at}
          level={track.voice_gain}
        />
      )}
      {track.music && (
        <Track
          src={media(track.music)!}
          at={t}
          loop
          level={
            track.music_gain *
            (vo && track.duck && track.voice_gain && vo.duration > at + s.trim
              ? 0.45
              : 1)
          }
        />
      )}
    </section>
  );
}
