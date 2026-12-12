import {
  useRef,
  useState,
  useEffect,
  type PointerEvent,
  type CSSProperties,
} from "react";
import {
  Film,
  Mic,
  Music2,
  Volume2,
  VolumeX,
  Scissors,
  Copy,
  Trash2,
  Magnet,
  Maximize2,
  Minimize2,
  ZoomIn,
  ZoomOut,
  Lock,
  LockOpen,
  Scan,
} from "lucide-react";
import {
  useStore,
  edit,
  seek,
  select,
  show,
  move,
  length,
  locate,
  duplicate,
  split,
  short,
  pad,
  media,
  roundFrame,
  patch,
  type Asset,
} from "./model";
import { Icon, Thumb } from "./ui";
function Wave({
  asset,
  from = 0,
  duration,
  loop = false,
}: {
  asset?: Asset;
  from?: number;
  duration: number;
  loop?: boolean;
}) {
  const ref = useRef<HTMLCanvasElement>(null);
  useEffect(() => {
    const canvas = ref.current!;
    function draw() {
      const ctx = canvas.getContext("2d")!;
      const w = canvas.clientWidth,
        h = canvas.clientHeight;
      canvas.width = Math.min(16000, w * 2);
      canvas.height = h * 2;
      ctx.scale(canvas.width / (w || 1), 2);
      ctx.fillStyle = getComputedStyle(canvas).color;
      if (!asset?.peaks.length) return;
      for (let x = 0; x < w; x += 2.35) {
        const at = from + (x / w) * duration;
        const pos = Math.floor(
          ((loop ? at % asset.duration : at) * asset.peaks.length) /
            asset.duration,
        );
        const amp = asset.peaks[pos] || 0;
        const height = Math.max(1, (h - 5) * amp);
        ctx.fillRect(x, (h - height) / 2, 1.42, height);
      }
    }
    const obs = new ResizeObserver(draw);
    obs.observe(canvas);
    draw();
    return () => obs.disconnect();
  }, [asset, duration, from, loop]);
  return <canvas ref={ref} />;
}
export function Timeline() {
  const { p, t, assets, playing } = useStore(),
    i = locate(p, t);
  const [zoom, Z] = useState(1),
    [snap, S] = useState(true),
    [expanded, E] = useState(false),
    [locked, L] = useState([false, false, false]);
  const scroll = useRef<HTMLDivElement>(null),
    inner = useRef<HTMLDivElement>(null);
  const total = length(p),
    tr = p.timeline;
  const [width, W] = useState(1100);
  useEffect(() => {
    const ob = new ResizeObserver(() => W(scroll.current?.clientWidth || 1100));
    ob.observe(scroll.current!);
    return () => ob.disconnect();
  }, []);
  const span = total / zoom;
  const step =
    [0.5, 1, 2, 5, 10, 15, 30, 60, 120, 300, 600, 1800, 3600].find(
      (n) => n >= span / (width / 110),
    ) || 7200;
  function scrub(e: PointerEvent<HTMLDivElement>) {
    const rect = inner.current!.getBoundingClientRect();
    const target = ((e.clientX - rect.left) * total) / rect.width;
    const nearest = p.scenes
      .map((_, j) => length(p, j))
      .find((x) => Math.abs(x - target) < (total * 6) / rect.width);
    seek(snap && nearest !== undefined ? nearest : target);
  }
  useEffect(() => {
    const el = scroll.current!;
    const x = (t / total) * el.scrollWidth;
    if (x < el.scrollLeft || x >= el.scrollLeft + el.clientWidth)
      el.scrollLeft = Math.max(0, x - el.clientWidth * 0.25);
  }, [i, playing, zoom, Math.floor((t * zoom * 5) / total)]);
  const aud = (k: string | null) => assets.find((a) => a.id === k);
  const mute = (key: "voice_gain" | "music_gain") =>
    edit({
      timeline: { ...tr, [key]: tr[key] ? 0 : key === "voice_gain" ? 1 : 0.35 },
    });
  function resize(e: PointerEvent<HTMLDivElement>, j: number) {
    e.stopPropagation();
    e.preventDefault();
    const x = e.clientX,
      old = p.scenes[j].duration_seconds,
      scale = total / inner.current!.clientWidth;
    const clip = e.currentTarget.parentElement!;
    let next = old;
    function drag(evt: globalThis.PointerEvent) {
      const change = (evt.clientX - x) * scale;
      next = Math.max(
        0.25,
        Math.min(
          1800,
          snap
            ? Math.round((old + change) * 4) / 4
            : roundFrame(old + change, p.settings.fps),
        ),
      );
      clip.style.width = (next / total) * 100 + "%";
    }
    function done() {
      window.removeEventListener("pointermove", drag);
      if (next !== old) patch({ duration_seconds: next }, j);
    }
    window.addEventListener("pointermove", drag);
    window.addEventListener("pointerup", done, { once: true });
  }
  return (
    <section className={"timeline " + (expanded ? "expanded" : "")}>
      <div className="bar tools">
        <b>Timeline</b>
        <i className="line" />
        <Icon
          label="Split at playhead (S)"
          disabled={locked[0]}
          onClick={split}
        >
          <Scissors />
        </Icon>
        <Icon label="Duplicate scene" disabled={locked[0]} onClick={duplicate}>
          <Copy />
        </Icon>
        <Icon
          label="Delete scene"
          disabled={locked[0] || p.scenes.length === 1}
          onClick={() => show("Delete scene")}
        >
          <Trash2 />
        </Icon>
        <i className="line" />
        <Icon
          label="Snap to cuts"
          className={snap ? "active" : ""}
          onClick={() => S(!snap)}
        >
          <Magnet />
        </Icon>
        <div className="grow" />
        <Icon label="Zoom out" onClick={() => Z(Math.max(1, zoom / 1.6))}>
          <ZoomOut />
        </Icon>
        <input
          aria-label="Timeline zoom"
          type="range"
          min={1}
          max={8}
          step=".05"
          value={zoom}
          onChange={(e) => Z(+e.target.value)}
          style={{ "--percent": ((zoom - 1) * 100) / 7 + "%" } as CSSProperties}
        />
        <Icon label="Zoom in" onClick={() => Z(Math.min(8, zoom * 1.6))}>
          <ZoomIn />
        </Icon>
        <Icon label="Fit timeline" onClick={() => Z(1)}>
          <Scan />
        </Icon>
        <i className="line" />
        <Icon label="Expand timeline" onClick={() => E(!expanded)}>
          {expanded ? <Minimize2 /> : <Maximize2 />}
        </Icon>
      </div>
      <div className="rails">
        <div className="labels rows">
          <div className="rulerlabel"></div>
          {["Video", "Narration", "Music"].map((label, j) => {
            const key = j === 1 ? "voice_gain" : "music_gain";
            return (
              <div key={label} className={"track label" + j}>
                {j === 0 ? <Film /> : j === 1 ? <Mic /> : <Music2 />}
                <span>{label}</span>
                <div className="grow" />
                {j > 0 && (
                  <Icon
                    disabled={locked[j]}
                    label={(tr[key] ? "Mute " : "Unmute ") + label}
                    onClick={() => mute(key)}
                  >
                    {tr[key] ? <Volume2 /> : <VolumeX />}
                  </Icon>
                )}
                <Icon
                  label={(locked[j] ? "Unlock " : "Lock ") + label + " lane"}
                  className={locked[j] ? "active" : ""}
                  onClick={() => L(locked.map((k, v) => (j === v ? !k : k)))}
                >
                  {locked[j] ? <Lock /> : <LockOpen />}
                </Icon>
              </div>
            );
          })}
        </div>
        <div className="scroll" ref={scroll}>
          <div
            className="rows cuts"
            ref={inner}
            style={{ width: zoom * 100 + "%" }}
          >
            <div
              className="ruler"
              onPointerDown={(e) => {
                e.currentTarget.setPointerCapture(e.pointerId);
                scrub(e);
              }}
              onPointerMove={(e) => {
                if (e.buttons) scrub(e);
              }}
            >
              {Array.from({ length: Math.ceil(total / step) }, (_, j) => (
                <div
                  className="tick"
                  key={j}
                  style={{
                    left: ((step * j) / total) * 100 + "%",
                    width: (step / total) * 100 + "%",
                  }}
                >
                  {step < 1 ? (j * step).toFixed(1) : short(j * step)}
                  {Array.from({ length: 10 }, (_, n) => (
                    <i key={n} style={{ left: n * 10 + "%" }} />
                  ))}
                </div>
              ))}
            </div>
            <div className="lane videos">
              {p.scenes.map((s, j) => (
                <div
                  className={"clip " + (j === i ? "selected" : "")}
                  key={s.scene_id}
                  style={{
                    width:
                      (roundFrame(s.duration_seconds, p.settings.fps) / total) *
                        100 +
                      "%",
                  }}
                  draggable={!locked[0]}
                  onDragStart={(e) =>
                    e.dataTransfer.setData("scene", String(j))
                  }
                  onDragOver={(e) => e.preventDefault()}
                  onDrop={(e) => {
                    if (!locked[0] && e.dataTransfer.types.includes("scene"))
                      move(+e.dataTransfer.getData("scene"), j);
                  }}
                  onClick={(e) => {
                    if (!locked[0]) {
                      const ratio =
                        (e.clientX -
                          e.currentTarget.getBoundingClientRect().left) /
                        e.currentTarget.clientWidth;
                      seek(length(p, j) + ratio * s.duration_seconds);
                    }
                  }}
                >
                  <div
                    className="strip"
                    style={
                      aud(s.asset_id)?.thumbnail
                        ? {
                            backgroundImage:
                              "url(" + media(s.asset_id, true) + ")",
                          }
                        : {}
                    }
                  >
                    {" "}
                    {!aud(s.asset_id)?.thumbnail && <Thumb s={s} />}
                  </div>
                  <span>
                    {pad(j + 1)} &nbsp;{s.title}
                  </span>
                  {!locked[0] && (
                    <div
                      className="handle"
                      title="Drag to trim scene"
                      onPointerDown={(e) => resize(e, j)}
                      onClick={(e) => e.stopPropagation()}
                      draggable
                      onDragStart={(e) => {
                        e.stopPropagation();
                        e.preventDefault();
                      }}
                    />
                  )}
                </div>
              ))}
            </div>
            <div className={"lane voices " + (!tr.voice_gain ? "dim" : "")}>
              {p.scenes.map((s, j) => (
                <button
                  className="wave"
                  key={s.scene_id}
                  style={{
                    width:
                      (roundFrame(s.duration_seconds, p.settings.fps) / total) *
                        100 +
                      "%",
                  }}
                  disabled={locked[1]}
                  title={"Edit narration · " + s.title}
                  onClick={() => {
                    select(j);
                    show("Audio");
                  }}
                >
                  {s.voice ? (
                    <Wave
                      asset={aud(s.voice)}
                      from={s.trim}
                      duration={s.duration_seconds}
                    />
                  ) : (
                    <span>+ Voice</span>
                  )}
                </button>
              ))}
            </div>
            <div className={"lane music " + (!tr.music_gain ? "dim" : "")}>
              <button
                className="wave w-full"
                title="Edit music"
                disabled={locked[2]}
                onClick={() => show("Audio")}
              >
                {tr.music ? (
                  <Wave asset={aud(tr.music)} duration={total} loop />
                ) : (
                  <span>+ Add music</span>
                )}
              </button>
            </div>
            <div className="needle" style={{ left: (t / total) * 100 + "%" }}>
              <i />
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
