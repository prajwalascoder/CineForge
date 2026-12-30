import { create } from "zustand";
export type Delivery = "preview" | "study" | "production";
export type Settings = {
  delivery?: Delivery;
  fidelity?: string;
  viewport?: boolean;
  profile: string;
  lod?: string;
  fps: number;
  vertical: boolean;
  samples: number;
  backend: string;
  subtitles: boolean;
  motion_blur: boolean;
};
export type Camera = {
  preset: string;
  focal_length_mm: number;
  aperture?: number;
  shake?: number;
  position?: number[] | null;
  end_position?: number[] | null;
};
export type MotionLayer = {
  clip_id: string;
  at: number;
  body: "upper" | "full";
  action?: string;
  start?: number;
  stop?: number | null;
  duration?: number | null;
  fade: number;
  loop?: boolean;
  speed?: number;
};
export type Thing = {
  id: string;
  asset_id: string;
  clip_id?: string;
  performance?: "inspect" | "stride" | "lift" | "swim";
  motion?: {
    layers?: MotionLayer[];
    category: string;
    action?: string;
    speed?: number;
    loop?: boolean;
    start?: number;
    stop?: number | null;
    blend?: number;
  } | null;
  animation: string;
  position: number[];
  color?: string;
  scale?: number;
};
export type Direction = {
  subject: string;
  action: string;
  visual: string;
  style?: string;
  review: string;
  note: string;
  required: string[];
  links: string[];
  graphics: { text: string; start: number; end: number }[];
};
export type Decision = {
  digest: string;
  status: string;
  reference?: string | null;
  reference_time?: number;
};
export type Scene = {
  decisions?: Record<string, Decision>;
  world?: unknown;
  film?: { surfaces?: Record<string, unknown> } | null;
  direction?: Direction | null;
  projection?: Record<string, unknown> | null;
  scene_id: string;
  title: string;
  chapter: string;
  duration_seconds: number;
  template: string;
  asset_id: string | null;
  narration: string;
  voice: string | null;
  trim: number;
  media_offset: number;
  purpose: string;
  historical_context: string;
  classification: string;
  cinematic?: boolean;
  continuity?: string;
  actions?: {
    target: string;
    kind: string;
    start: number;
    end: number;
    blend: number;
  }[];
  tracks?: { target: string; channel: string; keys: { time: number }[] }[];
  environment: {
    hdri?: string | null;
    water_entry?: { target: string; time: number; beam: number } | null;
    preset: string;
    weather: string;
    time_of_day: string;
  };
  sources: string[];
  camera: Camera;
  lighting: { preset: string; intensity: number };
  transition: string;
  overlay: string;
  objects: Thing[];
  shots: {
    id?: string;
    duration?: number | null;
    start: number;
    camera: Camera;
  }[];
  route: number[][];
  theme: string;
  values: number[];
  labels: string[];
  chart: string;
  seed: number;
};
export type Project = {
  style?: string;
  id: string;
  name: string;
  category: string;
  revision: number;
  scenes: Scene[];
  description: string;
  notes: string;
  script: string;
  settings: Settings;
  timeline: {
    music: string | null;
    voice_gain: number;
    music_gain: number;
    duck: boolean;
    normalize: boolean;
    denoise: boolean;
  };
  characters: {
    id: string;
    name: string;
    hat: boolean;
    coat: string;
    skin: string;
    height: number;
  }[];
  sources: {
    id: string;
    citation: string;
    reference: string;
    verified: boolean;
  }[];
};
export const productionLabels: Record<string, string> = {
  placeholder: "Placeholder",
  preview: "Preview quality",
  candidate: "Production candidate",
  approved: "Production approved",
  rejected: "Rejected",
};
export type Asset = {
  production_class?: string;
  origin?: string;
  production_note?: string;
  reviewed_checksum?: string;
  skin_audit?: Record<string, string | number | boolean>;
  shape_keys?: string[];
  version?: number;
  processing_seconds?: number;
  generation?: {
    version: number;
    color: string;
    provenance: string[];
    repairs: string[];
    open_edges: number;
    generator: string;
    parameters: Record<string, number>;
    references: string[];
    attempts: number;
    warnings: string[];
    previous?: string | null;
  } | null;
  geometry_issues?: string[];
  uv_status?: string;
  attribution?: string;
  redistribution?: string;
  approved?: boolean;
  quality?: string;
  skeleton?: string;
  rig_issues?: string[];
  quality_score?: number;
  suggested_quality?: string;
  material_quality?: string;
  rig_quality?: string;
  purpose?: string;
  period?: string;
  polygons?: number;
  id: string;
  name: string;
  category: string;
  thumbnail: string | null;
  source: string;
  license: string;
  commercial_use?: string;
  textures?: string[];
  animations?: string[];
  clip_seconds?: Record<string, number>;
  bones?: string[];
  duration: number;
  peaks: number[];
  tags: string[];
  dimensions: number[];
  checksum: string;
};
export type Job = {
  kind?: string;
  asset_id?: string | null;
  started?: number;
  has_frame?: boolean;
  id: string;
  created: number;
  state: string;
  progress: number;
  detail: string;
  name: string;
  project: string;
};
export type Modal =
  | "Export"
  | "Project"
  | "New scene"
  | "Audio"
  | "Settings"
  | "Replace visual"
  | "History"
  | "Instructions"
  | "Import asset"
  | "Delete scene"
  | "Record"
  | "New project"
  | "Open"
  | "Playback"
  | "Scenes"
  | "Inspector"
  | "References"
  | "Model references"
  | "Render still"
  | "";
