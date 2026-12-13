import { useEffect, useState, type ReactNode } from "react";
import { ArrowRight, Clapperboard, FileJson, Play, Film } from "lucide-react";
import {
  api,
  flush,
  loadProject,
  page,
  sizes,
  useStore,
  state,
  dimensions,
  type Job,
  type Project,
} from "./model";
import { Select, Field } from "./ui";

type Proposal = {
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
  mode: string;
  prompt: string;
  duration: number | null;
  style: string;
  quality: string;
  settings: {
    profile: string;
    vertical: boolean;
    fps: number;
    samples: number;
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
      if (event.result) return event.result;
    }
  }
  throw Error("Planning stopped before the storyboard arrived.");
}

const options: [string, string] = ["", "From prompt"];
const examples = [
  "A research vessel sails across an ocean at sunset.",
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
  const [mode, setMode] = useState("offline");
  const [text, setText] = useState("");
  const [seconds, setSeconds] = useState("");
  const [profile, setProfile] = useState("");
  const [fps, setFps] = useState("");
  const [aspect, setAspect] = useState("");
  const [style, setStyle] = useState("");
  const [quality, setQuality] = useState("auto");
  const [preview, setPreview] = useState("fast");
  const [busy, setBusy] = useState(current.category === "Cinematic study");
  const [step, setStep] = useState("");
  const [result, setResult] = useState<Proposal>();
  const [error, setError] = useState("");
  const [submitted, submit] = useState("");
  const project = result?.project;
  const rendering =
    job?.state === "running" ||
    job?.state === "queued" ||
    Boolean(submitted && submitted !== job?.id);
  const blocked = result?.checks.filter((c) => c.state !== "Ready") || [];
  useEffect(() => {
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
    setResult(undefined);
    setError("");
    setStep("");
  }
  function resetPrompt() {
    clear();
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
    clear();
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
          prompt: text,
          duration: mode === "offline" && seconds ? Number(seconds) : null,
          style: style || "Investigative",
          quality,
          overrides,
          settings: {
            profile: profile || "1080p",
            vertical: aspect === "9:16",
            fps: Number(fps || 24),
            samples: quality === "cycles" ? 16 : 4,
          },
        },
        setStep,
      );
      if (next.project) {
        await flush();
        const saved = await api<Project>("projects", next.project);
        if (state().p.id === current.id) loadProject(saved, state().page);
      } else setResult(next);
    } catch (e) {
      setError(String(e));
    } finally {
      setBusy(false);
      setStep("");
    }
  }
  async function render(draft: boolean) {
    if (!project || rendering || !result) return;
    setBusy(true);
    setError("");
    try {
      const settings = draft
        ? {
            ...project.settings,
            profile: "Preview",
            fps: preview === "smooth" ? 24 : 12,
            samples: 2,
            lod: preview === "fast" ? "proxy" : "auto",
            viewport:
              result.native &&
              preview !== "cycles" &&
              project.scenes.some((s) => s.cinematic),
          }
        : project.settings;
      const request = await api<{ id: string }>("jobs", {
        project: { ...project, settings },
      });
      submit(request.id);
    } catch (e) {
      setError(String(e));
    } finally {
      setBusy(false);
    }
  }
  let cursor = 0;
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
            onChange={setMode}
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
          onChange={(e) => setText(e.target.value)}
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
              ]}
              onChange={setQuality}
            />
          </Field>
        </div>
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
              <b>{project ? "Ready for review" : "Resolve before rendering"}</b>
              {blocked.map((c, i) => (
                <div className="requirement unresolved" key={i}>
                  <small>
                    {c.state} · {c.subject}
                  </small>
                  <p>{c.detail}</p>
                </div>
              ))}
              {blocked.some((c) => c.state === "Requires asset") && (
                <button className="secondary" onClick={() => page("Assets")}>
                  Open asset library
                </button>
              )}
              {project && (
                <>
                  <div className="mono">
                    {project.scenes.length} scenes ·{" "}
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
                          result.native
                            ? "Fast · 360p / 12 fps"
                            : "Cycles · 360p / 12 fps",
                        ],
                        ...(result.native
                          ? [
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
                  <div className="renderActions">
                    <button
                      className="secondary"
                      onClick={() => render(true)}
                      disabled={busy || rendering}
                    >
                      <Play />
                      Generate Preview
                    </button>
                    <button
                      className="primary"
                      onClick={() => render(false)}
                      disabled={busy || rendering}
                    >
                      <Film />
                      Render Final Video
                    </button>
                  </div>
                </>
              )}
            </div>
            {project && children}
            {result.board?.beats.map((b, i) => {
              const start = cursor;
              cursor += b.duration;
              const scene = project?.scenes[i];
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
