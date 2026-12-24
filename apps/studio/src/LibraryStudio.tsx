import {
  lazy,
  Suspense,
  useState,
  useEffect,
  useRef,
  type ReactNode,
} from "react";
import {
  Box,
  Clapperboard,
  Play,
  Pause,
  Upload,
  Undo2,
  Redo2,
  Save,
  Plus,
  ChevronRight,
  Camera,
  Sun,
  Waypoints,
  Cloud,
  History,
  Film,
  Download,
  Check,
  Layers,
} from "lucide-react";
import { api, notify, useStore, type Job } from "./model";
const WorldViewport = lazy(async () => ({
  default: (await import("./WorldViewport")).WorldViewport,
}));
import "./library.css";
import { GpuConnect, type Remote } from "./GpuConnect";

type Row = {
  redistribute: boolean;
  name: string;
  id: string;
  revision: number;
  digest: string;
  kind: string;
  bytes: number;
  camera: any;
  plan: any;
  ext: string;
};
type Task = "still" | "movie" | "shot" | "scene";
const run = (p: string, b?: any) => api("worlds" + p, b);
function N({
  label,
  value,
  change,
}: {
  label: string;
  value: number;
  change: (n: number) => void;
}) {
  return (
    <label>
      {label}
      <input
        key={value}
        type="number"
        step="any"
        defaultValue={+value.toFixed(4)}
        onKeyDown={(e) => {
          if (e.key === "Enter") e.currentTarget.blur();
        }}
        onBlur={(e) => {
          if (e.target.value && +e.target.value !== +value.toFixed(4))
            change(+e.target.value);
        }}
      />
    </label>
  );
}
function Choice({
  label,
  value,
  list,
  change,
}: {
  label: string;
  value: string | number;
  list: (string | number)[];
  change: (s: string) => void;
}) {
  return (
    <label>
      {label}
      <select value={value} onChange={(e) => change(e.target.value)}>
        {list.map((x) => (
          <option key={x}>{x}</option>
        ))}
      </select>
    </label>
  );
}
function Group({
  name,
  icon,
  children,
  open = false,
}: {
  name: string;
  icon: ReactNode;
  children: ReactNode;
  open?: boolean;
}) {
  return (
    <details open={open}>
      <summary>
        {icon}
        {name}
        <ChevronRight />
      </summary>
      <section>{children}</section>
    </details>
  );
}
export function WorldJob({ j }: { j: Job }) {
  const [out, result] = useState<any>();
  const url = "/api/worlds/result/" + j.id + "/";
  const remote = j.id.startsWith("world_ssh_");
  useEffect(() => {
    if (j.state === "complete")
      run("/result/" + j.id + "/manifest")
        .then(result)
        .catch(notify);
  }, [j.id, j.state]);
  return (
    <div className="worldJob">
      <b>{j.name}</b>
      <span>{j.state}</span>
      <progress max={100} value={j.progress} />
      <small>{j.detail}</small>
      {remote && (
        <small>End your rental at the provider to stop billing.</small>
      )}
      {out?.remote_frames > 0 && (
        <small>
          {(out.remote_seconds / out.remote_frames).toFixed(2)} s/frame
          including transfer · estimated compute ${out.compute_estimate_usd}
        </small>
      )}
      {j.has_frame && (
        <img src={"/api/jobs/" + j.id + "/frame?v=" + j.progress} />
      )}
      {out?.output.endsWith(".png") && <img src={url + "media"} />}
      {out?.output.endsWith(".mp4") && (
        <video controls preload="metadata" src={url + "media"} />
      )}
      <div>
        {["queued", "running"].includes(j.state) && (
          <button
            onClick={() => api("jobs/" + j.id + "/cancel", {}).catch(notify)}
          >
            Stop & retain frames
          </button>
        )}
        {["cancelled", "failed"].includes(j.state) && (
          <button
            onClick={() => {
              if (
                remote &&
                !window.confirm(
                  "Resume " +
                    j.name +
                    "? This sends the packed scene again, with a fresh timeout. You must end the rental at the provider.",
                )
              )
                return;
              api(
                "jobs/" + j.id + "/retry",
                remote ? { confirm_gpu: true } : {},
              ).catch(notify);
            }}
          >
            Resume
          </button>
        )}
        {out && (
          <>
            <a download href={url + "media"}>
              Output
            </a>
            <a download href={url + "scene"}>
              Blender
            </a>
            {out.requested > 0 && (
              <a download href={url + "frames"}>
                Frames
              </a>
            )}
            <a download href={url + "manifest"}>
              Report
            </a>
          </>
        )}
        {j.state !== "queued" && (
          <a download href={"/api/jobs/" + j.id + "/log"}>
            Log
          </a>
        )}
      </div>
    </div>
  );
}