export const id = () =>
  crypto.randomUUID?.().replaceAll("-", "") ??
  Math.random().toString(36).slice(2);
export const pad = (n: number) => String(n).padStart(2, "0");
export function tc(t: number, fps = 24) {
  let f = Math.max(0, Math.round(t * fps));
  return [
    Math.floor(f / fps / 3600),
    Math.floor(f / fps / 60) % 60,
    Math.floor(f / fps) % 60,
    f % fps,
  ]
    .map(pad)
    .join(":");
}
export const short = (t: number) =>
  pad(Math.floor(t / 60)) + ":" + pad(Math.floor(t % 60));
export const media = (k: string | null, thumb = false) =>
  k ? "/api/assets/" + k + (thumb ? "?thumb=true" : "") : undefined;
export const roundFrame = (s: number, fps: number) =>
  Math.floor(s * fps + 0.5) / fps;
export const length = (p: Project, i = p.scenes.length) =>
  p.scenes
    .slice(0, i)
    .reduce((t, s) => t + roundFrame(s.duration_seconds, p.settings.fps), 0);
export function locate(p: Project, t: number) {
  let j = 0;
  for (const [i, s] of p.scenes.entries()) {
    j += roundFrame(s.duration_seconds, p.settings.fps);
    if (t < j - 1e-7) return i;
  }
  return p.scenes.length - 1;
}
export const sizes: Record<string, string> = {
  Preview: "640 × 360",
  "720p": "1280 × 720",
  "1080p": "1920 × 1080",
  "1440p": "2560 × 1440",
  "4K": "3840 × 2160",
};
export const needsCycles = (p: Project) =>
  p.scenes.some((s) =>
    [
      "cave",
      "sorting",
      "concourse",
      "cabin",
      "chartroom",
      "boulevard",
    ].includes(s.environment.preset),
  );
export const previewSamples = (p: Project) =>
  p.scenes.some((s) => s.environment.preset === "cave") ? 3 : 2;
