import { useEffect, useRef, useState, type ReactNode } from "react";
import {
  ArrowUp,
  Clapperboard,
  ChevronDown,
  Download,
  Film,
  History,
  LoaderCircle,
  LogOut,
  MessageSquare,
  Monitor,
  Moon,
  Plus,
  Sun,
  X,
} from "lucide-react";
import { api, useStore } from "./model";
import "./chat.css";

type Library = {
  threads: { thread: string; title: string }[];
  worlds: { id: string; name: string }[];
  models: Record<string, string>;
};
type Turn = {
  thread: string;
  revision: number;
  id: string;
  state: string;
  detail: string;
  progress: number;
  prompt: string;
  response: {
    model: string;
    label: string;
    world: string;
    frames: number;
    fps: number;
    size: number[];
    camera?: string;
    time?: string;
    fleet?: Record<string, number>;
    warnings?: string[];
  };
};
const activeKey = "lensborne.thread";
const busy = (state: string) => ["queued", "running"].includes(state);
const examples = [
  "Create a 10-second cinematic aerial shot of Dubai International Airport with realistic morning lighting, multiple Emirates and FlyDubai aircraft, moving ground vehicles and smooth descending camera movement.",
  "A planet orbits a star for 3 seconds.",
  "A submarine descends underwater for 5 seconds.",
];

export function Session({ children }: { children: ReactNode }) {
  const [signed, login] = useState<boolean>(),
    [error, fail] = useState("");
  useEffect(() => {
    api("session")
      .then((s) => login(s.authenticated))
      .catch((e) => {
        fail(e.message);
        login(false);
      });
    function expired() {
      fail("Your session expired. Sign in to continue.");
      login(false);
    }
    window.addEventListener("lensborne-expired", expired);
    return () => window.removeEventListener("lensborne-expired", expired);
  }, []);
  if (signed === undefined)
    return <div className="loading">Opening Studio…</div>;
  if (signed) return <>{children}</>;
  return (
    <div className="lbLogin">
      <form
        onSubmit={async (e) => {
          e.preventDefault();
          const password = new FormData(e.currentTarget).get("password");
          try {
            login((await api("session", { password })).authenticated);
          } catch (e) {
            fail((e as Error).message);
          }
        }}
      >
        <img src="/forge.svg" width={40} />
        <h1>Lensborne Studio</h1>
        <label>
          Studio password
          <input
            name="password"
            type="password"
            autoFocus
            required
            autoComplete="current-password"
          />
        </label>
        {error && <p role="alert">{error}</p>}
        <button className="primary">Sign in</button>
      </form>
    </div>
  );
}

function Theme() {
  const [mode, change] = useState(
    localStorage.getItem("lensborne.theme") || "system",
  );
  useEffect(() => {
    const media = matchMedia("(prefers-color-scheme: light)");
    function apply() {
      document.documentElement.dataset.lbTheme =
        mode === "system" ? (media.matches ? "light" : "dark") : mode;
    }
    apply();
    media.addEventListener("change", apply);
    return () => media.removeEventListener("change", apply);
  }, [mode]);
  const Icon = mode === "system" ? Monitor : mode === "dark" ? Moon : Sun;
  return (
    <label className="lbTheme">
      <Icon size={15} />
      <select
        aria-label="Chat theme"
        value={mode}
        onChange={(e) => {
          change(e.target.value);
          localStorage.setItem("lensborne.theme", e.target.value);
        }}
      >
        <option value="system">System</option>
        <option value="dark">Dark</option>
        <option value="light">Light</option>
      </select>
    </label>
  );
}

