import { ProductionCheck } from "./Production";
import { useEffect, useState, type ReactNode } from "react";
import { ArrowRight, Clapperboard, FileJson, Play, Film } from "lucide-react";
import {
  api,
  needsCycles,
  previewDefaults,
  productionLabels,
  flush,
  loadProject,
  page,
  sizes,
  useStore,
  state,
  set,
  type Asset,
  show,
  dimensions,
  type Job,
  type Project,
} from "./model";
import { AssetReview } from "./AssetReview";
import { Select, Field } from "./ui";
import { useReferences } from "./ModelReferences";
import {
  WorldInspector,
  WorldSettings,
  type WorldPlan,
  type WorldRequest,
} from "./World";

type Offer = {
  provider: string;
  key: string;
  subject: string;
  source: string;
  licence: string;
  attribution: string;
  bytes: number;
  enabled: boolean;
};
type Requirement = {
  production_class?: string;
  origin?: string;
  commercial_use?: string;
  redistribution?: string;
  entity: string;
  subject: string;
  role: string;
  detail: string;
  capability: string;
  selected: string | null;
  source: string;
  licence: string;
  attribution: string;
  rig: string;
  animation: string[];
  offers: Offer[];
  parameters: Record<string, number>;
  evidence: string[];
  shots: string[];
  material: string;
  period: string;
  alternatives: { name: string; id: string; quality: string }[];
};
type Proposal = {
  mapped_site?: string;
  world?: WorldPlan | null;
  simulations?: {
    scene: string;
    start: number;
    accuracy: "A" | "B";
    modules: string[];
    ocean?: {
      height: number;
      depth: number;
      wind: number;
      direction: number;
      current: number[];
    } | null;
    requirements: Record<
      string,
      {
        entities: string;
        parameters: string;
        geometry: string;
        interactions: string;
        cost: string;
        validation: string;
        limitation: string;
        dependencies: string;
      }
    >;
  }[];
  requirements?: Requirement[];
  environments?: {
    shot: string;
    elements: string;
    terrain: string;
    materials: string;
    weather: string;
  }[];
  resolution_ms?: number;
  complexity?: {
    framing?: {
      shot: string;
      entity: string;
      target: boolean;
      tier: string;
      actual: string;
      coverage: number | null;
      fov_long_deg: number;
      texture_px: number;
    }[];
    scene: string;
    triangles: number;
    estimated_mib: number;
    seconds: number | null;
    observations: number;
    changes: string[];
    review: string[];
    resolved: boolean;
  }[];
  board?: {
    objective: string;
    entities: { id: string; subject: string }[];
    beats: {
      id: string;
      purpose: string;
      duration: number;
      environment: string;
      lighting: string;
      subjects: string[];
      events: { action: string }[];
    }[];
  };
  project?: Project;
  checks: { subject: string; state: string; detail: string }[];
  stages: string[];
  native: boolean;
};
type Request = {
  world?: WorldRequest;
  mode: string;
  prompt: string;
  duration: number | null;
  style: string;
  quality: string;
  settings: {
    delivery?: string;
    profile: string;
    vertical: boolean;
    fps: number;
    samples: number;
    lod?: "auto" | "proxy" | "full";
  };
  overrides: string[];
};

async function generate(
  id: string,
  brief: Request,
  stage: (name: string) => void,
): Promise<Proposal> {
  const response = await fetch("/api/plan?stream=true&project_id=" + id, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(brief),
  });
  return stream<Proposal>(response, stage, "result");
}
async function stream<T>(
  response: Response,
  stage: (s: string) => void,
  field: string,
): Promise<T> {
  if (
    response.ok &&
    !response.headers.get("content-type")?.includes("application/x-ndjson")
  ) {
    throw Error(
      "This server is running an older planner. Restart CineForge from the updated repository.",
    );
  }
  if (!response.ok || !response.body) {
    const data = await response.json();
    throw Error(
      Array.isArray(data.detail)
        ? data.detail.map((d: { msg: string }) => d.msg).join(" ")
        : data.detail || "Could not plan this video.",
    );
  }
  const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
  let buffer = "";
  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    const lines = (buffer + value).split("\n");
    buffer = lines.pop() || "";
    for (const line of lines) {
      if (!line) continue;
      const event = JSON.parse(line);
      if (event.error) throw Error(event.error);
      if (event.stage) stage(event.stage);
      if (event[field]) return event[field];
    }
  }
  throw Error("Planning stopped before the storyboard arrived.");
}