export function previewDefaults(p: Project): Partial<Settings> {
  return {
    samples: previewSamples(p),
    delivery: p.settings.delivery ? "preview" : undefined,
    fidelity: "illustrative",
  };
}
export function deliveryFor(s: Settings): Delivery {
  if (s.fidelity === "photorealistic") return "production";
  return s.delivery || (s.profile === "Preview" ? "preview" : "study");
}
export function applyDelivery(
  p: Project,
  s: Settings,
  intent: Delivery,
): Settings {
  if (intent === "preview")
    return {
      ...s,
      ...previewDefaults(p),
      delivery: intent,
      profile: "Preview",
      fps: 12,
    };
  if (intent === "production")
    return {
      ...s,
      delivery: intent,
      fidelity: "photorealistic",
      viewport: false,
      lod: "full",
      profile: ["Preview", "720p"].includes(s.profile) ? "1080p" : s.profile,
      fps: Math.max(s.fps, 24),
      samples: Math.max(s.samples, s.profile === "4K" ? 64 : 32),
      backend: s.backend === "EEVEE" ? "CPU" : s.backend,
    };
  return { ...s, delivery: intent, fidelity: "illustrative" };
}
export const dimensions = (s: Settings) =>
  s.vertical
    ? sizes[s.profile].split(" × ").reverse().join(" × ")
    : sizes[s.profile];
