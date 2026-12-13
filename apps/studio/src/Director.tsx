import { useState } from "react";
import { ArrowRight, Clapperboard, FileJson, Play } from "lucide-react";
import {
  api,
  flush,
  loadProject,
  page,
  sizes,
  useStore,
  type Project,
} from "./model";
import { Select, Field } from "./ui";

type Proposal = {
  board?: {
    objective: string;
    beats: {
      id: string;
      purpose: string;
      duration: number;
      environment: string;
    }[];
  };
  project?: Project;
  checks: { subject: string; state: string; detail: string }[];
};

export function Director() {
  const current = useStore((s) => s.p);
  const [mode, setMode] = useState("offline");
  const [text, setText] = useState("");
  const [seconds, setSeconds] = useState("");
  const [profile, setProfile] = useState("Preview");
  const [fps, setFps] = useState("12");
  const [aspect, setAspect] = useState("16:9");
  const [style, setStyle] = useState("Investigative");
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState<Proposal>();
  const [error, setError] = useState("");
  const project = result?.project;
  function clear() {
    setResult(undefined);
    setError("");
  }
  async function plan() {
    setBusy(true);
    clear();
    try {
      const samples: Record<string, number> = {
        Preview: 2,
        "720p": 8,
        "1080p": 32,
        "1440p": 48,
        "4K": 64,
      };
      setResult(
        await api<Proposal>("plan?project_id=" + current.id, {
          mode,
          prompt: text,
          duration: mode === "offline" && seconds ? Number(seconds) : null,
          style,
          settings: {
            profile,
            vertical: aspect === "9:16",
            fps: Number(fps),
            samples: samples[profile],
          },
        }),
      );
    } catch (e) {
      setError(String(e));
    } finally {
      setBusy(false);
    }
  }
  async function open(preview: boolean) {
    if (!project) return;
    setBusy(true);
    try {
      await flush();
      const saved = await api<Project>("projects", project);
      loadProject(saved);
      page("Review");
      if (preview) {
        await api("jobs", {
          project: {
            ...saved,
            settings: {
              ...saved.settings,
              profile: "Preview",
              fps: 12,
              samples: 2,
            },
          },
        });
        page("Renders");
      }
    } catch (e) {
      setError(String(e));
    } finally {
      setBusy(false);
    }
  }
  return (
    <div className="writer director">
      <fieldset className="stack" disabled={busy} onChange={clear}>
        <div className="row">
          <Clapperboard size={18} />
          <b>Plan a sequence</b>
        </div>
        <Select
          label="Planning mode"
          value={mode}
          onChange={setMode}
          options={[
            ["offline", "Offline screenplay"],
            ["structured", "Storyboard JSON"],
            ["provider", "Configured language model"],
          ]}
        />
        <textarea
          aria-label="Cinematic prompt"
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder={
            mode === "structured"
              ? "Paste a Board JSON document"
              : "A research vessel sails at sunrise.\nAn underwater ROV surveys the seabed."
          }
        />
        <p>
          {mode === "structured"
            ? "Edit the subjects, events and cameras here. The board defines style and timing."
            : mode === "provider"
              ? "Planning sends this prompt to your configured endpoint. Review its JSON before rendering."
              : "Use one scene per line and # for chapter headings. Include seconds per line or split the total duration evenly."}
        </p>
        <div className="directorOptions">
          {mode === "offline" && (
            <Field label="Total seconds">
              <input
                aria-label="Total seconds"
                type="number"
                min="0.25"
                max="1800"
                placeholder="From prompt"
                value={seconds}
                onChange={(e) => setSeconds(e.target.value)}
              />
            </Field>
          )}
          {mode === "offline" && (
            <Field label="Visual style">
              <Select
                value={style}
                options={[
                  "Investigative",
                  "Engineering",
                  "Geographical",
                  "Aviation",
                ]}
                onChange={setStyle}
              />
            </Field>
          )}
          <Field label="Resolution">
            <Select
              value={profile}
              options={Object.entries(sizes).map(([k, v]): [string, string] => [
                k,
                v,
              ])}
              onChange={setProfile}
            />
          </Field>
          <Field label="Aspect ratio">
            <Select
              value={aspect}
              options={["16:9", "9:16"]}
              onChange={setAspect}
            />
          </Field>
          <Field label="Frame rate">
            <Select
              value={fps}
              options={["12", "24", "30"]}
              onChange={setFps}
            />
          </Field>
        </div>
        <button
          className="primary"
          disabled={busy || !text.trim()}
          onClick={plan}
        >
          {busy ? "Working…" : "Plan sequence"}
          <ArrowRight />
        </button>
      </fieldset>
      <section aria-live="polite" className="stack">
        {error && <p role="alert">{error}</p>}
        {!result && !error && (
          <div className="board">
            <b>Start with a subject</b>
            <p>
              Choose a prompt or write a sequence. Check the storyboard before
              creating a project.
            </p>
            {[
              "A planet orbits a star while a moon orbits the planet.",
              "An electric motor with an exploded view and labels.",
              "Three engineers enter a control room and review documents.",
            ].map((example) => (
              <button
                disabled={busy}
                className="secondary"
                key={example}
                onClick={() => {
                  setMode("offline");
                  setText(example);
                  clear();
                }}
              >
                {example}
              </button>
            ))}
          </div>
        )}
        {result && (
          <>
            <div className="board">
              <b>{project ? "Ready for review" : "Resolve before rendering"}</b>
              {result.checks.map((c, i) => (
                <div
                  key={i}
                  className={
                    c.state === "Ready"
                      ? "requirement"
                      : "requirement unresolved"
                  }
                >
                  <small>
                    {c.state} · {c.subject}
                  </small>
                  <p>{c.detail}</p>
                </div>
              ))}
              {result.checks.some((c) => c.state === "Requires asset") && (
                <button className="secondary" onClick={() => page("Assets")}>
                  Open asset library
                </button>
              )}
              {result.board && (
                <button
                  className="secondary"
                  disabled={busy}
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
            {project?.scenes.map((s, i) => (
              <article className="board" key={s.scene_id}>
                <small>
                  {s.chapter || "Scene " + (i + 1)} · {s.duration_seconds}s ·{" "}
                  {s.direction?.visual}
                </small>
                <b>{s.title}</b>
                <p>
                  {s.template === "route"
                    ? "Animated route"
                    : s.environment.preset + " · " + s.direction?.action}
                </p>
                {s.shots.map((shot) => (
                  <span className="mono" key={shot.start}>
                    {shot.start.toFixed(2)}s / {shot.camera.preset}
                  </span>
                ))}
              </article>
            ))}
            {project && (
              <div className="row flex-wrap">
                <button
                  className="secondary"
                  disabled={busy}
                  onClick={() => open(false)}
                >
                  Open in Review
                </button>
                <button
                  className="primary"
                  disabled={busy}
                  onClick={() => open(true)}
                >
                  <Play />
                  Create and preview
                </button>
              </div>
            )}
          </>
        )}
      </section>
    </div>
  );
}
