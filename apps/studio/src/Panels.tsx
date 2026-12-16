import { ImportedModels } from "./Production";
import { useState, useRef, useEffect, type ReactNode } from "react";
import {
  ChartColumn,
  Clapperboard,
  ChevronDown,
  ChevronRight,
  SlidersHorizontal,
  Video,
  Sun,
  Mic,
  Layers3,
  LayoutGrid,
  Plus,
  List,
  AudioLines,
  Type,
  FileText,
  Ellipsis,
  Box,
  CodeXml,
  Globe,
  Replace,
  BookOpen,
} from "lucide-react";
import {
  api,
  previewDefaults,
  set,
  useStore,
  length,
  page,
  patch,
  locate,
  show,
  select,
  move,
  edit,
  pad,
  short,
  media,
  type Asset,
  notify,
  id,
} from "./model";
import { Icon, Input, Field, Slider, Select, Thumb, CheckBox } from "./ui";

export function Scenes() {
  const { p, t } = useStore(),
    i = locate(p, t);
  const [grid, G] = useState(false);
  const list = useRef<HTMLDivElement>(null);
  useEffect(() => {
    list.current
      ?.querySelector(".chosen")
      ?.scrollIntoView({ block: "nearest" });
  }, [i]);
  return (
    <aside className="scenes">
      <div className="bar">
        <Layers3 size={17} />
        <b>Scenes</b>
        <span className="count">{p.scenes.length}</span>
        <div className="grow" />
        <Icon label={grid ? "List view" : "Grid view"} onClick={() => G(!grid)}>
          {grid ? <List /> : <LayoutGrid />}
        </Icon>
      </div>
      <div ref={list} className={"sceneList " + (grid ? "tiles" : "")}>
        {p.scenes.map((s, j) => (
          <button
            key={s.scene_id}
            className={"scene " + (j === i ? "chosen" : "")}
            draggable
            onDragStart={(e) => e.dataTransfer.setData("scene", String(j))}
            onDragOver={(e) => e.preventDefault()}
            onDrop={(e) => {
              if (e.dataTransfer.types.includes("scene"))
                move(+e.dataTransfer.getData("scene"), j);
            }}
            onClick={() => {
              select(j);
              show("");
            }}
          >
            <span className="num">{pad(j + 1)}</span>
            <div className="thumb">
              <Thumb s={s} />
            </div>
            <div className="min-w-0">
              <strong>{s.title}</strong>
              <small>
                {short(s.duration_seconds)}
                {s.duration_seconds % 1
                  ? "." + Math.round((s.duration_seconds % 1) * 10)
                  : ""}
              </small>
            </div>
          </button>
        ))}
      </div>
      <div className="add">
        <button className="secondary w-full" onClick={() => show("New scene")}>
          <Plus />
          Add scene
        </button>
      </div>
    </aside>
  );
}
function Section({
  name,
  icon,
  children,
  closed = false,
}: {
  name: string;
  icon: ReactNode;
  children: ReactNode;
  closed?: boolean;
}) {
  const [open, O] = useState(!closed);
  return (
    <section className="group">
      <button className="fold" onClick={() => O(!open)}>
        {icon}
        <b>{name}</b>
        <div className="grow" />
        {open ? <ChevronDown /> : <ChevronRight />}
      </button>
      {open && <div className="props">{children}</div>}
    </section>
  );
}
export const options = (as: Asset[], cat: string): [string, string][] =>
  as.filter((a) => a.category === cat).map((a) => [a.id, a.name]);