const options: [string, string] = ["", "From prompt"];
const examples = [
  "A diver swims through a flooded limestone cave.",
  "A modern tower beside a bridge.",
  "A historical stone arcade.",
  "A DNA double helix.",
  "A research vessel sails across an ocean at sunset.",
  "A train with 3 cars travels through a mountain valley at sunrise.",
  "A planet orbits a star while a moon orbits the planet.",
  "An electric motor with an exploded view and labels.",
  "Three engineers enter a control room and review documents.",
];

export function Director({
  job,
  children,
}: {
  job?: Job;
  children: ReactNode;
}) {
  const current = useStore((s) => s.p);
  const [imported, review] = useState<Asset>();
  const draftKey = "cineforge-unresolved-" + current.id;
  async function acquire(item: Offer) {
    setBusy(true);
    setError("");
    try {
      const response = await fetch(
        "/api/acquisition/" + item.provider + "/" + item.key + "?approve=true",
        { method: "POST" },
      );
      review(await stream<Asset>(response, setStep, "asset"));
      set({ assets: await api("assets") });
    } catch (e) {
      setError(String(e));
    } finally {
      setBusy(false);
      setStep("");
    }
  }
  const [mode, setMode] = useState("offline");
  const [text, setText] = useState("");
  const [seconds, setSeconds] = useState("");
  const [profile, setProfile] = useState("");
  const [fps, setFps] = useState("");
  const [aspect, setAspect] = useState("");
  const [style, setStyle] = useState("");
  const [quality, setQuality] = useState("auto");
  const [siteJob, setSiteJob] = useState("");
  const [siteProfile, setSiteProfile] = useState("production");
  const [fetchSources, setFetchSources] = useState(false);
  const [force, setForce] = useState(false);
  const [preview, setPreview] = useState("fast");
  const [busy, setBusy] = useState(current.category === "Cinematic study");
  const [step, setStep] = useState("");
  const [result, setResult] = useState<Proposal>();
  const [world, setWorld] = useState<WorldRequest>();
  const [dirty, markDirty] = useState(false);
  const { list: references } = useReferences(!!world);
  const [error, setError] = useState("");
  const [submitted, submit] = useState("");
  const project = result?.project;
  const native = project && result?.native && !needsCycles(project);
  const rendering =
    job?.state === "running" ||
    job?.state === "queued" ||
    Boolean(submitted && submitted !== job?.id);
  const blocked = result?.checks.filter((c) => c.state !== "Ready") || [];
  useEffect(() => {
    const pending = sessionStorage.getItem(draftKey);
    if (pending) {
      const b = JSON.parse(pending);
      setText(b.text);
      setMode(b.mode);
      setSeconds(b.seconds);
      setStyle(b.style);
      setProfile(b.profile);
      setFps(b.fps);
      setAspect(b.aspect);
      setQuality(b.quality);
      setWorld(b.world);
      setBusy(false);
      return;
    }
    if (current.category !== "Cinematic study") return;
    let live = true;
    api<{ brief: Request; result: Proposal } | null>("plans/" + current.id)
      .then((doc) => {
        if (!live || !doc) return;
        const b = doc.brief;
        setText(b.prompt);
        setMode(b.mode);
        setSeconds(b.duration ? String(b.duration) : "");
        setStyle(b.overrides.includes("style") ? b.style : "");
        setFps(b.overrides.includes("fps") ? String(b.settings.fps) : "");
        setAspect(
          b.overrides.includes("vertical")
            ? b.settings.vertical
              ? "9:16"
              : "16:9"
            : "",
        );
        setProfile(b.overrides.includes("profile") ? b.settings.profile : "");
        setQuality(b.quality);
        setWorld(b.world ?? (doc.result.world ? {} : undefined));
        if (current.revision === 1)
          setResult({ ...doc.result, project: current });
        else
          setError(
            "This project was edited after planning. Use Export for your edits or generate a new storyboard from the original prompt.",
          );
      })
      .catch((e) => live && setError(String(e)))
      .finally(() => live && setBusy(false));
    return () => {
      live = false;
    };
  }, [current.id]);
  useEffect(() => {
    if (job?.id === submitted) submit("");
  }, [job?.id, submitted]);
  function clear() {
    setSiteJob("");
    markDirty(false);
    sessionStorage.removeItem(draftKey);
    review(undefined);
    setResult(undefined);
    setError("");
    setStep("");
  }
  function resetPrompt() {
    clear();
    setWorld(undefined);
    setMode("offline");
    setText("");
    setStyle("");
    setProfile("");
    setAspect("");
    setFps("");
    setSeconds("");
    setPreview("fast");
    setQuality("auto");
  }
  async function plan() {
    setBusy(true);
    if (!dirty) clear();
    else setError("");
    try {
      const overrides = [
        profile && "profile",
        fps && "fps",
        aspect && "vertical",
        style && "style",
      ].filter(Boolean);
      const next = await generate(
        current.id,
        {
          mode,
          world: mode === "offline" ? world : undefined,
          prompt: text,
          duration: mode === "offline" && seconds ? Number(seconds) : null,
          style: style || "Investigative",
          quality,
          overrides,
          settings: {
            delivery: quality === "production" ? "production" : "study",
            profile: profile || "1080p",
            vertical: aspect === "9:16",
            fps: Number(fps || 24),
            samples:
              quality === "production" ? 64 : quality === "cycles" ? 16 : 4,
            lod: quality === "production" ? "full" : "auto",
          },
        },
        setStep,
      );
      if (next.project) {
        await flush();
        const saved = await api<Project>("projects", next.project);
        if (state().p.id === current.id) loadProject(saved, state().page);
      } else {
        if (dirty && project) {
          setError(
            next.checks
              .filter((c) => c.state !== "Ready")
              .map((c) => c.subject + " · " + c.detail)
              .join("\n") || "Check the world settings before regenerating.",
          );
          return;
        }
        setResult(next);
        sessionStorage.setItem(
          draftKey,
          JSON.stringify({
            text,
            mode,
            seconds,
            style,
            profile,
            fps,
            aspect,
            quality,
            world,
          }),
        );
      }
    } catch (e) {
      setError(String(e));
    } finally {
      setBusy(false);
      setStep("");
    }
  }
  async function renderStills() {
    setBusy(true);
    setError("");
    try {
      const result = await api<{ id: string }>("locations/omdb", {
        project: current.id,
        profile: siteProfile,
        force,
        fetch: fetchSources,
      });
      setSiteJob(result.id);
      submit(result.id);
    } catch (e) {
      setError(String(e));
    } finally {
      setBusy(false);
    }
  }
  async function render(draft: boolean, sceneId?: string) {
    if (!project || dirty || rendering || !result) return;
    setBusy(true);
    setError("");
    try {
      const settings = draft
        ? {
            ...project.settings,
            profile: preview === "director" ? "720p" : "Preview",
            fps: preview === "smooth" || preview === "director" ? 24 : 12,
            ...previewDefaults(project),
            lod: world?.detail ?? (preview === "fast" ? "proxy" : "auto"),
            viewport:
              native &&
              preview !== "cycles" &&
              project.scenes.some((s) => s.cinematic),
          }
        : project.settings;
      const request = await api<{ id: string }>("jobs", {
        project: { ...project, settings },
        scene_id: sceneId,
        refresh: Boolean(sceneId),
      });
      submit(request.id);
    } catch (e) {
      setError(String(e));
    } finally {
      setBusy(false);
    }
  }
  let cursor = 0;
  function changeWorld(next?: WorldRequest) {
    setWorld(next);
    markDirty(!!result?.project);
    setError("");
  }
  return (
    <div className="writer director">
      <fieldset className="stack" disabled={busy} onChange={clear}>
        <div className="row">
          <Clapperboard size={19} />
          <b>Video prompt</b>
          <button className="filelink" onClick={resetPrompt}>
            New prompt
          </button>
          <div className="grow" />
          <Select
            label="Planning mode"
            value={mode}
            onChange={(value) => {
              setMode(value);
              setWorld(undefined);
            }}
            options={[
              ["offline", "Offline director"],
              ["provider", "Configured language model"],
              ["structured", "Advanced · Board JSON"],
            ]}
          />
        </div>
        <textarea
          className="script"
          aria-label="Cinematic prompt"
          value={text}
          onChange={(e) => {
            if (result?.mapped_site) clear();
            setText(e.target.value);
            // Stable entity IDs can refer to different subjects in a new brief.
            if (world?.edits) setWorld({ ...world, edits: undefined });
          }}
          placeholder={
            mode === "structured"
              ? "Paste a Board JSON document"
              : "Describe the action, setting and camera.\n\nScene 1: 0–5 seconds — A research vessel sails across the ocean at sunset.\nScene 2: 5–10 seconds — A yellow submarine descends underwater."
          }
        />
        <p>
          {mode === "offline"
            ? "Write a paragraph or use numbered scenes with time ranges. Supported directions are checked before rendering."
            : mode === "provider"
              ? "This sends the prompt to the provider you configured. Check its storyboard before rendering."
              : "The imported storyboard sets the timing and style."}
        </p>
        <div className="directorOptions">
          {mode === "offline" && (
            <Field label="Duration (s)">
              <input
                aria-label="Total seconds"
                type="number"
                min=".25"
                max="1800"
                step=".25"
                placeholder="From prompt"
                value={seconds}
                onChange={(e) => setSeconds(e.target.value)}
              />
            </Field>
          )}
          <Field label="Aspect ratio">
            <Select
              value={aspect}
              options={[options, "16:9", "9:16"]}
              onChange={setAspect}
            />
          </Field>
          <Field label="Resolution">
            <Select
              value={profile}
              options={[
                options,
                ...Object.entries(sizes)
                  .filter(([k]) => k !== "Preview")
                  .map(([k, v]): [string, string] => [k, v]),
              ]}
              onChange={setProfile}
            />
          </Field>
          <Field label="Frame rate">
            <Select
              value={fps}
              options={[options, "12", "24", "30"]}
              onChange={setFps}
            />
          </Field>
          {mode === "offline" && (
            <Field label="Visual style">
              <Select
                value={style}
                options={[
                  options,
                  "Investigative",
                  "Engineering",
                  "Geographical",
                  "Aviation",
                ]}
                onChange={setStyle}
              />
            </Field>
          )}
          <Field label="Production quality">
            <Select
              value={quality}
              options={[
                ["auto", "Cycles · 4 samples"],
                ["native", "Native · fast HD"],
                ["cycles", "Cycles · 16 samples"],
                ["production", "Photorealistic · reviewed assets · Cycles 64"],
              ]}
              onChange={setQuality}
            />
          </Field>
        </div>
        <p>
          {quality === "production"
            ? "Requires full-detail reviewed models and eligible staging. Final approval requires visual review."
            : "Illustrative study. Realism requests require a separate production check."}
        </p>
        {mode === "offline" && (
          <WorldSettings
            request={world}
            world={result?.world}
            references={references}
            change={changeWorld}
          />
        )}
        <button
          className="primary"
          disabled={busy || !text.trim()}
          onClick={plan}
        >
          Generate Storyboard <ArrowRight />
        </button>
      </fieldset>
      <section className="stack" aria-live="polite">
        {step && <p>{step}…</p>}
        {error && (
          <p className="requirement unresolved" role="alert">
            {error}
          </p>
        )}
        {!result && !busy && !error && (
          <div className="board examples">
            <small>STARTING POINTS</small>
            <b>Try a scene</b>
            {examples.map((example) => (
              <button
                className="secondary"
                key={example}
                onClick={() => {
                  resetPrompt();
                  setText(example);
                  clear();
                }}
              >
                {example}
                <ArrowRight />
              </button>
            ))}
            <p>
              Default output is a silent 1080p MP4 at 24 fps. Explicit controls
              override prompt settings. Storyboards are saved as new projects.
            </p>
          </div>
        )}
        {result && (
          <>
            <div className="board">
              <b>
                {project
                  ? "Ready for review"
                  : result.mapped_site
                    ? "Mapped location study"
                    : "Resolve before rendering"}
              </b>
              {blocked.map((c, i) => (
                <div className="requirement unresolved" key={i}>
                  <small>
                    {c.state} · {c.subject}
                  </small>
                  <p>{c.detail}</p>
                </div>
              ))}
              {result.mapped_site === "omdb" && mode === "offline" && (
                <fieldset className="stack" disabled={busy || rendering}>
                  <legend>DXB · C15 · 7.8B</legend>
                  <p>
                    Fixed illustrative shot · 5 seconds · 24 fps. This study
                    uses its own framing and render profile.
                  </p>
                  <Field label="Mapped render profile">
                    <Select
                      value={siteProfile}
                      onChange={setSiteProfile}
                      options={[
                        ["preview", "Preview · 960 × 540 · 16 samples"],
                        [
                          "production",
                          "Production · 1920 × 1080 · 128 samples",
                        ],
                        ["cinematic", "Cinematic · 3840 × 2160 · 256 samples"],
                      ]}
                    />
                  </Field>
                  <label>
                    <input
                      type="checkbox"
                      checked={fetchSources}
                      onChange={(event) =>
                        setFetchSources(event.target.checked)
                      }
                    />{" "}
                    Download missing OpenStreetMap data and Poly Haven maps
                  </label>
                  <label>
                    <input
                      type="checkbox"
                      checked={force}
                      onChange={(event) => setForce(event.target.checked)}
                    />{" "}
                    Force regeneration in a new cache
                  </label>
                  <button
                    className="primary"
                    type="button"
                    onClick={renderStills}
                  >
                    Generate three stills
                  </button>
                </fieldset>
              )}
              {blocked.some((c) => c.state === "Requires asset") && (
                <button className="secondary" onClick={() => page("Assets")}>
                  Open asset library
                </button>
              )}
              {project && (
                <>
                  <div className="mono">
                    {project.scenes.length}{" "}
                    {project.scenes.length === 1 ? "scene" : "scenes"} ·{" "}
                    {Number(
                      project.scenes
                        .reduce((s, b) => s + b.duration_seconds, 0)
                        .toFixed(3),
                    )}
                    s · {dimensions(project.settings)} · {project.settings.fps}{" "}
                    fps ·{" "}
                    {project.scenes.reduce(
                      (n, s) =>
                        n +
                        Math.round(s.duration_seconds * project.settings.fps),
                      0,
                    )}{" "}
                    frames
                  </div>
                  <p>
                    {project.style} ·{" "}
                    {project.settings.viewport
                      ? "Native CPU rasterization of Blender meshes. Simplified lighting and reflections."
                      : "Cycles CPU rendering can take hours at full resolution."}
                  </p>
                  <Field label="Preview quality">
                    <Select
                      value={preview}
                      onChange={setPreview}
                      options={[
                        [
                          "fast",
                          native
                            ? "Fast · 360p / 12 fps"
                            : "Cycles · 360p / 12 fps",
                        ],
                        ...(native
                          ? [
                              ["director", "Director · 720p / 24 fps"] as [
                                string,
                                string,
                              ],
                              ["smooth", "Smooth · 360p / 24 fps"] as [
                                string,
                                string,
                              ],
                              ["cycles", "Cycles · 360p / 12 fps"] as [
                                string,
                                string,
                              ],
                            ]
                          : []),
                      ]}
                    />
                  </Field>
                  {dirty && (
                    <p className="requirement unresolved">
                      World changes pending. Regenerate before rendering or
                      building assets.
                    </p>
                  )}
                  <ProductionCheck project={project} disabled={dirty || busy} />
                  <div className="renderActions">
                    <button
                      className="secondary"
                      onClick={() => render(true)}
                      disabled={dirty || busy || rendering}
                    >
                      <Play />
                      Generate Preview
                    </button>
                    <button
                      className="primary"
                      onClick={() => render(false)}
                      disabled={dirty || busy || rendering}
                    >
                      <Film />
                      Render Final Video
                    </button>
                  </div>
                </>
              )}
            </div>
            {((project && job?.kind !== "stills" && job?.kind !== "site") ||
              (result.mapped_site && !submitted && siteJob === job?.id)) &&
              children}
            {mode === "offline" && world && result.world && project && (
              <fieldset className="worldPanel" disabled={busy}>
                <WorldInspector
                  world={result.world}
                  project={project}
                  request={world}
                  references={references}
                  dirty={dirty}
                  set={changeWorld}
                  regenerate={plan}
                />
              </fieldset>
            )}
            {Boolean(result.requirements?.length) && (
              <div className="board manifest">
                <div className="row">
                  <b className="grow">Asset plan</b>
                  <small>{result.resolution_ms} ms · local search</small>
                </div>
                {result.requirements?.map((n) => (
                  <details key={n.entity} open={!n.selected}>
                    <summary>
                      <span>{n.subject}</span>
                      <small className={n.selected ? "ok" : "attention"}>
                        {n.selected
                          ? n.source === "CineForge"
                            ? "Procedural"
                            : "Library"
                          : "Missing"}{" "}
                        · {n.detail}
                      </small>
                    </summary>
                    <p>
                      {n.role} · {n.capability || "Unsupported"} ·{" "}
                      {n.selected || "Unresolved"}{" "}
                      {n.period && " · " + n.period}
                      <br />
                      {n.material} {n.rig && " · " + n.rig}
                    </p>
                    {n.selected && n.production_class && (
                      <p>
                        {productionLabels[n.production_class]} · {n.origin}
                        {n.commercial_use &&
                          " · Commercial use " + n.commercial_use}
                        {n.redistribution &&
                          " · Redistribution " + n.redistribution}
                      </p>
                    )}
                    {Object.keys(n.parameters).length > 0 && (
                      <p>
                        {Object.entries(n.parameters)
                          .map(([k, v]) => k + " " + v)
                          .join(" · ")}
                      </p>
                    )}
                    {n.animation.map((a, i) => (
                      <p key={i}>{a}</p>
                    ))}
                    {n.evidence.map((a, i) => (
                      <p key={i}>{a}</p>
                    ))}
                    {n.selected && (
                      <p>
                        {[n.source, n.licence, n.attribution]
                          .filter(Boolean)
                          .join(" · ")}
                      </p>
                    )}
                    {n.alternatives.map((a) => (
                      <p key={a.id}>
                        {a.name} · {a.quality}
                      </p>
                    ))}
                    {n.offers.map((o) => (
                      <div className="requirement" key={o.key}>
                        <a href={o.source} target="_blank" rel="noreferrer">
                          {o.subject} · {o.provider}
                        </a>
                        <p>
                          {o.licence} · {o.attribution} ·{" "}
                          {(o.bytes / 1e6).toFixed(1)} MB
                        </p>
                        {o.enabled ? (
                          <button
                            className="secondary"
                            disabled={busy}
                            onClick={() => acquire(o)}
                          >
                            Approve download
                          </button>
                        ) : (
                          <p>
                            Downloads disabled. Configure acquisition.json to
                            opt in.
                          </p>
                        )}
                      </div>
                    ))}
                    {!n.selected && (
                      <button
                        className="secondary"
                        onClick={() => show("Import asset")}
                      >
                        Import a replacement
                      </button>
                    )}
                  </details>
                ))}
                {imported && (
                  <>
                    <img
                      className="liveFrame"
                      alt={imported.name}
                      src={"/api/assets/" + imported.id + "?thumb=true"}
                    />
                    <AssetReview asset={imported} onSave={review} />
                    <p>Generate the storyboard again after review.</p>
                  </>
                )}
              </div>
            )}

            {result.board?.beats.map((b, i) => {
              const start = cursor;
              cursor += b.duration;
              const scene = project?.scenes[i];
              const budget = result.complexity?.[i];
              const simulation = result.simulations?.[i];
              const env = result.environments?.[i];
              return (
                <article className="board beat" key={b.id}>
                  <small>
                    Scene {i + 1} · {Number(start.toFixed(3))}–
                    {Number(cursor.toFixed(3))}s ·{" "}
                    {b.environment.replaceAll("_", " ")}
                  </small>
                  <b>{b.purpose}</b>
                  <p>
                    {b.subjects
                      .map(
                        (id) =>
                          result.board?.entities.find((e) => e.id === id)
                            ?.subject,
                      )
                      .join(" + ")}{" "}
                    ·{" "}
                    {Array.from(new Set(b.events.map((e) => e.action))).join(
                      ", ",
                    )}{" "}
                    · {b.lighting}
                  </p>
                  {scene && (
                    <div className="mono">
                      {scene.template === "route"
                        ? "Animated route"
                        : scene.shots.map((s) => s.camera.preset).join(" → ")}
                    </div>
                  )}
                  {env && (
                    <p>
                      {env.terrain} · {env.elements} · {env.weather}
                    </p>
                  )}
                  {simulation && simulation.modules.length > 0 && (
                    <details className="simulation">
                      <summary>
                        {simulation.accuracy === "A"
                          ? "A · Illustrative animation"
                          : "B · Physically informed simulation"}{" "}
                        · {simulation.modules.join(" + ")}
                      </summary>
                      <p>
                        World time {Number(simulation.start.toFixed(3))} s ·{" "}
                        {simulation.modules.length} modules
                      </p>
                      {simulation.ocean && (
                        <p>
                          Assumed sea state · {simulation.ocean.height} m wave
                          height · {simulation.ocean.depth} m depth ·{" "}
                          {simulation.ocean.wind} m/s wind ·{" "}
                          {simulation.ocean.direction}° direction · current (
                          {simulation.ocean.current.join(", ")}) m/s
                        </p>
                      )}
                      {Object.entries(simulation.requirements).map(
                        ([key, module]) => (
                          <section key={key}>
                            <b>
                              {module.entities} · {module.interactions}
                            </b>
                            <p>
                              {module.parameters} · {module.geometry} ·{" "}
                              {module.validation}
                            </p>
                            <small>
                              {module.dependencies} · {module.cost}
                            </small>
                            <p>{module.limitation}</p>
                          </section>
                        ),
                      )}
                    </details>
                  )}
                  {budget && (
                    <>
                      <small>
                        {budget.resolved ? "Assets resolved" : "Missing assets"}{" "}
                        · estimated {budget.triangles.toLocaleString()}{" "}
                        triangles · {budget.estimated_mib} MiB
                      </small>
                      <p>
                        {budget.seconds !== null
                          ? "Estimated " +
                            budget.seconds +
                            "s using " +
                            budget.observations +
                            " local runs"
                          : "Timing available after a comparable render"}
                      </p>
                      {budget.framing?.length ? (
                        <details>
                          <summary>Lens and detail estimates</summary>
                          {budget.framing.map((f) => (
                            <p key={f.shot + "/" + f.entity}>
                              {f.shot} · {f.entity} · {f.fov_long_deg}° field of
                              view ·{" "}
                              {f.coverage == null
                                ? "check framing"
                                : Math.round(f.coverage * 100) +
                                  "% estimated span"}{" "}
                              · {f.actual} / {f.tier} needed · {f.texture_px}px
                              map guide
                            </p>
                          ))}
                        </details>
                      ) : null}
                      {[...budget.changes, ...budget.review].map((v, j) => (
                        <p key={j}>{v}</p>
                      ))}
                    </>
                  )}
                  {scene && (
                    <button
                      className="secondary"
                      disabled={dirty || busy || rendering}
                      onClick={() => render(true, b.id)}
                    >
                      Regenerate scene {i + 1} preview
                    </button>
                  )}
                </article>
              );
            })}
            <details className="board">
              <summary>Planning log and assets</summary>
              <p>{result.stages.join(" → ")}</p>
              {result.checks
                .filter((c) => c.state === "Ready")
                .map((c, i) => (
                  <div className="requirement" key={i}>
                    <small>{c.subject}</small>
                    <p>{c.detail}</p>
                  </div>
                ))}
            </details>
            <div className="row flex-wrap">
              {project && (
                <button className="secondary" onClick={() => page("Review")}>
                  Open in Review
                </button>
              )}
              {result.board && (
                <button
                  className="secondary"
                  onClick={() => {
                    setText(JSON.stringify(result.board, null, 2));
                    setWorld(undefined);
                    setMode("structured");
                    clear();
                  }}
                >
                  <FileJson />
                  Edit storyboard JSON
                </button>
              )}
            </div>
          </>
        )}
      </section>
    </div>
  );
}