function Take({ turn, refresh }: { turn: Turn; refresh: () => Promise<void> }) {
  const current = useStore((s) => s.jobs.find((j) => j.id === turn.id));
  const j = current ?? turn;
  const [error, fail] = useState("");
  const r = turn.response;
  const world = turn.id.startsWith("world_");
  const base = "/api/worlds/result/" + turn.id;
  const url = world ? base + "/media" : "/api/output/" + turn.id + ".mp4";
  async function action(kind: "retry" | "cancel") {
    try {
      await api("jobs/" + turn.id + "/" + kind, {});
      await refresh();
    } catch (e) {
      fail((e as Error).message);
    }
  }
  return (
    <article className="lbTake">
      <div className="lbPrompt">{turn.prompt}</div>
      <div className="lbBy">
        <img src="/forge.svg" width={22} />
        {r.label}
        <span>Take {String(turn.revision).padStart(2, "0")}</span>
      </div>
      <div className="lbResult">
        <div className="lbMeta">
          <strong>{r.world}</strong>
          <span>
            {r.frames / r.fps}s · {r.size.join(" × ")} · {r.fps} fps
          </span>
        </div>
        {j.state === "complete" ? (
          <video
            key={turn.id}
            controls
            preload="metadata"
            playsInline
            src={url}
            aria-label={"Video preview " + turn.revision}
            onError={() =>
              fail(
                "Video unavailable. Check the job log and local output folder.",
              )
            }
          />
        ) : busy(j.state) ? (
          <div className="lbProgress">
            {current?.has_frame && (
              <img
                alt="Current Blender frame"
                src={"/api/jobs/" + j.id + "/frame?v=" + j.progress}
              />
            )}
            <div>
              <LoaderCircle size={15} className="lbSpin" />
              {j.detail}{" "}
              <button onClick={() => action("cancel")}>Cancel</button>
            </div>
            <progress value={j.progress} max={100} />
          </div>
        ) : (
          <div className="lbError">
            {j.state} · {j.detail}{" "}
            <button onClick={() => action("retry")}>Resume</button>
          </div>
        )}
        <div className="lbMeta">
          <span>Illustrative preview</span>
          {j.state === "complete" && (
            <>
              {world && <a href={base + "/scene"}>Blender scene</a>}
              <a href={url} download={turn.id + ".mp4"}>
                <Download size={14} /> MP4
              </a>
            </>
          )}
        </div>
      </div>
      {error && <p role="alert">{error}</p>}
      <details>
        <summary>
          Scene plan · {r.frames} frames {r.camera && " · " + r.camera}
        </summary>
        {r.fleet && (
          <p>
            Emirates {r.fleet.EK || 0} · FlyDubai {r.fleet.FZ || 0} ·{" "}
            {Object.values(r.fleet).reduce((a, b) => a + b, 0)} aircraft total
          </p>
        )}
        <pre>{JSON.stringify(r, null, 2)}</pre>
        <a
          href={"/api/jobs/" + turn.id + "/log"}
          target="_blank"
          rel="noreferrer"
        >
          Job log
        </a>
      </details>
    </article>
  );
}