export function Audio() {
  const { p, t, assets } = useStore(),
    s = p.scenes[locate(p, t)],
    a = p.timeline;
  const [report, A] = useState(""),
    [speech, B] = useState(false);
  useEffect(() => {
    api("features")
      .then((f) => B(f.speech))
      .catch(notify);
  }, []);
  useEffect(() => A(""), [s.voice]);
  async function synth() {
    try {
      const voice = await api<Asset>("narrate", { text: s.narration });
      set({ assets: await api("assets") });
      patch({ voice: voice.id, trim: 0 });
    } catch (e) {
      notify(e);
    }
  }
  const opts = options(assets, "audio");
  const track = (x: Partial<typeof a>) => edit({ timeline: { ...a, ...x } });
  return (
    <div className="stack">
      <b>Narration · {s.title}</b>
      <textarea
        placeholder="Narration for this scene"
        value={s.narration}
        onChange={(e) => patch({ narration: e.target.value })}
      />
      <Field label="Voice">
        <Select
          value={s.voice || ""}
          options={[["", "None"], ...opts]}
          onChange={(v) => patch({ voice: v || null, trim: 0 })}
        />
      </Field>
      {s.voice && <audio className="w-full" controls src={media(s.voice)} />}
      {s.voice && (
        <button
          className="secondary"
          onClick={() =>
            api("analyse/" + s.voice)
              .then((r) =>
                A(
                  r.lufs +
                    " LUFS · " +
                    r.silence +
                    " s of silence in " +
                    r.gaps +
                    " gaps",
                ),
              )
              .catch(notify)
          }
        >
          Measure loudness & silence
        </button>
      )}
      {report && <p>{report}</p>}
      {speech && s.narration && (
        <button className="secondary" onClick={synth}>
          Generate local scratch voice
        </button>
      )}
      <Field label="Trim start">
        <Input
          label="Trim start"
          value={s.trim}
          numeric
          min={0}
          max={7200}
          change={(v) => patch({ trim: +v })}
          unit="s"
        />
      </Field>
      <div className="flex gap-2">
        <button className="secondary grow" onClick={() => show("Record")}>
          <Mic />
          Record
        </button>
        <button className="secondary grow" onClick={() => show("Import asset")}>
          Import
        </button>
      </div>
      <hr />
      <b>Project mix</b>
      <Field label="Voice level">
        <Slider
          label="Voice level"
          value={Math.round(a.voice_gain * 100)}
          change={(v) => track({ voice_gain: v / 100 })}
          unit="%"
        />
      </Field>
      <Field label="Music">
        <Select
          value={a.music || ""}
          options={[["", "None"], ...opts]}
          onChange={(v) => track({ music: v || null })}
        />
      </Field>
      <Field label="Music level">
        <Slider
          label="Music level"
          value={Math.round(a.music_gain * 100)}
          change={(v) => track({ music_gain: v / 100 })}
          unit="%"
        />
      </Field>
      <CheckBox
        checked={a.duck}
        label="Duck music under narration"
        change={(duck) => track({ duck })}
      />
      <CheckBox
        checked={a.normalize}
        label="Normalize voice on export"
        change={(normalize) => track({ normalize })}
      />
      <CheckBox
        checked={a.denoise}
        label="Reduce noise on export"
        change={(denoise) => track({ denoise })}
      />
    </div>
  );
}
const modes = [
  "Tracking shot",
  "Dolly in",
  "Dolly out",
  "Pan left",
  "Pan right",
  "Static",
  "Close-up",
];
export function Inspector() {
  const { p, t, assets } = useStore(),
    i = locate(p, t),
    s = p.scenes[i],
    active = s.cinematic
      ? s.shots.filter((sh) => sh.start <= t - length(p, i) + 1e-7).at(-1)
      : undefined,
    cam = active?.camera || s.camera,
    entry = s.environment.water_entry,
    light = s.lighting;
  const cameraEdit = (camera: typeof cam) =>
    active
      ? patch({
          shots: s.shots.map((sh) => (sh === active ? { ...sh, camera } : sh)),
        })
      : patch({ camera });
  const views = s.cinematic
    ? [
        ...modes,
        "Orbit",
        "Aerial",
        "Establishing",
        "Medium",
        "Wide",
        "Top down",
        "Low angle",
        "Over shoulder",
      ]
    : [...modes, "Orbit", "Aerial"];
  const is3d = [
    "aircraft",
    "vehicle",
    "character",
    "model",
    "engineering",
  ].includes(s.template);
  async function still() {
    const frame = Math.max(0, Math.round((t - length(p, i)) * p.settings.fps));
    try {
      await api("jobs", {
        project: {
          ...p,
          settings: {
            ...p.settings,
            profile: "Preview",
            ...previewDefaults(p),
          },
        },
        scene_id: s.scene_id,
        first: frame,
        last: frame,
      });
      page("Renders");
    } catch (e) {
      notify(e);
    }
  }
  const [menu, M] = useState(false);
  const obj = s.objects[0],
    person = p.characters.find((c) => c.id === obj?.asset_id);
  const element = (asset_id: string, animation: string) =>
    patch({
      ...(s.cinematic && obj && animation !== obj.animation
        ? {
            actions: s.actions?.filter((a) => a.target !== obj.id),
            tracks: s.tracks?.filter((tr) => tr.target !== obj.id),
          }
        : {}),
      objects: [
        {
          ...obj,
          id: obj?.id || id(),
          asset_id,
          position: obj?.position || [0, 0, s.template === "aircraft" ? 4 : 0],
          animation,
        },
        ...s.objects.slice(1),
      ],
    });
  return (
    <aside className="inspector">
      <div className="bar relative">
        <SlidersHorizontal size={17} />
        <b>Inspector</b>
        <div className="grow" />
        <Icon label="Inspector options" onClick={() => M(!menu)}>
          <Ellipsis />
        </Icon>
        {menu && (
          <>
            <div className="fixed inset-0 z-20" onClick={() => M(false)} />
            <div className="popover">
              <button onClick={still}>Render current frame</button>
              {(
                [
                  "Replace visual",
                  "Instructions",
                  "References",
                  "Audio",
                ] as const
              ).map((m) => (
                <button
                  key={m}
                  onClick={() => {
                    M(false);
                    show(m);
                  }}
                >
                  {m}
                </button>
              ))}
              <button
                onClick={() => {
                  M(false);
                  patch({
                    camera: { preset: "Tracking shot", focal_length_mm: 50 },
                    lighting: { preset: "Golden hour", intensity: 100 },
                  });
                }}
              >
                Reset camera & light
              </button>
            </div>
          </>
        )}
      </div>
      <div className="overflow-auto flex-1">
        <Section name="Scene" icon={<Clapperboard />}>
          <Field label="Name">
            <Input
              value={s.title}
              change={(v) => patch({ title: v })}
              label="Scene name"
            />
          </Field>
          <Field label="Duration">
            <Input
              label="Duration"
              numeric
              value={s.duration_seconds}
              change={(v) => patch({ duration_seconds: +v })}
              unit="sec"
            />
          </Field>
          <Field label="Type">
            <Select
              value={s.classification}
              label="Classification"
              onChange={(v) => {
                if (
                  v === "Verified event" &&
                  !p.sources.some((x) => x.verified && s.sources.includes(x.id))
                ) {
                  notify("Link a verified source first.");
                  show("References");
                  return;
                }
                patch({ classification: v });
              }}
              options={[
                "Illustrative",
                "Reconstruction",
                "Speculative",
                "Verified event",
              ]}
            />
          </Field>
        </Section>
        {is3d && (
          <Section name="3D scene" icon={<Box />}>
            {!s.cinematic && (
              <button
                className="secondary"
                onClick={() =>
                  patch({
                    cinematic: true,
                    objects: obj
                      ? s.objects
                      : [
                          {
                            id: id(),
                            asset_id: s.asset_id || s.template,
                            animation:
                              {
                                character: "stand",
                                vehicle: "drive",
                                aircraft: "bank",
                              }[s.template] || "static",
                            position: [0, 0, 0],
                          },
                        ],
                  })
                }
              >
                Enable cinematic 3D
              </button>
            )}
            {s.cinematic && <ImportedModels scene={s} />}
            {s.cinematic && !s.world && s.template === "vehicle" && (
              <Field label="Vehicle">
                <Select
                  label="Vehicle"
                  value={obj?.asset_id || "vehicle"}
                  options={[
                    ["vehicle", "Car"],
                    ["ship", "Ship"],
                    ["truck", "Truck"],
                    ...options(assets, "model"),
                  ]}
                  onChange={(v) =>
                    element(
                      v,
                      entry?.target === obj?.id && obj
                        ? obj.animation
                        : "drive",
                    )
                  }
                />
              </Field>
            )}
            {s.cinematic && (
              <Field label="World light">
                <Select
                  options={[["", "Procedural"], ...options(assets, "texture")]}
                  value={s.environment.hdri || ""}
                  onChange={(v) =>
                    patch({
                      environment: { ...s.environment, hdri: v || null },
                    })
                  }
                />
              </Field>
            )}
            <Field label="Environment">
              <Select
                options={[
                  "mountains",
                  "airport",
                  "studio",
                  "office",
                  "road",
                  "ocean",
                  ...(s.cinematic
                    ? [
                        "estuary",
                        "corridor",
                        "residential",
                        "hangar",
                        "industrial",
                        "tunnel",
                        "desert",
                        "relief",
                        "powerhouse",
                        "section",
                        "hoist",
                        "gallery",
                        "service_lift",
                      ]
                    : []),
                ]}
                value={s.environment.preset}
                onChange={(preset) =>
                  patch({
                    environment: {
                      ...s.environment,
                      preset,
                      water_entry: preset === "estuary" ? entry : undefined,
                    },
                  })
                }
              />
            </Field>
            {s.cinematic && s.environment.preset === "estuary" && (
              <Field label="Water entry">
                <Select
                  label="Water entry"
                  options={[
                    ["", "None"],
                    ...(s.tracks || [])
                      .filter(
                        (tr) =>
                          tr.channel === "location" && tr.target !== "set",
                      )
                      .map((tr) => [tr.target, tr.target] as [string, string]),
                  ]}
                  value={entry?.target || ""}
                  onChange={(target) =>
                    patch({
                      environment: {
                        ...s.environment,
                        water_entry: target
                          ? {
                              time: s.duration_seconds / 2,
                              beam: 4,
                              ...entry,
                              target,
                            }
                          : undefined,
                      },
                    })
                  }
                />
              </Field>
            )}
            {entry && (
              <Field label="Contact frame">
                <Slider
                  label="Contact frame"
                  value={Math.round(entry.time * p.settings.fps)}
                  max={Math.round(s.duration_seconds * p.settings.fps) - 1}
                  change={(frame) =>
                    patch({
                      environment: {
                        ...s.environment,
                        water_entry: { ...entry, time: frame / p.settings.fps },
                      },
                    })
                  }
                />
              </Field>
            )}
            <Field label="Atmosphere">
              <Select
                options={["clear", "fog", "clouds"]}
                value={s.environment.weather}
                onChange={(weather) =>
                  patch({ environment: { ...s.environment, weather } })
                }
              />
            </Field>
            {s.template === "character" && (
              <>
                <Field label="Character">
                  <Select
                    options={[
                      ["character", "Default"],
                      ...p.characters.map(
                        (c) => [c.id, c.name] as [string, string],
                      ),
                    ]}
                    value={obj?.asset_id || "character"}
                    onChange={(v) => element(v, obj?.animation || "wave")}
                  />
                </Field>
                {person && (
                  <Field label="Coat">
                    <input
                      type="color"
                      value={person.coat}
                      onChange={(e) =>
                        edit({
                          characters: p.characters.map((c) =>
                            c.id === person.id
                              ? { ...c, coat: e.target.value }
                              : c,
                          ),
                        })
                      }
                    />
                  </Field>
                )}
                <button
                  className="secondary"
                  onClick={() => {
                    const name = "Actor " + (p.characters.length + 1);
                    const actor = {
                      id: id(),
                      name,
                      hat: false,
                      coat: "#346572",
                      height: 1.78,
                      skin: "#a97458",
                    };
                    edit({ characters: [...p.characters, actor] });
                    element(actor.id, obj?.animation || "wave");
                  }}
                >
                  + New character
                </button>
              </>
            )}
            {s.cinematic &&
              s.template === "character" &&
              obj &&
              options(assets, "animation").length > 0 && (
                <Field label="BVH motion">
                  <Select
                    options={[
                      ["", "Procedural"],
                      ...options(assets, "animation"),
                    ]}
                    value={obj.clip_id || ""}
                    onChange={(v) =>
                      patch({
                        objects: [
                          { ...obj, clip_id: v || undefined },
                          ...s.objects.slice(1),
                        ],
                        actions: s.actions?.filter((a) => a.target !== obj.id),
                        tracks: s.tracks?.filter((tr) => tr.target !== obj.id),
                      })
                    }
                  />
                </Field>
              )}
            {s.cinematic && s.actions?.length
              ? s.actions.map((action, index) => (
                  <Field key={index} label={action.start.toFixed(1) + " s"}>
                    <Select
                      value={action.kind}
                      options={[
                        "stand",
                        "walk",
                        "sit",
                        "rise",
                        "look",
                        "point",
                        "hold",
                        "reach",
                        "turn",
                        "wave",
                      ]}
                      onChange={(v) =>
                        patch({
                          actions: s.actions?.map((a) =>
                            a === action
                              ? {
                                  ...a,
                                  kind: v,
                                  ...(v === "walk"
                                    ? { distance: action.end - action.start }
                                    : {}),
                                }
                              : a,
                          ),
                        })
                      }
                    />
                  </Field>
                ))
              : !obj?.clip_id &&
                !obj?.performance && (
                  <Field label="Action">
                    <Select
                      value={
                        obj?.animation ||
                        {
                          aircraft: "bank",
                          vehicle: "drive",
                          character: "wave",
                        }[s.template] ||
                        "orbit"
                      }
                      options={[
                        "static",
                        "orbit",
                        ...({
                          engineering: ["explode"],
                          aircraft: [
                            "bank",
                            "taxi",
                            "cruise",
                            ...(s.cinematic ? ["takeoff"] : []),
                          ],
                          character: s.cinematic
                            ? [
                                "walk",
                                "sit",
                                "stand",
                                "rise",
                                "look",
                                "reach",
                                "hold",
                                "point",
                                "turn",
                                "wave",
                              ]
                            : ["walk", "run", "wave"],
                          vehicle: ["drive"],
                        }[s.template] || []),
                      ]}
                      onChange={(v) =>
                        element(obj?.asset_id || s.asset_id || s.template, v)
                      }
                    />
                  </Field>
                )}
          </Section>
        )}
        {s.template === "route" && (
          <Section name="Route" icon={<Globe />}>
            <Field label="Theme">
              <Select
                options={["Midnight", "Blueprint", "Paper"]}
                value={s.theme}
                onChange={(theme) => patch({ theme })}
              />
            </Field>
            <Field label="GeoJSON">
              <Select
                options={[["", "Grid"], ...options(assets, "map")]}
                value={s.asset_id || ""}
                onChange={(k) => patch({ asset_id: k || null })}
              />
            </Field>
            <button className="secondary" onClick={() => show("Instructions")}>
              Edit coordinates
            </button>
          </Section>
        )}
        {s.template === "chart" && (
          <Section name="Chart" icon={<ChartColumn />}>
            <Field label="Style">
              <Select
                options={["Bars", "Line", "Counter"]}
                value={s.chart}
                onChange={(chart) => patch({ chart })}
              />
            </Field>
            <Field label="Values">
              <Input
                label="Values"
                value={s.values.join(", ")}
                change={(v) => {
                  const values = v.split(",").map(Number);
                  if (
                    values.length > 12 ||
                    values.some((x) => !Number.isFinite(x) || x < 0 || x > 1e9)
                  )
                    return notify(
                      "Use 1–12 positive numbers separated by commas.",
                    );
                  patch({
                    values,
                    labels: values.length === s.labels.length ? s.labels : [],
                  });
                }}
              />
            </Field>
            <Field label="Labels">
              <Input
                label="Labels"
                empty
                value={s.labels.join(", ")}
                change={(v) => {
                  const labels = v ? v.split(",").map((k) => k.trim()) : [];
                  if (
                    labels.length &&
                    (labels.length !== s.values.length ||
                      labels.some((x) => x.length > 16))
                  )
                    return notify("Provide one short label per value.");
                  patch({ labels });
                }}
              />
            </Field>
            <small>
              Example data. Replace with sourced values before publishing.
            </small>
          </Section>
        )}
        {!["route", "title", "chart"].includes(s.template) && (
          <>
            <Section name="Camera" icon={<Video />}>
              <Field label="Movement">
                <Select
                  label="Camera movement"
                  value={cam.preset}
                  options={is3d ? views : modes}
                  onChange={(preset) =>
                    cameraEdit({
                      ...cam,
                      preset,
                      position: null,
                      end_position: null,
                    })
                  }
                />
              </Field>
              <Field label="Focal length">
                <Slider
                  label="Focal length"
                  value={cam.focal_length_mm}
                  min={18}
                  max={120}
                  change={(v) => cameraEdit({ ...cam, focal_length_mm: v })}
                  unit=" mm"
                />
              </Field>
              {is3d && (
                <Field label="Aperture">
                  <Slider
                    label="Aperture"
                    value={cam.aperture || 0}
                    max={22}
                    change={(v) => cameraEdit({ ...cam, aperture: v })}
                  />
                </Field>
              )}
            </Section>
            <Section name="Lighting" icon={<Sun />}>
              <Field label="Preset">
                <Select
                  label="Lighting preset"
                  value={light.preset}
                  options={[
                    "Golden hour",
                    "Daylight",
                    "Cool dusk",
                    "Low key",
                    "Overcast",
                    "Moonlight",
                    "Studio",
                    ...(s.cinematic
                      ? ["Industrial", "Hangar", "Night exterior", "Volumetric"]
                      : []),
                  ]}
                  onChange={(preset) =>
                    patch({ lighting: { ...light, preset } })
                  }
                />
              </Field>
              <Field label="Intensity">
                <Slider
                  label="Intensity"
                  min={10}
                  max={180}
                  value={light.intensity}
                  unit="%"
                  change={(v) =>
                    patch({ lighting: { ...light, intensity: v } })
                  }
                />
              </Field>
            </Section>
          </>
        )}
        <Section name="Audio" icon={<AudioLines />} closed>
          <Audio />
        </Section>
        <Section name="Text & transitions" icon={<Type />} closed>
          <textarea
            placeholder="Lower third"
            value={s.overlay}
            maxLength={300}
            onChange={(e) => patch({ overlay: e.target.value })}
          />
          <Field label="Transition">
            <Select
              value={s.transition}
              options={["Cut", "Fade"]}
              onChange={(transition) => patch({ transition })}
            />
          </Field>
        </Section>
        {!["title", "chart", "route"].includes(s.template) && (
          <Section name="Shot sequence" icon={<Video />} closed>
            {s.shots.map((sh, k) => (
              <div className="row" key={sh.start}>
                <span>{sh.start.toFixed(2)}s</span>
                <Select
                  value={sh.camera.preset}
                  options={is3d ? views : modes}
                  onChange={(v) =>
                    patch({
                      shots: s.shots.map((a, j) =>
                        j === k
                          ? {
                              ...a,
                              camera: {
                                ...a.camera,
                                preset: v,
                                position: null,
                                end_position: null,
                              },
                            }
                          : a,
                      ),
                    })
                  }
                />
                <button
                  aria-label="Remove shot"
                  onClick={() =>
                    patch({ shots: s.shots.filter((_, j) => j !== k) })
                  }
                >
                  ×
                </button>
              </div>
            ))}
            <button
              className="secondary"
              onClick={() => {
                const start =
                  Math.round((t - length(p, i)) * p.settings.fps) /
                  p.settings.fps;
                if (
                  start <= 0 ||
                  start >= s.duration_seconds ||
                  s.shots.some((x) => x.start === start)
                )
                  return notify(
                    "Move inside the scene to a new shot position.",
                  );
                patch({
                  shots: [...s.shots, { start, camera: { ...cam } }].sort(
                    (a, b) => a.start - b.start,
                  ),
                });
              }}
            >
              Add shot at playhead
            </button>
          </Section>
        )}
        <Section name="Scene details" icon={<FileText />} closed>
          <textarea
            placeholder="Visual purpose"
            value={s.purpose}
            onChange={(e) => patch({ purpose: e.target.value })}
          />
          <button className="secondary" onClick={() => show("Replace visual")}>
            <Replace /> Replace visual
          </button>
          <button className="secondary" onClick={() => show("References")}>
            <BookOpen /> Sources
          </button>
          <button className="secondary" onClick={() => show("Instructions")}>
            <CodeXml /> Instructions
          </button>
        </Section>
      </div>
    </aside>
  );
}
