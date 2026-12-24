import { WorldJob } from "./LibraryStudio";
import { ProductionCheck } from "./Production";
import { useState, useEffect, useRef, type ReactNode } from "react";
import {
  X,
  Plus,
  Play,
  ChartColumn,
  RotateCcw,
  PackageOpen,
  Upload,
  Type,
  Plane,
  PersonStanding,
  Car,
  Map as MapIcon,
  Search,
  Mic,
  FileAudio,
  Film,
  Box,
  BookOpen,
  ChevronRight,
  FolderOpen,
  Download,
  ArrowRight,
} from "lucide-react";
import {
  useStore,
  show,
  set,
  state,
  api,
  previewSamples,
  deliveryFor,
  applyDelivery,
  productionLabels,
  type Delivery,
  notify,
  edit,
  flush,
  compatibleProject,
  loadProject,
  length,
  locate,
  patch,
  remove,
  sceneIndex,
  insert,
  createScene,
  media,
  id,
  dimensions,
  sizes,
  select,
  page,
  pad,
  short,
  type Project,
  type Job,
  type Scene,
  type Asset,
  type Settings as Preferences,
} from "./model";
import { Icon, Field, Input, CheckBox, Select, Thumb } from "./ui";
import { AssetReview, LibraryUsage } from "./AssetReview";
import { ModelReferences } from "./ModelReferences";
import { Director } from "./Director";
import { Review } from "./Review";
import { Scenes, Inspector, Audio } from "./Panels";
const close = () => show("");
async function safely(fn: () => Promise<void>) {
  try {
    await fn();
  } catch (e) {
    notify(e);
  }
}
function Script() {
  const { p } = useStore();
  const [draft, D] = useState<Scene[]>([]);
  const [director, enable] = useState(false);
  useEffect(() => {
    api("features")
      .then((f) => enable(f.director))
      .catch(notify);
  }, []);
  const [importing, U] = useState(false);
  const rows = draft.length ? draft : p.scenes;
  async function generate(ai = false) {
    U(true);
    try {
      D(await api<Scene[]>(ai ? "suggest" : "direct", { script: p.script }));
    } finally {
      U(false);
    }
  }
  return (
    <div className="writer">
      <div className="stack">
        <div className="flex items-center justify-between w-full">
          <b>Screenplay</b>
          <label className="filelink">
            <Upload /> Import text
            <input
              type="file"
              accept=".txt,.md"
              hidden
              onChange={(e) => {
                const f = e.target.files?.[0];
                if (f)
                  f.text()
                    .then((script) => edit({ script }))
                    .catch(notify);
              }}
            />
          </label>
        </div>
        <textarea
          className="script"
          placeholder="Use # for chapters and a new line for each scene."
          value={p.script}
          onChange={(e) => {
            edit({ script: e.target.value });
            D([]);
          }}
        />
        <p>
          Start chapters with #. Each non-empty line becomes one scene. This
          optional mode uses still illustrations and titles. Choose Cinematic
          director for animated 3D scenes.
        </p>
        <button
          className="primary"
          disabled={importing}
          onClick={() => safely(() => generate())}
        >
          Build storyboard <ArrowRight />
        </button>
        {director && (
          <>
            <p>
              Optional AI suggestions send the screenplay to the configured
              model provider. Check all proposed details and timing before
              applying them.
            </p>
            <button
              className="secondary"
              disabled={importing}
              onClick={() => safely(() => generate(true))}
            >
              Send script for AI suggestions
            </button>
          </>
        )}
        <b>Research notes</b>
        <textarea
          placeholder="Keep open questions and research here"
          value={p.notes}
          onChange={(e) => edit({ notes: e.target.value })}
        />
      </div>
      <div className="stack">
        <div className="row">
          <b>
            {draft.length ? "Review storyboard" : "Storyboard"} · {rows.length}{" "}
            scenes
          </b>
          {draft.length > 0 && (
            <>
              <button className="secondary" onClick={() => D([])}>
                Discard
              </button>
              <button
                className="primary"
                onClick={() => {
                  edit({ scenes: draft }, 0);
                  D([]);
                  page("Editor");
                }}
              >
                Replace timeline
              </button>
            </>
          )}
        </div>
        {rows.map((s, j) => (
          <div className="board" key={s.scene_id}>
            <div className="row">
              <span className="mono">{pad(j + 1)}</span>
              <div className="thumb">
                <Thumb s={s} />
              </div>
              <div className="grow min-w-0">
                <small>
                  {s.chapter || s.classification} · {short(s.duration_seconds)}
                </small>
                <b className="block crop">{s.title}</b>
              </div>
              {!draft.length && (
                <>
                  <Icon
                    label="Scene sources"
                    onClick={() => {
                      select(j);
                      show("References");
                    }}
                  >
                    <BookOpen />
                  </Icon>
                  <Icon
                    label="Edit scene"
                    onClick={() => {
                      select(j);
                      page("Editor");
                    }}
                  >
                    <ChevronRight />
                  </Icon>
                </>
              )}
            </div>
            <textarea
              aria-label={"Narration " + (j + 1)}
              placeholder="Narration"
              value={s.narration}
              onChange={(e) =>
                draft.length
                  ? D(
                      rows.map((item, k) =>
                        k === j ? { ...item, narration: e.target.value } : item,
                      ),
                    )
                  : patch({ narration: e.target.value }, j)
              }
            />
            {s.purpose && <p>{s.purpose}</p>}
            <small>
              {s.camera.preset} · {s.lighting.preset} · {s.template}{" "}
              {s.voice ? " · Recorded track attached" : ""}
            </small>
          </div>
        ))}
      </div>
    </div>
  );
}