export function Chat() {
  const [library, index] = useState<Library>({
    threads: [],
    worlds: [],
    models: {},
  });
  const [turns, load] = useState<Turn[]>([]),
    [world, choose] = useState(""),
    [model, select] = useState("director");
  const [text, write] = useState(""),
    [error, fail] = useState(""),
    [working, work] = useState(false),
    [show, toggle] = useState(false);
  const [secure, lock] = useState(false);
  const bottom = useRef<HTMLDivElement>(null),
    generation = useRef(0),
    input = useRef<HTMLTextAreaElement>(null);
  const last = turns.at(-1);
  async function open(key?: string) {
    const id = ++generation.current;
    work(true);
    fail("");
    try {
      const data: Turn[] = key ? await api("chat/" + key) : [];
      if (id !== generation.current) return;
      load(data);
      choose("");
      select(data.at(-1)?.response.model || "director");
      write("");
      toggle(false);
      if (key) localStorage.setItem(activeKey, key);
      else localStorage.removeItem(activeKey);
    } catch (e) {
      fail((e as Error).message);
    } finally {
      if (id === generation.current) work(false);
    }
  }
  useEffect(() => {
    work(true);
    api("session")
      .then((s) => lock(s.enabled))
      .catch((e) => fail(e.message));
    api<Library>("chat")
      .then((l) => {
        index(l);
        open(
          l.threads.find((t) => t.thread === localStorage.getItem(activeKey))
            ?.thread,
        );
      })
      .catch((e) => {
        fail(e.message);
        work(false);
      });
    return () => {
      generation.current++;
    };
  }, []);
  useEffect(() => {
    bottom.current?.scrollIntoView({ block: "end" });
  }, [last?.id]);
  async function submit() {
    if (!text.trim() || working || [...text].length > 100000) return;
    work(true);
    fail("");
    try {
      const data = await api("chat", {
        model,
        prompt: text,
        world_id: world || null,
        thread: last?.thread,
        revision: last?.revision || 0,
      });
      localStorage.setItem(activeKey, data.thread);
      const [history, lib] = await Promise.all([
        api("chat/" + data.thread),
        api("chat"),
      ]);
      load(history);
      index(lib);
      write("");
    } catch (e) {
      fail((e as Error).message);
    } finally {
      work(false);
    }
  }
  return (
    <div className={"lbChat" + (show ? " lbShow" : "")}>
      <div className="lbSide">
        <div className="lbRow">
          <strong>Conversations</strong>
          <button
            className="lbMobile"
            aria-label="Close conversations"
            onClick={() => toggle(false)}
          >
            <X />
          </button>
        </div>
        <button className="lbNew" disabled={working} onClick={() => open()}>
          <Plus size={16} />
          New conversation
        </button>
        <div className="lbThreads">
          {library.threads.map((t) => (
            <button
              disabled={working}
              key={t.thread}
              title={t.title}
              aria-current={last?.thread === t.thread}
              onClick={() => open(t.thread)}
            >
              <MessageSquare size={14} />
              <span>{t.title}</span>
            </button>
          ))}
        </div>
        <div className="lbRow">
          <Theme />
          {secure && (
            <button
              onClick={async () => {
                await fetch("/api/session", { method: "DELETE" });
                location.reload();
              }}
            >
              <LogOut size={14} />
              Sign out
            </button>
          )}
        </div>
      </div>
      <div className="lbMain">
        <div className="lbBar">
          <button
            className="lbMobile"
            aria-label="Show conversations"
            onClick={() => toggle(true)}
          >
            <History size={18} />
          </button>
          <Clapperboard size={17} />
          Lensborne Director
          <span>{last ? "Take " + last.revision : "New scene"}</span>
          <button
            onClick={() =>
              api<Library>("chat")
                .then(index)
                .catch((e) => fail(e.message))
            }
            title="Refresh registered worlds"
          >
            <Film size={15} />
            {library.worlds.length}{" "}
            {library.worlds.length === 1 ? "world" : "worlds"}
          </button>
        </div>
        <div className="lbFeed">
          <div className="lbContent">
            {!last ? (
              <div className="lbIntro">
                <img src="/forge.svg" width="46" />
                <h1>What’s the opening shot?</h1>
                <p>
                  Describe the subject, lighting and camera movement. Studio
                  will plan and render a preview locally in Blender.
                </p>
                <div>
                  {examples.map((t, i) => (
                    <button
                      key={t}
                      onClick={() => {
                        write(t);
                        input.current?.focus();
                      }}
                    >
                      <Film size={16} />
                      {
                        [
                          "Dubai aerial",
                          "Planetary orbit",
                          "Underwater descent",
                        ][i]
                      }
                    </button>
                  ))}
                </div>
              </div>
            ) : (
              turns.map((t) => (
                <Take key={t.id} turn={t} refresh={() => open(t.thread)} />
              ))
            )}
            <div ref={bottom} />
          </div>
        </div>
        <form
          className="lbComposer"
          onSubmit={(e) => {
            e.preventDefault();
            submit();
          }}
        >
          {error && <p role="alert">{error}</p>}
          {model.startsWith("provider:") && (
            <p>Sending this prompt to your configured model endpoint.</p>
          )}
          <div className="lbBox">
            <textarea
              value={text}
              ref={input}
              aria-label="Message Lensborne Director"
              onChange={(e) => write(e.target.value)}
              disabled={working}
              placeholder={
                last ? "Describe a change to this shot…" : "Describe a scene…"
              }
              onKeyDown={(e) => {
                if (
                  e.key === "Enter" &&
                  !e.shiftKey &&
                  !e.nativeEvent.isComposing
                ) {
                  e.preventDefault();
                  submit();
                }
              }}
            />
            <div className="lbTools">
              <label>
                <select
                  aria-label="Director model"
                  value={model}
                  disabled={working}
                  onChange={(e) => select(e.target.value)}
                >
                  {!library.models[model] && (
                    <option value={model} disabled>
                      Model unavailable
                    </option>
                  )}
                  {Object.entries(library.models).map(([k, v]) => (
                    <option key={k} value={k}>
                      {v}
                    </option>
                  ))}
                </select>
                <ChevronDown size={14} />
              </label>
              {!last && (
                <label>
                  <select
                    value={world}
                    aria-label="Select world"
                    disabled={working}
                    onChange={(e) => choose(e.target.value)}
                  >
                    <option value="">Auto world</option>
                    {library.worlds.map((w) => (
                      <option key={w.id} value={w.id}>
                        {w.name}
                      </option>
                    ))}
                  </select>
                  <ChevronDown size={14} />
                </label>
              )}
              <small>{[...text].length.toLocaleString()} / 100,000</small>
              <button
                className="lbGo"
                disabled={
                  working ||
                  !library.models[model] ||
                  !text.trim() ||
                  [...text].length > 100000
                }
                aria-label="Send and render"
              >
                {working ? (
                  <LoaderCircle size={18} className="lbSpin" />
                ) : (
                  <ArrowUp size={19} />
                )}
              </button>
            </div>
          </div>
          <small>
            Preview only · DXB defaults to 384 × 216 at 12 fps · Shift + Enter
            for a new line
          </small>
        </form>
      </div>
    </div>
  );
}