export async function api<T = any>(path: string, body?: any): Promise<T> {
  const r = await fetch(
    "/api/" + path,
    body === undefined
      ? {}
      : body instanceof FormData
        ? { method: "POST", body }
        : {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(body),
          },
  );
  if (r.status === 401 && path !== "session")
    window.dispatchEvent(new Event("lensborne-expired"));
  const data = await r.json();
  if (!r.ok)
    throw Error(
      Array.isArray(data.detail)
        ? data.detail
            .map((e: any) => e.loc.slice(1).join(" ") + " · " + e.msg)
            .join("\n")
        : data.detail || "Request failed",
    );
  return data;
}
export const createScene = (
  template: string,
  asset_id: string | null,
  title: string,
): Scene => ({
  scene_id: id(),
  title,
  template,
  asset_id: template === "route" ? "land" : asset_id,
  chapter: "",
  duration_seconds: 6,
  narration: "",
  voice: null,
  trim: 0,
  media_offset: 0,
  purpose: "",
  historical_context: "",
  classification: "Illustrative",
  environment: {
    preset:
      template === "model"
        ? "studio"
        : template === "character"
          ? "office"
          : template === "vehicle"
            ? "road"
            : "mountains",
    weather: "clear",
    time_of_day: "sunset",
  },
  camera: { preset: "Tracking shot", focal_length_mm: 50 },
  lighting: { preset: "Golden hour", intensity: 100 },
  transition: "Cut",
  overlay: "",
  sources: [],
  cinematic: template === "model",
  actions: [],
  tracks: [],
  continuity: "",
  objects:
    template === "model" && asset_id
      ? [{ id: id(), asset_id, animation: "static", position: [0, 0, 0] }]
      : [],
  shots: [],
  route:
    template === "route"
      ? [
          [6.14, 46.2],
          [8.55, 47.37],
          [11.58, 48.14],
        ]
      : [],
  theme: "Midnight",
  seed: 42,
  chart: "Bars",
  values: template === "chart" ? [12, 30, 24, 48] : [],
  labels: [],
});
type State = {
  p: Project;
  assets: Asset[];
  jobs: Job[];
  page: string;
  modal: Modal;
  t: number;
  playing: boolean;
  muted: boolean;
  speed: number;
  loop: boolean;
  notice: string;
  status: string;
  history: Project[];
  future: Project[];
  playJob: string;
};
export const useStore = create<State>(() => ({
  p: null!,
  assets: [],
  jobs: [],
  page: "Editor",
  modal: "",
  t: 0,
  playing: false,
  loop: false,
  muted: false,
  speed: 1,
  notice: "",
  status: "Saved",
  history: [],
  future: [],
  playJob: "",
}));
export const state = useStore.getState;
export const set = useStore.setState;
let nt: number;
export function notify(error: unknown) {
  set({ notice: String(error instanceof Error ? error.message : error) });
  clearTimeout(nt);
  nt = window.setTimeout(() => set({ notice: "" }), 5500);
}
export const show = (modal: Modal) => set({ modal, playing: false });
export const page = (page: string) => set({ page, modal: "", playing: false });
let timer: number;
let pending: Promise<void> | undefined;
let generation = 0;
export async function flush() {
  clearTimeout(timer);
  if (pending) await pending;
  const { p, status } = state();
  if (!p || status === "Saved") return;
  const sent = generation;
  set({ status: "Saving" });
  pending = api<Project>("projects", p)
    .then((result) => {
      if (p.id === state().p.id)
        set({
          p: { ...state().p, revision: result.revision },
          status: sent === generation ? "Saved" : "Unsaved",
        });
    })
    .catch((e) => {
      set({ status: "Unsaved" });
      notify(e);
      throw e;
    })
    .finally(() => {
      pending = undefined;
    });
  await pending;
  if (sent !== generation) return flush();
}
export function compatibleProject(next: Project): Project {
  if (
    next.settings.viewport &&
    next.scenes.some(
      (s) =>
        s.template !== "route" &&
        (!s.film ||
          s.projection ||
          s.environment.hdri ||
          Object.keys(s.film.surfaces || {}).length),
    )
  ) {
    return { ...next, settings: { ...next.settings, viewport: false } };
  }
  return next;
}
function apply(
  next: Project,
  history: Project[],
  future: Project[],
  time?: number,
) {
  const { t, p } = state();
  next = compatibleProject(next);
  generation++;
  set({
    p: { ...next, revision: p.revision },
    history,
    future,
    playing: false,
    t: Math.min(time ?? t, length(next) - 1 / next.settings.fps),
    status: "Unsaved",
  });
  clearTimeout(timer);
  timer = window.setTimeout(() => flush().catch(() => {}), 650);
}
export function edit(changes: Partial<Project>, t?: number) {
  const { p, history } = state();
  apply({ ...p, ...changes }, [...history.slice(-79), p], [], t);
}
export function undo(redo = false) {
  const { p, history, future } = state();
  if (redo && future.length)
    apply(future.at(-1)!, [...history, p], future.slice(0, -1));
  if (!redo && history.length)
    apply(history.at(-1)!, history.slice(0, -1), [...future, p]);
}
export const sceneIndex = () => locate(state().p, state().t);
export function patch(change: Partial<Scene>, index = sceneIndex()) {
  const { p, t } = state();
  const original = p.scenes[index];
  if (
    original.direction &&
    change.direction === undefined &&
    !change.duration_seconds
  ) {
    change.direction = { ...original.direction, review: "Draft" };
  }
  if (change.direction === null) change.projection = null;
  if (
    original.direction &&
    change.duration_seconds &&
    change.direction === undefined
  ) {
    const ratio = change.duration_seconds / original.duration_seconds;
    change.direction = {
      ...original.direction,
      review: "Draft",
      graphics: original.direction.graphics.map((g) => ({
        ...g,
        start: g.start * ratio,
        end: Math.min(g.end * ratio, change.duration_seconds!),
      })),
    };
  }
  if (original.cinematic && change.cinematic !== false) {
    if (
      change.duration_seconds &&
      change.duration_seconds !== original.duration_seconds
    ) {
      const ratio = change.duration_seconds / original.duration_seconds;
      const scale = (v: number) =>
        Math.min(change.duration_seconds!, v * ratio);
      change = {
        ...change,
        shots: original.shots.map((sh) => ({ ...sh, start: scale(sh.start) })),
        actions: original.actions?.map((a) => ({
          ...a,
          start: scale(a.start),
          end: scale(a.end),
          blend: Math.min(4, a.blend * ratio),
        })),
        tracks: original.tracks?.map((tr) => ({
          ...tr,
          keys: tr.keys.map((k) => ({ ...k, time: scale(k.time) })),
        })),
      };
    }
    if (change.shots) {
      const shots = change.shots,
        duration = change.duration_seconds ?? original.duration_seconds;
      const frames = shots.map((sh) => Math.round(sh.start * p.settings.fps));
      if (
        new Set(frames).size !== frames.length ||
        frames.some((f) => f >= Math.round(duration * p.settings.fps))
      )
        return notify("Allow at least one frame per camera cut.");
      change.shots = shots.map((sh, i) => ({
        ...sh,
        id: sh.id || id(),
        duration: (shots[i + 1]?.start ?? duration) - sh.start,
      }));
    }
  }
  if (
    !original.cinematic &&
    change.duration_seconds &&
    p.scenes[index].shots.some((sh) => sh.start >= change.duration_seconds!)
  )
    return notify("Move or remove later camera shots before trimming.");
  const scenes = p.scenes.map((s, j) =>
    j === index ? { ...s, ...change } : s,
  );
  edit(
    { scenes },
    change.duration_seconds
      ? Math.min(t, length({ ...p, scenes }, index + 1) - 1 / p.settings.fps)
      : t,
  );
}
export function seek(t: number) {
  const { p } = state();
  set({
    t: Math.max(
      0,
      Math.min(roundFrame(t, p.settings.fps), length(p) - 1 / p.settings.fps),
    ),
    playing: false,
  });
}
export function select(i: number) {
  seek(length(state().p, Math.max(0, i)));
}
export function insert(s: Scene) {
  const { p } = state(),
    i = sceneIndex() + 1,
    scenes = [...p.scenes];
  scenes.splice(i, 0, s);
  edit({ scenes }, length(p, i));
  page("Editor");
}
export function duplicate() {
  const s = state().p.scenes[sceneIndex()];
  insert({ ...s, scene_id: id(), title: s.title.slice(0, 110) + " copy" });
}
export function split() {
  const { p, t } = state(),
    i = sceneIndex(),
    s = p.scenes[i],
    cut = roundFrame(t - length(p, i), p.settings.fps),
    rem = roundFrame(s.duration_seconds - cut, p.settings.fps);
  if (s.cinematic || s.direction)
    return notify(
      "Use Shot sequence to cut cameras while preserving the animation.",
    );
  if (Math.min(cut, rem) < 0.1)
    return notify("Move the playhead inside a scene to split it.");
  const scenes = [...p.scenes];
  const later = s.shots
    .filter((x) => x.start >= cut)
    .map((x) => ({ ...x, start: x.start - cut }));
  scenes.splice(
    i,
    1,
    {
      ...s,
      duration_seconds: cut,
      shots: s.shots.filter((x) => x.start < cut),
    },
    {
      ...s,
      scene_id: id(),
      duration_seconds: rem,
      trim: s.trim + cut,
      media_offset: s.media_offset + cut,
      shots: later,
      camera: s.shots.filter((x) => x.start < cut).at(-1)?.camera || s.camera,
    },
  );
  edit({ scenes }, length(p, i) + cut);
}
export function remove() {
  const { p } = state(),
    i = sceneIndex();
  if (p.scenes.length > 1)
    edit({ scenes: p.scenes.filter((_, j) => j !== i) }, length(p, i));
  show("");
}
export function move(i: number, j: number) {
  const { p } = state();
  if (j < 0 || j >= p.scenes.length || i === j) return;
  const scenes = [...p.scenes];
  scenes.splice(j, 0, ...scenes.splice(i, 1));
  edit({ scenes }, length({ ...p, scenes }, j));
}
export function loadProject(p: Project, destination = "Editor") {
  set({
    p,
    history: [],
    future: [],
    t: p.id === "alpine-flight" && p.revision === 1 ? 2.5 : 0,
    playing: false,
    page: destination,
    modal: "",
    status: "Saved",
  });
}
export function play() {
  const { p, playing, t } = state();
  set({ playing: !playing, t: t >= length(p) - 1 / p.settings.fps ? 0 : t });
}