function Studies() {
  return (
    <>
      <b>Open a new 3D project</b>
      <div className="row" style={{ flexWrap: "wrap" }}>
        {["Office", "Flight", "Fan module", "Full cut", "Northwell rescue"].map(
          (title, i) => (
            <button
              key={title}
              className="secondary"
              onClick={() =>
                safely(async () => {
                  await flush();
                  const template = await api<Project>(
                    "studies/" + (i === 4 ? "northwell" : "ABCD"[i]),
                  );
                  loadProject(
                    await api("projects", {
                      ...template,
                      id: id(),
                      revision: 0,
                    }),
                  );
                })
              }
            >
              {title}
            </button>
          ),
        )}
      </div>
    </>
  );
}
function Library({ action }: { action?: "New scene" | "Replace visual" }) {
  const { assets, p, t } = useStore(),
    s = p.scenes[locate(p, t)];
  const [search, Q] = useState(""),
    [type, T] = useState("All media"),
    [selected, A] = useState<Asset>();
  function choose(template: string, key: string | null, name: string) {
    const next = createScene(template, key, name);
    next.direction = null;
    if (action === "Replace visual") {
      patch({
        ...next,
        title: s.title,
        scene_id: s.scene_id,
        duration_seconds: s.duration_seconds,
        classification: s.classification,
        historical_context: s.historical_context,
        sources: s.sources,
        narration: s.narration,
        voice: s.voice,
        trim: s.trim,
        chapter: s.chapter,
        purpose: s.purpose,
        overlay: s.overlay,
      });
      close();
    } else insert(next);
  }
  const visual = ["photo", "video", "model"];
  const [matches, results] = useState<Asset[]>();
  useEffect(() => {
    let live = true;
    if (!search.trim()) {
      results(undefined);
      return;
    }
    const timer = setTimeout(() => {
      api<Asset[]>("assets?query=" + encodeURIComponent(search))
        .then((v) => {
          if (live) results(v);
        })
        .catch(notify);
    }, 160);
    return () => {
      live = false;
      clearTimeout(timer);
    };
  }, [search, assets]);
  const list = (matches ?? assets).filter(
    (a) =>
      (!action || visual.includes(a.category)) &&
      (type === "All media" ||
        type === a.category ||
        (type === "Generated models" && a.generation)),
  );
  return (
    <div className="stack">
      {action && (
        <>
          {action === "New scene" && <Studies />}
          <p>Choose a template or a visual from your library.</p>
          <div className="templates">
            {[
              "title",
              "aircraft",
              "character",
              "vehicle",
              "route",
              "chart",
            ].map((k, i) => {
              const Symbol = [
                  Type,
                  Plane,
                  PersonStanding,
                  Car,
                  MapIcon,
                  ChartColumn,
                ][i],
                name = [
                  "Title card",
                  "Aircraft",
                  "Character",
                  "Vehicle",
                  "Map route",
                  "Chart",
                ][i];
              return (
                <button
                  className="secondary"
                  key={k}
                  onClick={() => choose(k, null, name)}
                >
                  <Symbol />
                  {name}
                </button>
              );
            })}
          </div>
        </>
      )}
      <div className="row filters">
        <div className="input grow">
          <Search size={16} />
          <input
            aria-label="Search assets"
            placeholder="Search assets"
            value={search}
            onChange={(e) => Q(e.target.value)}
          />
        </div>
        <Select
          label="Category"
          value={type}
          options={[
            "All media",
            ...(!action ? ["Generated models"] : []),
            ...(action ? visual : [...new Set(assets.map((a) => a.category))]),
          ]}
          onChange={T}
        />
        <button className="secondary" onClick={() => show("Import asset")}>
          <Upload /> Import
        </button>
      </div>
      {!action && (
        <div className="row flex-wrap">
          <button className="filelink" onClick={() => show("Model references")}>
            <BookOpen />
            Model references
          </button>
          <button className="filelink" onClick={() => T("Generated models")}>
            <Box />
            Generated models
          </button>
        </div>
      )}
      {!action && <LibraryUsage search={search} current={p.id} />}
      <div className="assetgrid">
        {list.map((a) => (
          <button
            className={"asset " + (selected?.id === a.id ? "picked" : "")}
            key={a.id}
            onClick={() => (action ? choose(a.category, a.id, a.name) : A(a))}
          >
            <div className="thumb">
              {a.thumbnail ? (
                <img alt="" src={media(a.id, true)} />
              ) : (
                <div className="placeholder">
                  {a.category === "audio" ? <FileAudio /> : <Box />}
                </div>
              )}
            </div>
            <b className="crop">{a.name}</b>
            <small>
              {a.category}{" "}
              {a.duration
                ? short(a.duration)
                : a.dimensions.map((d) => Number(d.toPrecision(5))).join(" × ")}
            </small>
            {["model", "animation"].includes(a.category) && (
              <small>{productionLabels[a.production_class || "preview"]}</small>
            )}
            {a.generation && (
              <small>
                {a.approved ? "Approved · " + a.quality : "Awaiting review"}
              </small>
            )}
          </button>
        ))}
      </div>
      {!list.length && <p>No matching media.</p>}
      {selected && (
        <div className="detail stack">
          <div className="row">
            <b className="grow">{selected.name}</b>
            <Icon label="Close details" onClick={() => A(undefined)}>
              <X />
            </Icon>
          </div>
          {selected.category === "audio" && (
            <audio controls src={media(selected.id)} />
          )}
          {selected.category === "model" && selected.thumbnail && (
            <img
              className="liveFrame"
              src={media(selected.id, true)}
              alt={selected.name}
            />
          )}
          <p>
            {selected.source} · {selected.license} · Commercial use{" "}
            {selected.commercial_use}
            {["model", "animation"].includes(selected.category) && (
              <>
                <br />
                {selected.textures?.length} textures · {selected.bones?.length}{" "}
                bones · {selected.animations?.join(", ") || "No clips"}
              </>
            )}
          </p>
          {["model", "animation"].includes(selected.category) && (
            <AssetReview key={selected.id} asset={selected} onSave={A} />
          )}
          <small className="mono break-all">SHA-256 {selected.checksum}</small>
          <div className="row">
            <a
              className="secondary"
              href={media(selected.id) + "?download=true"}
              download
            >
              <Download /> Download
            </a>
            {visual.includes(selected.category) && (
              <button
                className="primary"
                onClick={() =>
                  choose(selected.category, selected.id, selected.name)
                }
              >
                Add as scene
              </button>
            )}
            {selected.category === "audio" && (
              <>
                <button
                  className="secondary"
                  onClick={() => {
                    patch({ voice: selected.id, trim: 0 });
                    page("Editor");
                  }}
                >
                  Use as voice
                </button>
                <button
                  className="primary"
                  onClick={() => {
                    edit({ timeline: { ...p.timeline, music: selected.id } });
                    page("Editor");
                  }}
                >
                  Use as music
                </button>
              </>
            )}
          </div>
        </div>
      )}
    </div>
  );
}

