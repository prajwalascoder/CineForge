import { useEffect } from "react";
import { createRoot } from "react-dom/client";
import {
  Video,
  ClipboardCheck,
  Clapperboard,
  ScrollText,
  Boxes,
  Layers,
  Settings,
  ChevronDown,
  ArrowUpFromLine,
  Undo2,
  Redo2,
  CloudCheck,
  LoaderCircle,
  TriangleAlert,
  X,
} from "lucide-react";
import "@fontsource-variable/inter";
import "@fontsource/ibm-plex-mono/400.css";
import {
  useStore,
  set,
  state,
  api,
  loadProject,
  undo,
  show,
  page,
  notify,
  flush,
  split,
  duplicate,
  play,
  seek,
  dimensions,
  type Job,
} from "./model";
import { Scenes, Inspector } from "./Panels";
import { Monitor, useClock } from "./Monitor";
import { Timeline } from "./Timeline";
import { Icon } from "./ui";
import { Dialog, Workspace } from "./Workspace";
import "./style.css";
import { LibraryStudio } from "./LibraryStudio";
import { Chat, Session } from "./Chat";
import { Globe2, MessageSquare } from "lucide-react";

function Header() {
  const { p, history, future, page: active, jobs } = useStore();
  const rendering = jobs.find((j) => ["running", "queued"].includes(j.state));
  return (
    <header>
      <div className="brand">
        <img src="/forge.svg" alt="" />
        <div>
          CineForge<span> Studio</span>
        </div>
      </div>
      <i className="line hideSmall" />
      {active !== "Worlds" && active !== "Chat" && (
        <button className="project" onClick={() => show("Project")}>
          <span>{p.name}</span>
          <ChevronDown size={14} />
        </button>
      )}
      <nav>
        {[
          "Generate",
          "Editor",
          "Script",
          "Assets",
          "Renders",
          "Review",
          "Worlds",
          "Chat",
        ].map((s, i) => {
          const Tab = [
            Video,
            Clapperboard,
            ScrollText,
            Boxes,
            Layers,
            ClipboardCheck,
            Globe2,
            MessageSquare,
          ][i];
          return (
            <button
              title={s}
              aria-label={s}
              key={s}
              className={active === s ? "here" : ""}
              onClick={() => page(s)}
            >
              <Tab />
              <span>{s}</span>
              {s === "Renders" && rendering && <em />}
            </button>
          );
        })}
      </nav>
      {active !== "Worlds" && active !== "Chat" && (
        <div className="actions">
          <Icon label="Undo" disabled={!history.length} onClick={() => undo()}>
            <Undo2 />
          </Icon>
          <Icon
            label="Redo"
            disabled={!future.length}
            onClick={() => undo(true)}
          >
            <Redo2 />
          </Icon>
          <i className="line" />
          <Icon label="Settings" onClick={() => show("Settings")}>
            <Settings />
          </Icon>
          {active !== "Generate" && (
            <button className="primary export" onClick={() => show("Export")}>
              <ArrowUpFromLine />
              Export
            </button>
          )}
        </div>
      )}
    </header>
  );
}
function App() {
  const { p, page: active, modal, notice, status } = useStore();
  useClock();
  useEffect(() => {
    async function init() {
      const [list, assets] = await Promise.all([
        api("projects"),
        api("assets"),
      ]);
      set({ assets });
      loadProject(await api("projects/" + list[0].id), "Generate");
    }
    init().catch(notify);
    const events = new EventSource("/api/events");
    events.onmessage = (e) => {
      const jobs: Job[] = JSON.parse(e.data);
      const previous = state().jobs;
      set({ jobs });
      if (
        jobs.some(
          (j) =>
            j.kind === "model" &&
            j.state === "complete" &&
            !previous.some(
              (old) => old.id === j.id && old.state === "complete",
            ),
        )
      ) {
        api("assets")
          .then((assets) => set({ assets }))
          .catch(notify);
      }
    };
    const key = (e: KeyboardEvent) => {
      const { p, t, modal, page: tab } = state();
      if (e.key === "Escape") {
        show("");
        return;
      }
      if (
        !p ||
        modal ||
        ["INPUT", "SELECT", "TEXTAREA"].includes(
          (e.target as HTMLElement)?.tagName,
        )
      )
        return;
      if (tab === "Worlds" || tab === "Chat") return;
      if (e.ctrlKey || e.metaKey) {
        if (e.key === "z") {
          e.preventDefault();
          undo(e.shiftKey);
        }
        if (e.key === "s") {
          e.preventDefault();
          flush().catch(notify);
        }
        if (e.key === "d" && tab === "Editor") {
          e.preventDefault();
          duplicate();
        }
        return;
      }
      if (tab !== "Editor") return;
      if (e.code === "Space") {
        e.preventDefault();
        play();
      }
      if (e.key === "ArrowLeft") seek(t - 1 / p.settings.fps);
      if (e.key === "ArrowRight") seek(t + 1 / p.settings.fps);
      if (e.key === "s") split();
      if (e.key === "Delete" && p.scenes.length > 1) show("Delete scene");
    };
    function leave(e: BeforeUnloadEvent) {
      if (state().status !== "Saved") e.preventDefault();
    }
    window.addEventListener("keydown", key);
    window.addEventListener("beforeunload", leave);
    return () => {
      events.close();
      window.removeEventListener("keydown", key);
      window.removeEventListener("beforeunload", leave);
    };
  }, []);
  if (!p)
    return (
      <div className="loading">
        <img src="/forge.svg" width={42} />
        {notice || "Opening CineForge Studio…"}
      </div>
    );
  return (
    <>
      <Header />
      {active === "Chat" ? (
        <Chat />
      ) : active === "Worlds" ? (
        <LibraryStudio />
      ) : active === "Editor" ? (
        <>
          <main className="editor">
            <Scenes />
            <Monitor />
            <Inspector />
          </main>
          <Timeline />
        </>
      ) : (
        <Workspace />
      )}
      {active !== "Worlds" && active !== "Chat" && (
        <footer>
          <span>
            <i />
            {dimensions(p.settings)}
          </span>
          <i className="dot" />
          {p.settings.fps} fps
          <i className="dot" />
          {p.settings.vertical ? "9:16" : "16:9"}
          <div className="grow" />
          <button onClick={() => show("History")}>
            {status === "Saved" ? (
              <CloudCheck />
            ) : status === "Unsaved" ? (
              <TriangleAlert />
            ) : (
              <LoaderCircle />
            )}
            {status === "Saved" ? "Saved locally" : status}
          </button>
        </footer>
      )}
      {modal && <Dialog key={modal} />}
      {notice && (
        <div className="toast" role="status">
          {notice}
          <Icon label="Dismiss" onClick={() => set({ notice: "" })}>
            <X />
          </Icon>
        </div>
      )}
    </>
  );
}
createRoot(document.getElementById("root")!).render(
  <Session>
    <App />
  </Session>,
);
