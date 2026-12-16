import { FrameStudy } from "./FrameStudy";
import { Cast } from "./Cast";
import { useEffect, useState } from "react";
import {
  api,
  previewDefaults,
  edit,
  flush,
  id,
  loadProject,
  locate,
  media,
  notify,
  page,
  patch,
  select,
  show,
  useStore,
  type Project,
  type Decision,
  type Camera,
} from "./model";
import { Select } from "./ui";

type Cut = Decision & {
  id: string;
  first: number;
  stop: number;
  index: number;
  clock: number;
  camera: Camera;
  actions: string[];
};
type Row = {
  cuts: Cut[];
  id: string;
  key: string | null;
  frames: number;
  eye: number[][];
  warnings: string[];
};
function Path({ eye }: { eye: number[][] }) {
  const axis = (a: number[]) => {
    const lo = Math.min(...a),
      span = Math.max(...a) - lo;
    return a.map((v) => (span ? (v - lo) / span : 0.5));
  };
  const x = axis(eye.map((a) => a[0])),
    y = axis(eye.map((a) => a[1]));
  return (
    <svg
      viewBox="0 0 220 54"
      className="eyeplot"
      role="img"
      aria-label="Camera path in plan view"
    >
      <path d="M5 27H215 M110 5V49" stroke="#264253" />
      <polyline
        stroke="#60d9c7"
        fill="none"
        strokeWidth="2"
        points={eye
          .map((_, i) => [9 + x[i] * 202, 46 - y[i] * 38].join(","))
          .join(" ")}
      />
      <circle cx={9 + x[0] * 202} cy={46 - y[0] * 38} r={3.5} fill="#ffb365" />
    </svg>
  );
}
export function Review() {
  const { p, t, assets } = useStore(),
    i = locate(p, t),
    s = p.scenes[i],
    dir = s.direction;
  const [casting, cast] = useState(false);
  const [rows, setRows] = useState<Row[]>([]),
    [playing, run] = useState(false),
    [frame, seek] = useState(0);
  const last = useStore(
    (st) => st.jobs.find((j) => j.state === "complete")?.id,
  );
  const row = rows.find((r) => r.id === s.scene_id);
  const total = row?.frames || 1;
  const cut = row?.cuts?.find((c) => c.first <= frame && frame < c.stop);
  const reference = assets.find((a) => a.id === cut?.reference);
  function decide(
    c: Cut,
    status: string,
    key = c.reference,
    time = key === c.reference ? c.reference_time : 0,
  ) {
    patch({
      decisions: {
        ...s.decisions,
        [c.id]: {
          status,
          reference: key,
          reference_time: time,
          digest: c.digest,
        },
      },
      direction: s.direction,
    });
  }
  function adjust(c: Cut, camera: Camera) {
    if (c.index < 0) patch({ camera });
    else
      patch({
        shots: s.shots.map((a, i) => (i === c.index ? { ...a, camera } : a)),
      });
  }
  function duplicate(c: Cut) {
    const start = Math.floor((c.first + c.stop) / 2) / 12;
    const shots = s.shots.slice();
    shots.splice(c.index + 1, 0, { start, camera: { ...c.camera } });
    patch({ shots });
  }
  useEffect(() => {
    let active = true;
    const tid = setTimeout(
      () =>
        api<Row[]>("review", p)
          .then((r) => {
            if (active) setRows(r);
          })
          .catch((e) => {
            if (active) {
              setRows([]);
              notify(e);
            }
          }),
      160,
    );
    return () => {
      active = false;
      clearTimeout(tid);
    };
  }, [p, last]);
  useEffect(() => {
    run(false);
    seek(0);
  }, [i, row?.key]);
  useEffect(() => {
    if (!playing) return;
    const timer = setInterval(() => seek((f) => (f + 1) % total), 1000 / 12);
    return () => clearInterval(timer);
  }, [playing, total]);
  async function render(refresh: boolean, range?: Cut) {
    try {
      await flush();
      await api("jobs", {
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
        refresh,
        ...(range && { first: range.first, last: range.stop - 1 }),
      });
      page("Renders");
    } catch (e) {
      notify(e);
    }
  }
  async function load(file?: File, study = "northwell") {
    try {
      await flush();
      const project = file
        ? await api<Project>("story", JSON.parse(await file.text()))
        : await api<Project>("studies/" + study);
      loadProject(await api("projects", { ...project, id: id(), revision: 0 }));
      page("Review");
    } catch (e) {
      notify(e);
    }
  }
  if (casting) return <Cast close={() => cast(false)} />;
  return (
    <div className="reviewDesk">
      <div className="row reviewTools">
        <button className="secondary" onClick={() => cast(true)}>
          Characters
        </button>
        <button className="secondary" onClick={() => load()}>
          Open Northwell rescue
        </button>
        <button
          className="secondary"
          onClick={() => load(undefined, "departure")}
        >
          Open Departure study
        </button>
        <label className="secondary">
          Plan story JSON
          <input
            hidden
            type="file"
            accept=".json"
            onChange={(e) => load(e.target.files?.[0])}
          />
        </label>
        <div className="grow" />
        Project theme{" "}
        <Select
          label="Project theme"
          options={["Investigative", "Aviation", "Geographical", "Engineering"]}
          value={p.style || "Investigative"}
          onChange={(style) => edit({ style })}
        />
      </div>
      <div className="reviewLayout">
        <section className="shotList" aria-label="Shot storyboard">
          {p.scenes.map((item, k) => {
            const shot = rows[k];
            return (
              <button
                key={item.scene_id}
                onClick={() => select(k)}
                className={k === i ? "picked" : ""}
              >
                {shot?.key ? (
                  <img
                    loading="lazy"
                    src={
                      "/api/frames/" +
                      shot.key +
                      "/" +
                      Math.floor(shot.frames / 2)
                    }
                    alt=""
                  />
                ) : (
                  <span className="blankShot">
                    {String(k + 1).padStart(2, "0")}
                  </span>
                )}
                <span>
                  <b>{item.title}</b>
                  <small>
                    {item.duration_seconds}s ·{" "}
                    {item.direction?.review || "Unplanned"}
                  </small>
                </span>
              </button>
            );
          })}
        </section>
        <div className="stack">
          <small>{s.chapter || "SHOT " + (i + 1)}</small>
          <h2>{s.purpose || s.title}</h2>
          {s.cinematic && (
            <div
              className="row"
              style={{ overflowX: "auto" }}
              aria-label="Camera timeline"
            >
              {row?.cuts?.map((c, k) => (
                <button
                  key={c.id}
                  className={c === cut ? "primary" : "secondary"}
                  style={{ flexGrow: c.stop - c.first, whiteSpace: "nowrap" }}
                  onClick={() => {
                    run(false);
                    seek(c.first);
                  }}
                >
                  {k + 1} · {c.camera.preset} ·{" "}
                  {((c.stop - c.first) / 12).toFixed(1)} s
                </button>
              ))}
            </div>
          )}
          <div
            style={{
              display: "grid",
              gridTemplateColumns: reference ? "1fr 1fr" : "1fr",
              gap: 8,
            }}
          >
            {reference && cut && (
              <FrameStudy
                key={s.scene_id + ":" + cut.id + ":" + reference.id}
                asset={reference}
                at={cut.reference_time || 0}
                onPin={(t) => decide(cut, "Draft", reference.id, t)}
              />
            )}
            <div className="screening">
              {row?.key ? (
                <img
                  alt="Shot preview"
                  src={
                    "/api/frames/" + row.key + "/" + Math.min(frame, total - 1)
                  }
                />
              ) : (
                <button className="primary" onClick={() => render(false)}>
                  Render shot preview
                </button>
              )}
            </div>
          </div>
          <div className="row">
            <button
              className="secondary"
              disabled={!row?.key}
              onClick={() => run(!playing)}
            >
              {playing ? "Pause" : "Play shot"}
            </button>
            <input
              aria-label="Review frame"
              className="grow"
              type="range"
              min={0}
              max={total - 1}
              value={frame}
              onChange={(e) => {
                run(false);
                seek(+e.target.value);
              }}
            />
            <small>
              {frame + 1} / {total}
            </small>
          </div>
          <p>
            {dir?.action || "Open a directed project to review shot decisions."}
          </p>
          <div className="row reviewTools">
            <button className="secondary" onClick={() => page("Editor")}>
              Edit shot
            </button>
            <button
              className="secondary"
              onClick={() => {
                page("Editor");
                show("Instructions");
              }}
            >
              Replace instructions
            </button>
            <button className="secondary" onClick={() => render(true)}>
              Re-render shot
            </button>
          </div>
        </div>
        <aside className="stack">
          {dir && (
            <>
              <b>Shot decision</b>
              <Select
                label="Shot decision"
                options={[
                  "Draft",
                  "Needs improvement",
                  "Approved",
                  "Final rendered",
                ]}
                value={dir.review}
                onChange={(review) => patch({ direction: { ...dir, review } })}
              />
              <textarea
                className="textinput"
                placeholder="Review notes"
                value={dir.note || ""}
                onChange={(e) =>
                  patch({ direction: { ...dir, note: e.target.value } })
                }
              />
              <b>{dir.subject}</b>
              <small>
                {dir.visual} · {dir.style || p.style} · {s.environment.preset}
              </small>
            </>
          )}
          {s.cinematic && cut && (
            <>
              <b>Camera cut · {cut.status}</b>
              <small>
                World {cut.clock.toFixed(2)} s · Preview frames {cut.first}–
                {cut.stop - 1}
              </small>
              <small>{cut.actions.join(" / ") || dir?.action}</small>
              <Select
                label="Cut decision"
                value={cut.status}
                options={[
                  "Draft",
                  "Needs improvement",
                  "Approved",
                  "Final rendered",
                ]}
                onChange={(v) => decide(cut, v)}
              />
              <select
                className="textinput"
                aria-label="Cut reference"
                value={cut.reference || ""}
                onChange={(e) => decide(cut, "Draft", e.target.value || null)}
              >
                <option value="">Compare with local media</option>
                {assets
                  .filter((a) => ["photo", "video"].includes(a.category))
                  .map((a) => (
                    <option key={a.id} value={a.id}>
                      {a.name}
                    </option>
                  ))}
              </select>
              <label>
                Lens · {cut.camera.focal_length_mm} mm
                <input
                  type="range"
                  min="18"
                  max="120"
                  aria-label="Cut lens"
                  value={cut.camera.focal_length_mm}
                  onChange={(e) =>
                    adjust(cut, {
                      ...cut.camera,
                      focal_length_mm: Number(e.target.value),
                    })
                  }
                />
              </label>
              {cut.camera.position && cut.camera.end_position && (
                <button
                  className="secondary"
                  onClick={() =>
                    adjust(cut, {
                      ...cut.camera,
                      end_position: cut.camera.end_position!.map(
                        (v, k) => (v + cut.camera.position![k]) / 2,
                      ),
                    })
                  }
                >
                  Halve camera travel
                </button>
              )}
              <button
                className="secondary"
                onClick={() => duplicate(cut)}
                disabled={cut.stop - cut.first < 2}
              >
                Split with same camera
              </button>
              <button className="secondary" onClick={() => render(true, cut)}>
                Regenerate cut
              </button>
            </>
          )}
          <b>Camera and light</b>
          <small>
            {(cut?.camera || s.camera).preset} ·{" "}
            {(cut?.camera || s.camera).focal_length_mm} mm · {s.lighting.preset}
          </small>
          {row?.eye.length ? (
            <>
              <Path eye={row.eye} />
              <small>Camera XY · normalized from start point</small>
            </>
          ) : null}
          <b>Assets</b>
          {dir?.required.map((k) => {
            const a = assets.find((r) => r.id === k);
            return (
              <small key={k}>
                {a?.thumbnail && (
                  <a href={media(k, true)} target="_blank" rel="noreferrer">
                    <img
                      className="assetProof"
                      src={media(k, true)}
                      alt={"Inspect " + a.name}
                    />
                  </a>
                )}
                {a
                  ? a.name +
                    " · " +
                    a.license +
                    " · " +
                    (a.commercial_use || "unverified") +
                    " · " +
                    a.dimensions.map((d) => d.toFixed(2)).join(" × ")
                  : p.characters.find((c) => c.id === k)?.name ||
                    k + " · procedural"}
              </small>
            );
          })}
          <b>Project output</b>
          <small>
            {p.settings.profile} · {p.settings.fps} fps · {p.settings.samples}{" "}
            samples · {p.settings.backend}
          </small>
          {s.sources.length > 0 && (
            <>
              <b>Sources</b>
              {s.sources.map((key) => (
                <small key={key}>
                  {p.sources.find((v) => v.id === key)?.citation}
                </small>
              ))}
            </>
          )}
          <b>Continuity</b>
          <small>
            {dir?.links.length
              ? dir.links.join(", ")
              : "No earlier shot linked"}
          </small>
          {row?.warnings.map((w) => (
            <p className="reviewWarn" key={w}>
              {w}
            </p>
          ))}
        </aside>
      </div>
    </div>
  );
}