async function upload(
  file: File,
  license: string,
  source: string,
  tags: string,
  commercial_use = "unknown",
  axis = "AUTO",
  sidecars: File[] = [],
) {
  const form = new FormData();
  for (const [k, v] of Object.entries({
    file,
    license,
    source,
    tags,
    commercial_use,
    axis,
  }))
    form.append(k, v);
  sidecars.forEach((f) => form.append("sidecars", f));
  const asset = await api<Asset>("assets", form);
  set({ assets: await api("assets") });
  return asset;
}
function Import() {
  const [file, F] = useState<File>(),
    [license, L] = useState(""),
    [source, S] = useState(""),
    [tags, T] = useState(""),
    [rights, R] = useState("unknown"),
    [up, U] = useState("AUTO"),
    [files, G] = useState<File[]>([]),
    [busy, B] = useState(false);
  async function submit() {
    if (!file || !license.trim() || !source.trim())
      return notify("Choose a file and provide its source and licence.");
    B(true);
    try {
      const a = await upload(file, license, source, tags, rights, up, files);
      page("Assets");
      notify(a.name + " is in your library.");
    } finally {
      B(false);
    }
  }
  return (
    <div className="stack">
      <p>
        Import trusted local media. Check permission for your intended use
        before publishing.
      </p>
      <input
        type="file"
        aria-label="Choose file"
        onChange={(e) => F(e.target.files?.[0])}
      />
      <input
        className="textinput"
        placeholder="Original source"
        value={source}
        onChange={(e) => S(e.target.value)}
      />
      <input
        className="textinput"
        placeholder="Licence or rights owner"
        value={license}
        onChange={(e) => L(e.target.value)}
      />
      <input
        className="textinput"
        placeholder="Tags, separated by commas"
        value={tags}
        onChange={(e) => T(e.target.value)}
      />
      <Field label="Commercial use">
        <Select
          options={["unknown", "allowed", "restricted"]}
          value={rights}
          onChange={R}
        />
      </Field>
      {file?.name.match(/\.(obj|bvh)$/i) && (
        <Field label="Up axis">
          <Select options={["AUTO", "Y", "Z"]} value={up} onChange={U} />
        </Field>
      )}
      {file?.name.match(/\.gltf$/i) && (
        <Field label="Buffers and textures">
          <input
            type="file"
            multiple
            onChange={(e) => G(Array.from(e.target.files || []))}
          />
        </Field>
      )}
      <button
        className="primary"
        disabled={busy}
        onClick={() => safely(submit)}
      >
        {busy ? "Importing…" : "Import asset"}
      </button>
    </div>
  );
}
function Record() {
  const [recording, R] = useState(false),
    [file, F] = useState<File>();
  const rec = useRef<MediaRecorder | null>(null);
  const [url, U] = useState("");
  useEffect(
    () => () => {
      rec.current?.stream.getTracks().forEach((t) => t.stop());
    },
    [],
  );
  useEffect(() => () => URL.revokeObjectURL(url), [url]);
  async function start() {
    if (!navigator.mediaDevices?.getUserMedia)
      throw Error("Microphone access requires HTTPS or localhost.");
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    const recorder = (rec.current = new MediaRecorder(stream));
    let chunks: Blob[] = [];
    recorder.ondataavailable = (e) => chunks.push(e.data);
    recorder.onstop = () => {
      stream.getTracks().forEach((t) => t.stop());
      const ext = recorder.mimeType.includes("mp4")
        ? "m4a"
        : recorder.mimeType.includes("ogg")
          ? "ogg"
          : "webm";
      const f = new File(
        chunks,
        ["Recording-", Date.now(), ".", ext].join(""),
        { type: recorder.mimeType },
      );
      F(f);
      U(URL.createObjectURL(f));
      R(false);
    };
    recorder.start();
    R(true);
  }
  return (
    <div className="stack">
      <p>
        {state().p.scenes[sceneIndex()].narration ||
          "Record a voice track for the selected scene."}
      </p>
      <button
        className={recording ? "danger" : "secondary"}
        onClick={() => (recording ? rec.current?.stop() : safely(start))}
      >
        <Mic />
        {recording ? "Stop recording" : "Start recording"}
      </button>
      {file && !recording && (
        <>
          <audio controls src={url} />
          <button
            className="primary"
            onClick={() =>
              safely(async () => {
                const a = await upload(
                  file,
                  "User recording",
                  "Microphone",
                  "voice",
                );
                patch({ voice: a.id, trim: 0 });
                show("Audio");
              })
            }
          >
            Use recording
          </button>
        </>
      )}
    </div>
  );
}
function Output({ exporting }: { exporting: boolean }) {
  const { p, t } = useStore(),
    scene = p.scenes[locate(p, t)];
  const [cfg, C] = useState({
      ...p.settings,
      delivery: deliveryFor(p.settings),
    } as Preferences),
    [scope, S] = useState("Entire project"),
    [range, R] = useState(false),
    [first, F] = useState(0),
    [last, L] = useState<number>(),
    [busy, B] = useState(false),
    [system, Y] = useState<any>();
  useEffect(() => {
    if (!exporting) api("system").then(Y).catch(notify);
  }, [exporting]);
  const change = (v: Partial<Preferences>) => {
    const next = { ...cfg, ...v };
    next.viewport =
      next.delivery !== "production" &&
      p.settings.viewport &&
      (next.profile === "Preview" || p.settings.profile !== "Preview") &&
      next.backend === "CPU";
    C(next);
  };
  const frames =
    scope === "Entire project"
      ? Math.round(length({ ...p, settings: cfg }) * cfg.fps)
      : Math.round(scene.duration_seconds * cfg.fps);
  async function submit() {
    B(true);
    try {
      if (exporting) {
        await flush();
        await api("jobs", {
          project: { ...state().p, settings: cfg },
          scene_id: scope === "Entire project" ? null : scene.scene_id,
          first: range ? first : 0,
          last: range ? (last ?? frames - 1) : null,
        });
        page("Renders");
      } else {
        edit({ settings: cfg });
        close();
      }
    } finally {
      B(false);
    }
  }
  return (
    <div className="stack">
      {exporting ? (
        <>
          <div className="row">
            <div className="thumb">
              <Thumb s={scene} />
            </div>
            <div>
              <b>{p.name}</b>
              <p>MP4 · H.264 / AAC · SRT sidecar</p>
            </div>
          </div>
          <Field label="Selection">
            <Select
              value={scope}
              label="Selection"
              options={["Entire project", ["scene", "Scene · " + scene.title]]}
              onChange={(v) => {
                S(v);
                F(0);
                L(undefined);
              }}
            />
          </Field>
        </>
      ) : (
        <b>Project defaults</b>
      )}
      <Field label="Delivery intent">
        <Select
          label="Delivery intent"
          value={deliveryFor(cfg)}
          options={[
            ["preview", "Preview · layout and motion"],
            ["study", "Illustrative study · unapproved"],
            ["production", "Production · strict checks"],
          ]}
          onChange={(v) => C(applyDelivery(p, cfg, v as Delivery))}
        />
      </Field>
      <Field label="Resolution">
        <Select
          label="Resolution"
          value={cfg.profile}
          options={Object.entries(sizes).map(([k, v]) => [k, k + " · " + v])}
          onChange={(profile) =>
            change({
              profile,
              fps: profile === "Preview" ? 12 : 24,
              samples:
                {
                  Preview: previewSamples(p),
                  "720p": 8,
                  "1080p": 32,
                  "1440p": 48,
                  "4K": 64,
                }[profile] || 8,
            })
          }
        />
      </Field>
      <Field label="Format">
        <Select
          label="Format"
          value={cfg.vertical ? "Vertical · 9:16" : "Landscape · 16:9"}
          options={["Landscape · 16:9", "Vertical · 9:16"]}
          onChange={(v) => change({ vertical: v.startsWith("V") })}
        />
      </Field>
      <Field label="Frame rate">
        <Select
          label="Frame rate"
          value={String(cfg.fps)}
          options={["12", "24", "30"]}
          onChange={(v) => change({ fps: +v })}
        />
      </Field>
      <Field label="3D engine">
        <Select
          value={cfg.backend}
          options={[
            ["CPU", "Cycles · CPU"],
            ["GPU", "Cycles · GPU"],
            ["EEVEE", "EEVEE"],
          ]}
          onChange={(backend) => change({ backend })}
        />
      </Field>
      <Field label="Geometry detail">
        <Select
          value={cfg.lod || "auto"}
          options={[
            ["auto", "Automatic"],
            ["proxy", "Proxy"],
            ["full", "Full"],
          ]}
          onChange={(lod) => change({ lod })}
        />
      </Field>
      <Field label="Render samples">
        <Input
          label="Cycles samples"
          value={cfg.samples}
          min={1}
          max={1024}
          numeric
          change={(v) => change({ samples: Math.round(+v) })}
        />
      </Field>
      <CheckBox
        checked={cfg.subtitles}
        label="Burn in narration subtitles"
        change={(subtitles) => change({ subtitles })}
      />
      <CheckBox
        checked={cfg.motion_blur}
        label="3D motion blur"
        change={(motion_blur) => change({ motion_blur })}
      />
      {exporting ? (
        <>
          <CheckBox checked={range} label="Render a frame range" change={R} />
          {range && (
            <div className="row">
              <Field label="First">
                <Input
                  label="First frame"
                  value={first}
                  numeric
                  min={0}
                  max={frames - 1}
                  change={(v) => F(Math.floor(+v))}
                />
              </Field>
              <Field label="Last">
                <Input
                  label="Last frame"
                  value={last ?? frames - 1}
                  numeric
                  min={first}
                  max={frames - 1}
                  change={(v) => L(Math.floor(+v))}
                />
              </Field>
            </div>
          )}
          <p>
            {dimensions(cfg)} ·{" "}
            {range ? (last ?? frames - 1) - first + 1 : frames} frames ·
            Illustrations and reconstructions are labelled in the export.
          </p>
        </>
      ) : (
        <>
          <hr />
          <b>Render machine</b>
          {system ? (
            <div className="meta">
              <p>
                {system.cpu} CPU threads · {system.ram} GiB RAM · {system.disk}{" "}
                GiB free
              </p>
              <p>{system.gpu.join(", ") || "No Cycles GPU detected"}</p>
              <p>
                {system.blender} · {system.ffmpeg}
              </p>
            </div>
          ) : (
            <p>Probing render devices…</p>
          )}
          <button className="secondary" onClick={() => show("Project")}>
            Manage project
          </button>
        </>
      )}
      <ProductionCheck
        project={{ ...p, settings: cfg }}
        disabled={busy}
        sceneId={scope === "Entire project" ? undefined : scene.scene_id}
      />
      <button
        className="primary"
        disabled={busy}
        onClick={() => safely(submit)}
      >
        {exporting ? "Start render" : "Apply settings"}
      </button>
    </div>
  );
}
function ModelResult({ assetId }: { assetId: string }) {
  const asset = useStore((s) => s.assets.find((a) => a.id === assetId));
  if (!asset) return <p>Model unavailable in library · {assetId}</p>;
  return (
    <div className="stack">
      <img
        className="liveFrame"
        src={media(asset.id, true)}
        alt={"Model preview · " + asset.name}
      />
      <details className="generatedDetails">
        <summary>
          Inspect model ·{" "}
          {asset.approved ? "Approved for " + asset.quality : "Awaiting review"}
        </summary>
        <p>
          {asset.source} · {asset.license} · Commercial use{" "}
          {asset.commercial_use}
        </p>
        <AssetReview key={asset.id} asset={asset} />
      </details>
      <a
        className="filelink"
        href={media(asset.id) + "?download=true"}
        download
      >
        <Download />
        Download model
      </a>
    </div>
  );
}
function RenderCard({ j, inline = false }: { j: Job; inline?: boolean }) {
  const [now, tick] = useState(Date.now);
  const model = j.kind === "model";
  const stills = j.kind === "stills";
  const mapped = stills || j.kind === "site";
  const evidence = "/api/jobs/" + j.id + "/evidence/";
  const [sending, send] = useState(false);
  useEffect(() => {
    if (j.state !== "running") return;
    const timer = setInterval(() => tick(Date.now()), 1000);
    return () => clearInterval(timer);
  }, [j.state]);
  if (j.kind === "world") return <WorldJob j={j} />;
  return (
    <div className={inline ? "job board inlineJob" : "job board"} key={j.id}>
      <div className="row">
        <b className="grow" title={j.name}>
          {inline && !model && !mapped
            ? j.name.split(" · ").at(-1) === "Preview"
              ? "Animated preview"
              : "Video · " + j.name.split(" · ").at(-1)
            : j.name}
        </b>
        <span className="tag">{j.state}</span>
      </div>
      {!inline && <p>{new Date(j.created * 1000).toLocaleString()}</p>}
      {(j.progress > 0 || j.started || j.state === "failed") && (
        <a
          className="filelink"
          href={"/api/jobs/" + j.id + "/log"}
          target="_blank"
          rel="noreferrer"
        >
          Render log
        </a>
      )}
      {j.state === "running" && j.has_frame && j.progress <= 90 && (
        <figure>
          <img
            className="liveFrame"
            src={"/api/jobs/" + j.id + "/frame?v=" + j.progress}
            alt="Latest rendered frame"
          />
          <figcaption>Latest frame · before final overlays</figcaption>
        </figure>
      )}
      {["running", "queued"].includes(j.state) ? (
        <>
          <progress value={j.progress} max={100} />
          {j.started && (
            <small>
              {Math.max(0, Math.floor(now / 1000 - j.started))}s elapsed
            </small>
          )}
          <div className="row">
            <p className="grow">
              {j.detail} · {j.progress}%
            </p>
            <button
              className="secondary"
              onClick={() => api("jobs/" + j.id + "/cancel", {}).catch(notify)}
            >
              Cancel
            </button>
          </div>
        </>
      ) : (
        <>
          <p className="break-all">{j.detail}</p>
          {model && j.state === "complete" && j.asset_id && (
            <ModelResult assetId={j.asset_id} />
          )}
          {mapped && j.state === "complete" && (
            <div className="stack">
              {stills && (
                <>
                  <div className="row">
                    {["000", "060", "119"].map((frame) => (
                      <a
                        key={frame}
                        style={{ minWidth: 0, flex: 1 }}
                        href={evidence + "frame-" + frame + ".png"}
                        target="_blank"
                        rel="noreferrer"
                      >
                        <img
                          style={{ width: "100%" }}
                          alt={"Inspect frame " + frame}
                          src={evidence + "frame-" + frame + ".png"}
                        />
                      </a>
                    ))}
                  </div>
                  <button
                    disabled={sending}
                    className="primary"
                    onClick={async () => {
                      send(true);
                      try {
                        await api("jobs/" + j.id + "/film", {});
                        set({ page: "Renders" });
                      } catch (error) {
                        notify(error);
                      } finally {
                        send(false);
                      }
                    }}
                  >
                    Reviewed stills · Render 120 frames
                  </button>
                </>
              )}
              <div className="row flex-wrap">
                {[
                  "provenance.json",
                  "stage.json",
                  "licences.json",
                  "blender.log",
                  "scene.blend",
                ].map((file) => (
                  <a
                    className="filelink"
                    key={file}
                    href={evidence + file}
                    download
                  >
                    {file}
                  </a>
                ))}
              </div>
            </div>
          )}
          {!model && !stills && inline && j.state === "complete" && (
            <video
              controls
              playsInline
              preload="metadata"
              aria-label="Generated video"
              src={"/api/output/" + j.id + ".mp4"}
            />
          )}
          <div className="row flex-wrap">
            {!model && !stills && j.state === "complete" && (
              <>
                {!inline && (
                  <button
                    className="secondary"
                    onClick={() => set({ modal: "Playback", playJob: j.id })}
                  >
                    <Play />
                    Play
                  </button>
                )}
                <a
                  className="primary"
                  download
                  href={"/api/output/" + j.id + ".mp4?download=true"}
                >
                  <Download />
                  MP4
                </a>
                {!mapped && (
                  <a
                    className="secondary"
                    download
                    href={"/api/output/" + j.id + ".srt?download=true"}
                  >
                    SRT
                  </a>
                )}
              </>
            )}
            <button
              className="secondary"
              onClick={() => api("jobs/" + j.id + "/retry", {}).catch(notify)}
            >
              <RotateCcw />
              {j.state === "complete"
                ? model
                  ? "Build again"
                  : "Render again"
                : "Resume"}
            </button>
          </div>
        </>
      )}
    </div>
  );
}
function Renders() {
  const { jobs } = useStore();
  return (
    <div className="stack">
      {!jobs.length && (
        <div className="empty">
          <Film size={30} />
          <b>No renders yet</b>
          <p>Export a scene, a frame range, or a full documentary.</p>
          <button className="primary" onClick={() => show("Export")}>
            Export video
          </button>
        </div>
      )}
      {jobs.map((j) => (
        <RenderCard key={j.id} j={j} />
      ))}
    </div>
  );
}
export function Workspace() {
  const { page: tab, p } = useStore();
  const [archive, toggle] = useState(false);
  const job = useStore((s) =>
    s.jobs.find((j) => j.project === p.id && j.kind !== "model"),
  );
  const model = useStore((s) =>
    s.jobs.find((j) => j.project === p.id && j.kind === "model"),
  );
  useEffect(() => toggle(false), [tab]);
  return (
    <main className="workspace">
      <div className="wrap">
        <div className="hero row">
          <h1>{tab}</h1>
          <span className="crop">
            {tab === "Generate"
              ? "Cinematic video"
              : tab === "Assets"
                ? "Local library"
                : p.name}
          </span>
          <div className="grow" />
          {tab === "Script" && (
            <button className="primary" onClick={() => toggle(!archive)}>
              {archive ? "Cinematic director" : "Photo screenplay"}
            </button>
          )}
          {tab === "Script" && (
            <button className="secondary" onClick={() => show("References")}>
              <BookOpen />
              Sources
            </button>
          )}
        </div>
        {tab === "Review" ? (
          <Review />
        ) : tab === "Script" && archive ? (
          <Script />
        ) : tab === "Script" || tab === "Generate" ? (
          <Director key={p.id} job={job}>
            {model && <RenderCard inline key={model.id} j={model} />}
            {job && <RenderCard inline key={job.id} j={job} />}
          </Director>
        ) : tab === "Assets" ? (
          <Library />
        ) : (
          <Renders />
        )}
      </div>
    </main>
  );
}
function ProjectDialog() {
  const { p, modal } = useStore();
  const [name, N] = useState(
    modal === "New project" ? "Untitled documentary" : p.name,
  );
  const [list, V] = useState<any[]>([]);
  useEffect(() => {
    if (modal === "History" || modal === "Open")
      safely(async () => {
        await flush();
        V(
          await api(
            modal === "Open" ? "projects" : "projects/" + p.id + "/history",
          ),
        );
      });
  }, [modal]);
  async function create(copy = false) {
    if (!copy) await flush();
    const data = copy
      ? { ...p, id: id(), revision: 0, name: p.name.slice(0, 112) + " copy" }
      : {
          id: id(),
          name,
          category: "Documentary",
          scenes: [createScene("title", null, name)],
        };
    loadProject(await api("projects", data));
  }
  if (modal === "Open" || modal === "History")
    return (
      <div className="stack">
        {list.map((v) => (
          <button
            className="secondary justify-between"
            key={v.id || v.revision}
            onClick={() =>
              safely(async () => {
                if (v.id) loadProject(await api("projects/" + v.id));
                else {
                  const prior = await api<Project>(
                    "projects/" + p.id + "?revision=" + v.revision,
                  );
                  edit(prior, 0);
                  page("Editor");
                  notify("Restored revision " + v.revision);
                }
              })
            }
          >
            <span className="crop">
              {v.name || "Restore revision " + v.revision}
            </span>
            <small>{new Date(v.updated * 1000).toLocaleString()}</small>
          </button>
        ))}
      </div>
    );
  if (modal === "New project")
    return (
      <div className="stack">
        <Field label="Name">
          <input
            className="textinput"
            value={name}
            maxLength={120}
            onChange={(e) => N(e.target.value)}
          />
        </Field>
        <button
          className="primary"
          disabled={!name.trim()}
          onClick={() => safely(() => create())}
        >
          Create project
        </button>
        <Studies />
        <label className="filelink">
          Import project JSON
          <input
            type="file"
            hidden
            accept=".json"
            onChange={(e) => {
              const file = e.target.files?.[0];
              if (file)
                safely(async () => {
                  await flush();
                  loadProject(
                    await api("projects", {
                      ...JSON.parse(await file.text()),
                      id: id(),
                      revision: 0,
                    }),
                  );
                });
            }}
          />
        </label>
      </div>
    );
  return (
    <div className="stack">
      <Field label="Name">
        <Input
          label="Project name"
          value={p.name}
          change={(name) => edit({ name })}
        />
      </Field>
      <Field label="Category">
        <Input
          label="Category"
          value={p.category}
          change={(category) => edit({ category })}
        />
      </Field>
      <textarea
        value={p.description}
        placeholder="Project description"
        onChange={(e) => edit({ description: e.target.value })}
      />
      <div className="row">
        <button className="secondary grow" onClick={() => show("New project")}>
          <Plus />
          New project
        </button>
        <button className="secondary grow" onClick={() => show("Open")}>
          <FolderOpen /> Open
        </button>
      </div>
      <button className="secondary" onClick={() => safely(() => create(true))}>
        Save a copy
      </button>
      <button className="secondary" onClick={() => show("History")}>
        <RotateCcw /> Revision history
      </button>
      <button
        className="secondary"
        onClick={() =>
          safely(async () => {
            await flush();
            window.location.assign("/api/package/" + p.id);
          })
        }
      >
        <PackageOpen />
        Download project with assets
      </button>
      <button
        className="primary"
        onClick={() =>
          safely(async () => {
            await flush();
            close();
          })
        }
      >
        Done
      </button>
    </div>
  );
}
function References() {
  const { p, t } = useStore(),
    j = locate(p, t),
    s = p.scenes[j];
  const [citation, C] = useState(""),
    [ref, R] = useState("");
  return (
    <div className="stack">
      <b>{s.title}</b>
      <textarea
        value={s.historical_context}
        placeholder="Historical context and uncertainties"
        onChange={(e) => patch({ historical_context: e.target.value })}
      />
      <p>
        Link sources to this scene. Mark a reference verified only after
        checking the original yourself.
      </p>
      {p.sources.map((src) => (
        <div className="board" key={src.id}>
          <b>{src.citation}</b>
          <p>{src.reference}</p>
          <div className="row">
            <CheckBox
              label="Linked"
              checked={s.sources.includes(src.id)}
              change={(v) =>
                patch({
                  sources: v
                    ? [...s.sources, src.id]
                    : s.sources.filter((k) => k !== src.id),
                  classification:
                    !v && s.classification === "Verified event"
                      ? "Reconstruction"
                      : s.classification,
                })
              }
            />
            <CheckBox
              label="Verified"
              checked={src.verified}
              change={(verified) =>
                edit({
                  sources: p.sources.map((a) =>
                    a === src ? { ...a, verified } : a,
                  ),
                  scenes: p.scenes.map((a) =>
                    !verified &&
                    a.sources.includes(src.id) &&
                    a.classification === "Verified event"
                      ? { ...a, classification: "Reconstruction" }
                      : a,
                  ),
                })
              }
            />
          </div>
        </div>
      ))}
      <input
        className="textinput"
        placeholder="Source title"
        value={citation}
        maxLength={120}
        onChange={(e) => C(e.target.value)}
      />
      <input
        className="textinput"
        placeholder="URL, archive ID or publication details"
        value={ref}
        onChange={(e) => R(e.target.value)}
      />
      <button
        className="secondary"
        disabled={!citation.trim() || !ref.trim()}
        onClick={() => {
          const key = id();
          edit({
            sources: [
              ...p.sources,
              { id: key, citation, reference: ref, verified: false },
            ],
            scenes: p.scenes.map((a, i) =>
              i === j ? { ...s, sources: [...s.sources, key] } : a,
            ),
          });
          C("");
          R("");
        }}
      >
        Add & link source
      </button>
      <button className="primary" onClick={close}>
        Done
      </button>
    </div>
  );
}
function Instructions() {
  const { p, t } = useStore(),
    i = locate(p, t),
    s = p.scenes[i];
  const [raw, V] = useState(JSON.stringify(s, null, 2));
  return (
    <div className="stack">
      <p>
        Scene JSON · Times are in seconds. Routes use [longitude, latitude] in
        WGS 84.
      </p>
      <textarea
        className="code"
        spellCheck={false}
        value={raw}
        onChange={(e) => V(e.target.value)}
      />
      <button
        className="primary"
        onClick={() =>
          safely(async () => {
            const candidate = { ...JSON.parse(raw), scene_id: s.scene_id };
            const checked = await api<Project>(
              "validate",
              compatibleProject({
                ...p,
                scenes: p.scenes.map((a, j) => (j === i ? candidate : a)),
              }),
            );
            const replacement = checked.scenes[i];
            if (replacement.direction) replacement.direction.review = "Draft";
            edit({ scenes: checked.scenes });
            close();
          })
        }
      >
        Validate & apply
      </button>
    </div>
  );
}
export function Dialog() {
  const { modal, playJob, p } = useStore();
  let content: ReactNode;
  switch (modal) {
    case "Export":
    case "Settings":
      content = <Output exporting={modal === "Export"} />;
      break;
    case "Scenes":
      content = <Scenes />;
      break;
    case "Inspector":
      content = <Inspector />;
      break;
    case "References":
      content = <References />;
      break;
    case "Model references":
      content = <ModelReferences upload={upload} />;
      break;
    case "New scene":
    case "Replace visual":
      content = <Library action={modal} />;
      break;
    case "Import asset":
      content = <Import />;
      break;
    case "Audio":
      content = <Audio />;
      break;
    case "Instructions":
      content = <Instructions />;
      break;
    case "Record":
      content = <Record />;
      break;
    case "Playback":
      content = (
        <video src={"/api/output/" + playJob + ".mp4"} autoPlay controls />
      );
      break;
    case "Delete scene":
      content = (
        <div className="stack">
          <p>
            Remove “{p.scenes[sceneIndex()].title}” and its voice track from the
            timeline?
          </p>
          <div className="row justify-end">
            <button className="secondary" onClick={close}>
              Cancel
            </button>
            <button className="danger" onClick={remove}>
              Delete scene
            </button>
          </div>
        </div>
      );
      break;
    default:
      content = <ProjectDialog />;
  }
  const wide = [
    "Model references",
    "New scene",
    "Replace visual",
    "Instructions",
    "Playback",
  ].includes(modal);
  return (
    <div
      className="backdrop"
      onMouseDown={(e) => {
        if (e.target === e.currentTarget) close();
      }}
    >
      <section
        role="dialog"
        aria-modal="true"
        aria-label={modal}
        className={"dialog " + (wide ? "big" : "")}
      >
        <div className="bar">
          <b>{modal === "Export" ? "Export video" : modal}</b>
          <div className="grow" />
          <Icon label="Close" onClick={close}>
            <X />
          </Icon>
        </div>
        <div className="body">{content}</div>
      </section>
    </div>
  );
}