export function LibraryStudio() {
  const [showGpu, gpuPanel] = useState(false);
  const [lib, library] = useState<any>(),
    [r, report] = useState<any>(),
    [text, promptText] = useState(""),
    [busy, work] = useState(""),
    [i, choose] = useState(0),
    [frame, seek] = useState(0),
    [playing, play] = useState(false),
    [offline, disconnect] = useState(false),
    [history, past] = useState<any[]>([]),
    [future, next] = useState<any[]>([]),
    [project, bind] = useState<Row>(),
    [name, title] = useState("DXB · Morning approach"),
    [tab, panel] = useState("Camera"),
    [search, find] = useState(""),
    [track, channel] = useState("Exposure"),
    [mode, action] = useState("Import"),
    [showJobs, jobsView] = useState(false),
    [consent, rights] = useState(false),
    [message, status] = useState("");
  const jobs = useStore((s) => s.jobs);
  const pending = useRef(0),
    file = useRef<HTMLInputElement>(null);
  const p = r?.plan,
    q = p?.shots[i],
    c = q?.camera,
    a = p?.activity,
    w = p?.weather;
  const world: Row = lib?.worlds.find((x: Row) => x.id === p?.world);
  const url = "/api/worlds/library/" + p?.world + "/" + p?.digest;
  const edit = (data: any, idx = i) =>
    interpret({ plan: { ...p, ...data } }, idx);
  const shots = (rows: any[], idx = i) => edit({ shots: rows }, idx);
  const shot = (patch: any) =>
    shots(
      p.shots.map((x: any, j: number) => (j === i ? { ...x, ...patch } : x)),
    );
  const tr = p?.tracks[track] || {
    enabled: true,
    locked: false,
    keys: [],
    interpolation: "LINEAR",
  };
  const adjust = (changes: any) =>
    edit({ tracks: { ...p.tracks, [track]: { ...tr, ...changes } } });
  const visibility = ["Aircraft", "Vehicles", "Crew"].includes(track);
  function camera(patch: any) {
    if (q.lock) {
      notify(Error("Unlock this camera first"));
      return;
    }
    if (patch.point) {
      const keys = [
        ...c.keys,
        [0, patch.point[0], patch.point[1], c.position[2]],
      ];
      patch = {
        keys: keys.map((pt: number[], j: number) => [
          j / Math.max(1, keys.length - 1),
          ...pt.slice(1),
        ]),
        ...(keys.length > 1 ? { motion: "path" } : {}),
      };
    }
    if (patch.tracking === false || patch.target) patch.follow = "";
    const newCamera = { ...c, ...patch };
    if (patch.target) {
      const target =
        Object.keys(lib.targets).find(
          (k) =>
            JSON.stringify(lib.targets[k]) === JSON.stringify(patch.target),
        ) || "Custom";
      edit({
        target,
        shots: p.shots.map((s: any, n: number) =>
          n === i ? { ...s, camera: newCamera } : s,
        ),
      });
    } else shot({ camera: newCamera });
  }
  function weather(patch: any) {
    edit({ weather: { ...w, ...patch } });
  }
  const paths = (x: number[]) =>
    x
      .slice(1)
      .map((n) => Math.round(n))
      .join(" / ");
  async function reload(scan = false) {
    const data = await run(scan ? "/scan" : "", scan ? {} : undefined);
    library(data);
    return data;
  }
  async function interpret(body: any, idx = 0, record = true, fresh = false) {
    const id = ++pending.current;
    work("Checking plan…");
    try {
      const res = await run("/plan", { offline, index: idx, ...body });
      if (id !== pending.current) return;
      if (fresh) {
        past([]);
        next([]);
        seek(0);
        play(false);
        jobsView(false);
      } else if (record && p) {
        past((x) => [...x.slice(-49), { plan: p, i }]);
        next([]);
      }
      choose(idx);
      report(res);
      seek((f) => Math.min(f, res.count - 1));
      status("");
      if (body.text) {
        promptText("");
        if (
          res.plan.weather.mode !== "manual" &&
          body.text.toLowerCase().includes("weather")
        )
          panel("Weather");
      }
      return res;
    } catch (e) {
      if (id === pending.current) notify(e);
    } finally {
      if (id === pending.current) work("");
    }
  }
  async function loadWorld(id: string) {
    if (await interpret({ world: id }, 0, false, true)) {
      bind(undefined);
      title("New world sequence");
    }
  }
  useEffect(() => {
    reload()
      .then((d) => {
        if (d.worlds.length) loadWorld(d.worlds[0].id);
      })
      .catch(notify);
  }, []);
  useEffect(() => {
    if (!p || !playing) return;
    const start = performance.now(),
      base = frame;
    const timer = setInterval(() => {
      const f = base + Math.floor(((performance.now() - start) * p.fps) / 1000);
      seek(Math.min(r.count - 1, f));
      if (f >= r.count - 1) play(false);
    }, 30);
    return () => clearInterval(timer);
  }, [playing, r]);
  async function store(asNew = false) {
    if (!p) return;
    try {
      const res = await run("/save", {
        name,
        plan: p,
        ...(!asNew && project
          ? { id: project.id, revision: project.revision }
          : {}),
      });
      bind(res);
      status("Saved · v" + res.revision);
      await reload();
    } catch (e) {
      notify(e);
    }
  }
  useEffect(() => {
    if (
      !project ||
      !p ||
      (JSON.stringify(project.plan) === JSON.stringify(p) &&
        name === project.name)
    )
      return;
    const id = setTimeout(() => store(), 1600);
    return () => clearTimeout(id);
  }, [p, name, project]);
  async function open(id: string, v?: number) {
    const data = await run("/project/" + id + (v ? "?revision=" + v : ""));
    if (await interpret({ plan: data.plan }, 0, true, !v)) {
      if (!v) bind(data);
      title(data.name);
    }
  }
  async function upload(f: File) {
    work("Inspecting packed world in Blender…");
    try {
      const data = new FormData();
      data.append("file", f);
      data.append(
        "name",
        mode === "Import"
          ? f.name.replace(/(\.world)?\.(zip|blend)$/i, "")
          : world.name,
      );
      if (mode !== "Import") data.append("key", world.id);
      data.append("relink", String(mode === "Relink"));
      data.append("redistribute", String(consent));
      const item = await run("/import", data);
      await reload();
      await loadWorld(item.id);
    } catch (e) {
      notify(e);
    } finally {
      work("");
    }
  }
  async function operate(op: string, version = 1) {
    const n = ["rename", "duplicate"].includes(op)
      ? window.prompt(
          "World name",
          world.name + (op === "duplicate" ? " copy" : ""),
        )
      : undefined;
    if (n === null) return;
    const x = await run("/edit/" + world.id, { action: op, name: n, version });
    if (x.path) {
      status(x.path);
      return;
    }
    await reload();
    if (op !== "rename") await loadWorld(x.id);
  }
  function undo(redo = false) {
    const entry = (redo ? future : history).at(-1);
    if (!entry) return;
    const other = { plan: p, i };
    interpret({ plan: entry.plan }, entry.i, false).then((ok) => {
      if (ok) {
        (redo ? next : past)((x) => x.slice(0, -1));
        (redo ? past : next)((x) => [...x, other]);
      }
    });
  }
  async function queue(task: Task, remote?: Remote) {
    if (!p) return;
    const snapshot = structuredClone(p);
    if (remote) snapshot.device = "GPU";
    if (task === "scene") snapshot.device = "CPU";
    if (r.weather.id) snapshot.weather.lock = r.weather.id;
    const j = await run("/render", {
      plan: snapshot,
      remote,
      task,
      frame,
      shot: i,
      offline,
    });
    jobsView(true);
    status("Queued · " + j.id.slice(6, 13));
  }
  function reorder(dir: number) {
    const target = i + dir,
      rows = [...p.shots];
    if (target < 0 || target >= rows.length || rows[target].lock || q.lock)
      return;
    rows[i] = rows[target];
    rows[target] = q;
    shots(rows, target);
  }
  function insert(type: string) {
    const rows = [...p.shots],
      duplicate = structuredClone(q);
    duplicate.lock = false;
    duplicate.enabled = true;
    if (type === "add") {
      duplicate.title = "Angle " + (rows.length + 1);
      duplicate.camera.motion = "static";
    }
    if (type === "split") {
      const segment = r.shots.find((s: any) => s.index === i);
      if (
        !segment ||
        frame <= segment.first ||
        frame > segment.last ||
        q.lock
      ) {
        notify(Error("Place the playhead inside an unlocked active shot."));
        return;
      }
      const part = (frame - segment.first) / p.fps;
      const crop = (start: number, end: number) => ({
        ...q,
        duration: (end - start) / p.fps,
        source_duration: q.source_duration ?? q.duration,
        offset: (q.offset || 0) + start / p.fps,
      });
      rows[i] = crop(0, Math.round(part * p.fps));
      Object.assign(
        duplicate,
        crop(frame - segment.first, segment.last - segment.first + 1),
      );
    }
    if (type === "duplicate") duplicate.title += " copy";
    rows.splice(i + 1, 0, duplicate);
    shots(rows, i + 1);
  }
  const entries = lib?.worlds || [];
  const controls = (
    obj: any,
    fn: (a: any) => void,
    labels: Record<string, string>,
  ) =>
    Object.entries(labels).map(([k, label]) => (
      <N key={k} label={label} value={obj[k]} change={(v) => fn({ [k]: v })} />
    ));
  const boolean = (
    obj: any,
    fn: (a: any) => void,
    key: string,
    label: string,
  ) => (
    <label className="wBool">
      <input
        type="checkbox"
        checked={obj[key]}
        onChange={(e) => fn({ [key]: e.target.checked })}
      />
      {label}
    </label>
  );
  return (
    <div className="libraryStudio">
      {showGpu && (
        <GpuConnect
          host={lib?.gpu_host || "cineforge-gpu"}
          canBuild={Boolean(p && !busy && r.weather.available)}
          count={r?.count || 0}
          active={q?.enabled ? Math.round(q.duration * p.fps) : 0}
          frame={frame}
          blocked={
            !p
              ? "Import a world first."
              : !r.weather.available
                ? "Choose available weather first."
                : p.format === "Blender"
                  ? "Choose an image or movie format in Output."
                  : busy
          }
          offline={offline}
          submit={queue}
          close={() => gpuPanel(false)}
        />
      )}
      <form
        onSubmit={(e) => {
          e.preventDefault();
          if (text.trim()) interpret({ text, plan: p }, i);
        }}
      >
        <Clapperboard />
        <input
          aria-label="Direct a world"
          placeholder="Describe your shot or a change, e.g. Move the camera 300 metres higher…"
          value={text}
          onChange={(e) => promptText(e.target.value)}
        />
        <button className="wAction" disabled={!!busy || !text.trim()}>
          Direct shot
        </button>
        <button
          type="button"
          disabled={!p || !!busy || !r.weather.available}
          onClick={() => queue("still").catch(notify)}
        >
          <Camera />
          Preview
        </button>
        <button
          type="button"
          disabled={!p || !!busy || !r.weather.available}
          onClick={() => queue("movie").catch(notify)}
        >
          <Film />
          Render
        </button>
        <button type="button" onClick={() => gpuPanel(true)}>
          <Cloud />
          Cloud GPU
        </button>
        <button type="button" disabled={!p} onClick={() => store()}>
          <Save />
          Save
        </button>
      </form>
      <div className="wBody">
        <aside>
          <Group icon={<Box />} name="World library" open>
            {entries.map((o: Row) => (
              <button
                className={world?.id === o.id ? "selected wRow" : "wRow"}
                key={o.id}
                onClick={() => loadWorld(o.id)}
              >
                {o.name}
                <small>v{o.revision}</small>
              </button>
            ))}
            <input
              type="file"
              hidden
              ref={file}
              accept=".blend,.zip"
              onChange={(e) => {
                const f = e.target.files?.[0];
                if (f) upload(f);
                e.target.value = "";
              }}
            />
            <div className="wFlex">
              {(world ? ["Import", "Update", "Relink"] : ["Import"]).map(
                (k) => (
                  <button
                    disabled={!!busy}
                    key={k}
                    onClick={() => {
                      action(k);
                      file.current?.click();
                    }}
                  >
                    {k === "Import" && <Upload />}
                    {k}
                  </button>
                ),
              )}
            </div>
            <small>Trusted packed .blend or world ZIP only</small>
            <label className="wBool">
              <input
                type="checkbox"
                checked={consent}
                onChange={(e) => rights(e.target.checked)}
              />
              I can redistribute this import
            </label>
            {world && (
              <>
                <div className="wFlex">
                  {["duplicate", "rename", "reveal"].map((k) => (
                    <button key={k} onClick={() => operate(k).catch(notify)}>
                      {k}
                    </button>
                  ))}
                </div>
                <div className="wFlex">
                  <a href={url + "/master"} download>
                    <Download />
                    Blender copy
                  </a>
                  {world.digest === p.digest && world.redistribute && (
                    <a href={url + "/export"} download>
                      Export ZIP
                    </a>
                  )}
                </div>
                <button
                  onClick={() =>
                    api(url.slice(5) + "/check")
                      .then(() => status("World files verified"))
                      .catch(notify)
                  }
                >
                  <Check />
                  Check integrity
                </button>
                {world.revision > 1 && (
                  <Choice
                    label="Restore world"
                    value={world.revision}
                    list={Array.from(
                      { length: world.revision },
                      (_, v) => v + 1,
                    )}
                    change={(v) => operate("restore", +v).catch(notify)}
                  />
                )}
              </>
            )}
          </Group>
          <Group name="Projects" icon={<History />} open>
            <input
              aria-label="World project name"
              value={name}
              onChange={(e) => title(e.target.value)}
            />
            <button disabled={!p} onClick={() => store(true)}>
              Save as new
            </button>
            {lib?.projects.map((o: Row) => (
              <button
                key={o.id}
                className={"wRow " + (project?.id === o.id ? "selected" : "")}
                onClick={() => open(o.id).catch(notify)}
              >
                {o.name}
                <small>v{o.revision}</small>
              </button>
            ))}
            {project && (
              <Choice
                label="Revert project"
                value={project.revision}
                list={Array.from({ length: project.revision }, (_, v) => v + 1)}
                change={(v) => open(project.id, +v).catch(notify)}
              />
            )}
          </Group>
          <Group name="Bookmarks" icon={<Camera />}>
            <button
              disabled={!q}
              onClick={() => {
                const n = window.prompt("Bookmark name");
                if (n)
                  run("/save", { name: n, camera: c })
                    .then(() => reload())
                    .catch(notify);
              }}
            >
              Save camera
            </button>
            {lib?.presets.map((o: Row) => (
              <button key={o.id} disabled={!q} onClick={() => camera(o.camera)}>
                {o.name}
              </button>
            ))}
          </Group>
          <Group name="Local assets" icon={<Layers />}>
            <small>
              {lib?.assets.length} indexed • {(lib?.usage / 1048576).toFixed(0)}{" "}
              MB in worlds
            </small>
            <button onClick={() => reload(true).catch(notify)}>
              Rescan library
            </button>
            <input
              placeholder="Filter filenames"
              value={search}
              onChange={(e) => find(e.target.value)}
            />
            {lib?.assets
              .filter((o: Row) =>
                o.name.toLowerCase().includes(search.toLowerCase()),
              )
              .slice(0, 100)
              .map((o: Row) => (
                <div className="wAsset" key={o.id}>
                  {o.name}
                  {[".blend", ".zip"].includes(o.ext) && (
                    <button
                      disabled={!!busy}
                      onClick={async () => {
                        work("Inspecting…");
                        try {
                          const x = await run("/register/" + o.id, {});
                          await reload();
                          await loadWorld(x.id);
                        } catch (e) {
                          notify(e);
                        } finally {
                          work("");
                        }
                      }}
                    >
                      Register
                    </button>
                  )}
                </div>
              ))}
            <small>{lib?.storage}</small>
          </Group>
        </aside>
        <div className="wMain">
          <div className="wStatus">
            <b>{world?.name || "CineForge Worlds"}</b>
            <span>{busy || message || "Local workspace"}</span>
            <button
              className={showJobs ? "selected" : ""}
              onClick={() => jobsView(!showJobs)}
            >
              {showJobs ? "Viewport" : "Render queue"}
            </button>
          </div>
          {showJobs ? (
            <div className="wJobs">
              {jobs
                .filter((j) => j.kind === "world")
                .map((j) => (
                  <WorldJob key={j.id} j={j} />
                ))}
              {!jobs.some((j) => j.kind === "world") && (
                <p>No world jobs yet.</p>
              )}
            </div>
          ) : r ? (
            <Suspense
              fallback={<div className="wEmpty">Opening viewport…</div>}
            >
              <WorldViewport
                key={p.digest}
                url={url}
                report={r}
                frame={frame}
                edit={camera}
              />
            </Suspense>
          ) : (
            <div className="wEmpty">
              <Box size={46} />
              <h2>Bring a world into Studio</h2>
              <p>
                Import a trusted packed Blender file or the DXB world package to
                start a reusable scene.
              </p>
              <button
                className="wAction"
                disabled={!!busy}
                onClick={() => {
                  action("Import");
                  file.current?.click();
                }}
              >
                Import world
              </button>
            </div>
          )}
          {p && (
            <div className="wTimeline">
              <div className="wFlex">
                <button
                  onClick={() => {
                    if (frame === r.count - 1) seek(0);
                    play(!playing);
                  }}
                >
                  {playing ? <Pause /> : <Play />}
                </button>
                <b>
                  {frame} / {r.count - 1}
                </b>{" "}
                <span>
                  {(r.count / p.fps).toFixed(2)} s · {p.fps} fps
                </span>
                <button
                  title="Undo world change"
                  disabled={!history.length}
                  onClick={() => undo()}
                >
                  <Undo2 />
                </button>
                <button
                  title="Redo world change"
                  disabled={!future.length}
                  onClick={() => undo(true)}
                >
                  <Redo2 />
                </button>
                <button onClick={() => insert("add")}>
                  <Plus />
                  Angle
                </button>
                <button onClick={() => insert("split")}>Split</button>
                <button onClick={() => insert("duplicate")}>Duplicate</button>
              </div>
              <input
                aria-label="World playhead"
                type="range"
                min="0"
                max={r.count - 1}
                value={frame}
                onChange={(e) => {
                  play(false);
                  seek(+e.target.value);
                  choose(
                    r.shots.find((s: any) => +e.target.value <= s.last).index,
                  );
                }}
              />
              <div className="wStrip">
                {p.shots.map((s: any, k: number) => (
                  <button
                    key={k}
                    className={i === k ? "selected" : ""}
                    style={{ flexGrow: s.duration }}
                    onClick={() => {
                      choose(k);
                      seek(r.shots.find((x: any) => x.index === k)?.first ?? 0);
                    }}
                  >
                    {k + 1} · {s.enabled ? s.title : "Off"} ·{" "}
                    {+s.duration.toFixed(2)}s
                  </button>
                ))}
              </div>
              <div className="wFlex">
                <N
                  label="Seconds"
                  value={q.duration}
                  change={(duration) =>
                    shot({ duration, offset: 0, source_duration: null })
                  }
                />
                <button disabled={i === 0} onClick={() => reorder(-1)}>
                  ←
                </button>
                <button
                  disabled={i === p.shots.length - 1}
                  onClick={() => reorder(1)}
                >
                  →
                </button>
                {boolean(q, shot, "enabled", "Active")}
                {boolean(q, shot, "lock", "Lock camera")}
                <button
                  disabled={!q.enabled || !r.weather.available}
                  onClick={() => queue("shot").catch(notify)}
                >
                  Render angle
                </button>
              </div>
            </div>
          )}
        </div>
        <aside>
          {r && (
            <>
              <div className="wTabs">
                {["Camera", "Weather", "Activity", "Output"].map((t) => (
                  <button
                    key={t}
                    className={t === tab ? "selected" : ""}
                    onClick={() => panel(t)}
                  >
                    {t}
                  </button>
                ))}
              </div>
              {tab === "Camera" && (
                <>
                  <Group name="Lens & movement" icon={<Camera />} open>
                    <input
                      aria-label="Angle name"
                      key={i + q.title}
                      defaultValue={q.title}
                      onBlur={(e) => shot({ title: e.target.value })}
                    />
                    <Choice
                      label="Movement"
                      value={c.motion}
                      change={(motion) => camera({ motion })}
                      list={[
                        "approach",
                        "static",
                        "pan",
                        "tilt",
                        "forward",
                        "backward",
                        "left",
                        "right",
                        "rise",
                        "descend",
                        "orbit",
                        "flyover",
                        "path",
                      ]}
                    />
                    <Choice
                      label="Interpolation"
                      value={c.easing}
                      change={(easing) => camera({ easing })}
                      list={["smooth", "linear", "ease in", "ease out"]}
                    />
                    {controls(c, camera, {
                      speed: "Travel speed",
                      pitch: "Pitch down °",
                      yaw: "Yaw °",
                      roll: "Roll °",
                      lens: "Lens mm",
                      sensor: "Sensor mm",
                      shift: "Vertical shift",
                    })}
                    <div className="wFlex">
                      {[14, 18, 24, 28, 35, 50, 70, 85, 135, 200, 400].map(
                        (l) => (
                          <button key={l} onClick={() => camera({ lens: l })}>
                            {l}
                          </button>
                        ),
                      )}
                    </div>
                    <small>
                      Field of view{" "}
                      {(
                        (360 / Math.PI) *
                        Math.atan(c.sensor / (2 * c.lens))
                      ).toFixed(1)}
                      °
                    </small>
                    {boolean(c, camera, "tracking", "Track target")}
                    {boolean(c, camera, "horizon", "Level horizon")}
                    {boolean(c, camera, "dof", "Depth of field")}
                    {controls(c, camera, {
                      aperture: "Aperture",
                      focus: "Focus m",
                    })}
                  </Group>
                  <Group name="Camera positions" icon={<Camera />}>
                    <div className="wFlex">
                      {Object.entries({
                        "Wide aerial": {
                          position: [439, 948, 416],
                          pitch: 35,
                          yaw: 202,
                          shift: 0.180354,
                          lens: 19.25,
                        },
                        "High aerial": {
                          position: [950, 2580, 1720],
                          pitch: 36,
                          yaw: 202,
                          shift: 0,
                          lens: 23,
                        },
                        "Top down": { pitch: 90, shift: 0 },
                        "Terminal roof": {
                          position: [0, 12, 48],
                          pitch: 18,
                          yaw: 0,
                          shift: 0,
                          lens: 28,
                        },
                        "Runway side": {
                          position: [240, 670, 3],
                          pitch: 2,
                          yaw: 180,
                          shift: 0,
                          lens: 70,
                        },
                        "Gate exterior": {
                          position: [50, 85, 12],
                          pitch: 6,
                          yaw: 211,
                          shift: 0,
                          lens: 35,
                        },
                      }).map(([k, v]) => (
                        <button
                          key={k}
                          onClick={() =>
                            camera({ ...v, tracking: false, motion: "static" })
                          }
                        >
                          {k}
                        </button>
                      ))}
                    </div>
                    <small>
                      Illustrative anchors. Check framing and obstructions with
                      Preview.
                    </small>
                  </Group>
                  <Group name="Coordinates & path" icon={<Waypoints />} open>
                    {["position", "target"].map((k) => (
                      <div className="wXYZ" key={k}>
                        {c[k].map((v: number, j: number) => (
                          <N
                            key={j}
                            label={k + " XYZ"[j + 1]}
                            value={v}
                            change={(n) =>
                              camera({
                                [k]: c[k].map((x: number, h: number) =>
                                  h === j ? n : x,
                                ),
                              })
                            }
                          />
                        ))}
                      </div>
                    ))}
                    <button
                      onClick={() => {
                        const val = window.prompt("Longitude, latitude");
                        if (val)
                          interpret(
                            {
                              plan: p,
                              coordinates: val.split(",").map(Number),
                            },
                            i,
                          );
                      }}
                    >
                      Set geographic position
                    </button>
                    {lib && (
                      <Choice
                        label="Look at"
                        list={["Custom", ...Object.keys(lib.targets)]}
                        value={p.target}
                        change={(target) => {
                          if (target !== "Custom")
                            camera({
                              target: lib.targets[target],
                              tracking: true,
                              shift: 0,
                            });
                        }}
                      />
                    )}
                    <Choice
                      label="Follow aircraft"
                      value={c.follow || "Off"}
                      list={["Off", ...r.planes.map((v: any) => v.stand)]}
                      change={(v) =>
                        camera({
                          follow: v === "Off" ? "" : v,
                          tracking: v !== "Off",
                          shift: 0,
                        })
                      }
                    />
                    <small>
                      Draw points on the ground or capture the camera position
                      below.
                    </small>
                    <button onClick={() => camera({ point: c.position })}>
                      Add position key
                    </button>
                    {c.keys.map((pt: number[], k: number) => (
                      <div key={k} className="wFlex">
                        <small>{paths(pt)} m</small>
                        <N
                          label="Time %"
                          value={pt[0] * 100}
                          change={(v) =>
                            camera({
                              keys: c.keys.map((x: number[], j: number) =>
                                j === k ? [v / 100, ...pt.slice(1)] : x,
                              ),
                            })
                          }
                        />
                        <button
                          onClick={() =>
                            camera({
                              keys: c.keys.filter(
                                (_: any, j: number) => j !== k,
                              ),
                              motion: c.keys.length <= 2 ? "static" : c.motion,
                            })
                          }
                        >
                          Remove
                        </button>
                      </div>
                    ))}
                  </Group>
                </>
              )}
              {tab === "Weather" && (
                <>
                  <Group name="Date & light" icon={<Sun />} open>
                    <label>
                      Local time
                      <input
                        aria-label="Local time"
                        type="datetime-local"
                        key={p.local}
                        defaultValue={p.local.slice(0, 16)}
                        onBlur={(e) => {
                          if (
                            e.target.value &&
                            p.local.slice(0, 16) !== e.target.value
                          )
                            edit({ local: e.target.value });
                        }}
                      />
                    </label>
                    <small>
                      {p.timezone} · {p.station}
                      <br />
                      Sun {r.sun.elevation.toFixed(2)}° elevation ·{" "}
                      {r.sun.azimuth.toFixed(2)}° azimuth
                      <br />
                      Sunrise {r.sun.sun_rise} · Sunset {r.sun.sun_set}
                      <br />
                      Civil twilight {r.sun.civil_rise} / {r.sun.civil_set} ·
                      Lunar cycle {Math.round(r.sun.moon_cycle_approx * 100)}%
                    </small>
                    {controls(w, weather, { exposure: "Exposure EV" })}
                    {world?.kind === "custom" && (
                      <>
                        {["timezone", "station"].map((k) => (
                          <label key={k}>
                            {k}
                            <input
                              defaultValue={p[k]}
                              onBlur={(e) => edit({ [k]: e.target.value })}
                            />
                          </label>
                        ))}
                        <N
                          label="Longitude"
                          value={p.origin[0]}
                          change={(x) => edit({ origin: [x, p.origin[1]] })}
                        />
                        <N
                          label="Latitude"
                          value={p.origin[1]}
                          change={(y) => edit({ origin: [p.origin[0], y] })}
                        />
                      </>
                    )}
                  </Group>
                  <Group name="Weather source" icon={<Cloud />} open>
                    <Choice
                      label="Source"
                      value={w.mode}
                      list={[
                        "manual",
                        "live",
                        "historical",
                        "forecast",
                        "cached",
                      ]}
                      change={(mode) => weather({ mode, lock: null })}
                    />
                    <label className="wBool">
                      <input
                        type="checkbox"
                        checked={offline}
                        onChange={(e) => {
                          disconnect(e.target.checked);
                          interpret(
                            { plan: p, offline: e.target.checked },
                            i,
                            false,
                          );
                        }}
                      />
                      Offline only
                    </label>
                    <p>
                      {r.weather.classification}{" "}
                      {r.weather.cached ? "· Cached" : ""}
                    </p>
                    {r.weather.provider && (
                      <>
                        <a
                          href={r.weather.source}
                          target="_blank"
                          rel="noreferrer"
                        >
                          {r.weather.provider}
                        </a>
                        <small>
                          Requested {r.weather.requested}
                          <br />
                          Valid {r.weather.valid}
                          <br />
                          {r.weather.confidence}
                          <br />
                          {r.weather.age_minutes != null &&
                            r.weather.age_minutes +
                              " min before observation query"}
                          <br />
                          Retrieved {r.weather.retrieved}
                          <br />
                          {Math.abs(r.weather.age_now_minutes)} min{" "}
                          {r.weather.age_now_minutes < 0 ? "ahead" : "ago"}
                          <br />
                          {r.weather.raw}
                        </small>
                        <details>
                          <summary>Reported conditions</summary>
                          {Object.entries(r.weather.fields).map(
                            ([key, value]) => (
                              <small key={key}>
                                {key} ·{" "}
                                {typeof value === "object"
                                  ? JSON.stringify(value)
                                  : String(value)}
                              </small>
                            ),
                          )}
                          <small>
                            °C · hPa · m · m/s · % · wind from true north
                          </small>
                        </details>
                        <small>
                          Missing · {r.weather.missing.join(", ") || "None"}
                        </small>
                        <div className="wFlex">
                          <button
                            onClick={() =>
                              weather({ lock: w.lock ? null : r.weather.id })
                            }
                          >
                            {w.lock ? "Unlock" : "Lock report"}
                          </button>
                          <button
                            disabled={offline || !!w.lock}
                            onClick={() =>
                              interpret({ plan: p, refresh: true }, i, false)
                            }
                          >
                            Refresh
                          </button>
                          <a
                            download="weather.json"
                            href={
                              "data:application/json;charset=utf-8," +
                              encodeURIComponent(
                                JSON.stringify(r.weather, null, 2),
                              )
                            }
                          >
                            Export
                          </a>
                        </div>
                        <button
                          onClick={() =>
                            weather({
                              ...r.weather.render,
                              mode: "manual",
                              lock: null,
                            })
                          }
                        >
                          Use as artistic values
                        </button>
                      </>
                    )}
                    {r.weather.warning && <p>{r.weather.warning}</p>}
                    {boolean(
                      w,
                      weather,
                      "volumetric",
                      "Volumetric clouds · expensive",
                    )}
                    {w.mode === "manual" &&
                      controls(w, weather, {
                        clouds: "Clouds %",
                        base: "Base m",
                        visibility: "Visibility m",
                        wind: "Wind m/s",
                        direction: "From °",
                        rain: "Rain %",
                        dust: "Dust %",
                      })}
                  </Group>
                </>
              )}
              {tab === "Activity" && (
                <Group name="Illustrative operations" icon={<Layers />} open>
                  <div className="wFlex">
                    {[
                      "Empty airport",
                      "Quiet morning",
                      "Normal operations",
                      "Busy morning",
                      "Peak operations",
                      "Night operations",
                      "Adverse weather",
                    ].map((t) => (
                      <button
                        key={t}
                        onClick={() => {
                          if (t === "Normal operations") edit({ activity: {} });
                          else
                            interpret(
                              {
                                plan: p,
                                text:
                                  t === "Adverse weather"
                                    ? "quiet airport in rain"
                                    : t,
                              },
                              i,
                            );
                        }}
                      >
                        {t}
                      </button>
                    ))}
                  </div>
                  {controls(
                    a,
                    (activity) => edit({ activity: { ...a, ...activity } }),
                    {
                      parked: "Parked · max 23",
                      taxi: "Taxiing · max 2",
                      service: "Service %",
                      traffic: "Highway %",
                      crew: "Crew · max 3",
                    },
                  )}
                  {boolean(
                    a,
                    (activity) => edit({ activity: { ...a, ...activity } }),
                    "extra_a380",
                    "Extra Emirates A380 at F12",
                  )}
                  <b>{r.planes.length} active aircraft</b>
                  {r.planes.map((o: any) => (
                    <div className="wFlex" key={o.stand}>
                      <button
                        title="Track stand"
                        onClick={() =>
                          camera({
                            target: o.position,
                            tracking: true,
                            shift: 0,
                          })
                        }
                      >
                        {o.stand} · {o.airline} {o.family}
                      </button>
                      <button
                        onClick={() =>
                          edit({
                            activity: { ...a, hidden: [...a.hidden, o.stand] },
                          })
                        }
                      >
                        Hide
                      </button>
                      {!["F8", "Z", "K"].includes(o.stand) && (
                        <select
                          aria-label={"Replace " + o.stand}
                          value={a.replacements[o.stand] || ""}
                          onChange={(e) => {
                            const map = { ...a.replacements };
                            if (e.target.value) map[o.stand] = e.target.value;
                            else delete map[o.stand];
                            edit({ activity: { ...a, replacements: map } });
                          }}
                        >
                          <option value="">Original</option>
                          {r.planes
                            .filter(
                              (v: any) =>
                                !v.registration &&
                                v.stand !== o.stand &&
                                !v.track,
                            )
                            .map((v: any) => (
                              <option value={v.stand} key={v.stand}>
                                {v.airline} {v.family} • {v.stand}
                              </option>
                            ))}
                        </select>
                      )}
                    </div>
                  ))}
                  {a.hidden.length > 0 && (
                    <button
                      onClick={() => edit({ activity: { ...a, hidden: [] } })}
                    >
                      Restore hidden aircraft
                    </button>
                  )}
                </Group>
              )}
              {tab === "Output" && (
                <>
                  <Group name="Cycles • AgX" icon={<Film />} open>
                    <Choice
                      label="Quality"
                      list={[
                        "draft",
                        "clean",
                        "production",
                        "cinematic",
                        "custom",
                      ]}
                      value={p.quality}
                      change={(quality) =>
                        edit({
                          quality,
                          height:
                            quality === "cinematic"
                              ? 2160
                              : quality === "production"
                                ? 1080
                                : p.height,
                        })
                      }
                    />
                    {p.quality === "custom" && (
                      <N
                        label="Samples"
                        value={p.samples}
                        change={(samples) => edit({ samples })}
                      />
                    )}
                    <Choice
                      label="Size"
                      list={[540, 720, 1080, 1440, 2160]}
                      value={p.height}
                      change={(height) => edit({ height: +height })}
                    />
                    <Choice
                      label="Frame rate"
                      list={[24, 25, 30, 48, 50, 60]}
                      value={p.fps}
                      change={(fps) => edit({ fps: +fps })}
                    />
                    {Object.entries({
                      aspect: ["16:9", "9:16"],
                      device: ["CPU", "GPU"],
                      format: [
                        "H264",
                        "H265",
                        "ProRes",
                        "PNG",
                        "EXR",
                        "Blender",
                      ],
                    }).map(([k, list]) => (
                      <Choice
                        key={k}
                        label={k}
                        value={p[k]}
                        list={list}
                        change={(v) => edit({ [k]: v })}
                      />
                    ))}
                    {controls(p, edit, {
                      threads: "Threads",
                      memory_mb: "RAM limit MiB",
                    })}
                    {boolean(p, edit, "blur", "Motion blur")}
                    <small>
                      Uncompressed estimate{" "}
                      {(r.estimated_raw_bytes / 2 ** 30).toFixed(2)} GiB ·{" "}
                      {(lib.free / 2 ** 30).toFixed(1)} GiB available
                    </small>
                    <button
                      disabled={!r.weather.available}
                      onClick={() => queue("scene").catch(notify)}
                    >
                      Build editable .blend
                    </button>
                  </Group>
                  <Group name="Research notes" icon={<History />}>
                    <textarea
                      defaultValue={p.notes}
                      onBlur={(e) => edit({ notes: e.target.value })}
                      placeholder="Sources, verified facts and reconstruction limits"
                    />
                  </Group>
                </>
              )}
              <Group name="Timeline tracks" icon={<Waypoints />}>
                <Choice
                  label="Track"
                  list={["Exposure", "Clouds", "Aircraft", "Vehicles", "Crew"]}
                  value={track}
                  change={channel}
                />
                <div className="wFlex">
                  {boolean(tr, adjust, "locked", "Lock")}
                  {boolean(tr, adjust, "enabled", "Enable")}
                </div>
                {!visibility && !tr.locked && (
                  <Choice
                    label="Curve"
                    list={["LINEAR", "BEZIER", "CONSTANT"]}
                    value={tr.interpolation}
                    change={(interpolation) => adjust({ interpolation })}
                  />
                )}
                <small>
                  {visibility
                    ? "Visibility • 0 hidden, 1 visible"
                    : track === "Clouds"
                      ? "Sky cloud mix • 0 to 100%"
                      : "Exposure • −8 to 8 EV"}{" "}
                  · master clock in seconds
                </small>
                <button
                  disabled={tr.locked}
                  onClick={() => {
                    const v = window.prompt(
                      "Value at frame " + frame,
                      visibility ? "1" : track === "Clouds" ? "50" : "0",
                    );
                    if (v !== null && Number.isFinite(+v)) {
                      const keys = [
                        ...tr.keys.filter(
                          (k: number[]) => Math.round(k[0] * p.fps) !== frame,
                        ),
                        [frame / p.fps, +v],
                      ].sort((a, b) => a[0] - b[0]);
                      adjust({ keys });
                    }
                  }}
                >
                  Key at frame {frame}
                </button>
                {tr.keys.map((key: number[], idx: number) => (
                  <div className="wFlex" key={idx}>
                    <button
                      onClick={() =>
                        seek(Math.min(r.count - 1, Math.round(key[0] * p.fps)))
                      }
                    >
                      F{Math.round(key[0] * p.fps)} · {key[1]}
                    </button>
                    {!tr.locked && (
                      <>
                        <N
                          label="s"
                          value={key[0]}
                          change={(v) =>
                            adjust({
                              keys: tr.keys.map((k: number[], j: number) =>
                                j === idx ? [v, key[1]] : k,
                              ),
                            })
                          }
                        />
                        <button
                          onClick={() =>
                            adjust({
                              keys: tr.keys.filter(
                                (_: any, j: number) => j !== idx,
                              ),
                            })
                          }
                        >
                          Remove
                        </button>
                      </>
                    )}
                  </div>
                ))}
                <small>Use a Blender preview to inspect track overrides.</small>
              </Group>
              <Group name="Interpreted plan" icon={<Clapperboard />} open>
                <small>
                  {p.subject} · {p.target} {p.airline} {p.aircraft}
                  <br />
                  {p.local.replace("T", " ")} · {p.timezone}
                  <br />
                  {w.mode} · {r.weather.classification}{" "}
                  {offline ? "· Offline" : ""}
                  <br />
                  {r.size.join(" × ")} · {p.fps} fps · {r.count} frames
                  <br />
                  {p.quality} · {p.format} · {p.device}
                </small>
                {r.warnings.map((t: string) => (
                  <small key={t}>{t}</small>
                ))}
              </Group>
            </>
          )}
        </aside>
      </div>
    </div>
  );
}
