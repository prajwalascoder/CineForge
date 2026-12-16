import { useState } from "react";
import { Box, Globe2, RotateCcw } from "lucide-react";
import { api, media, notify, useStore, type Project } from "./model";
import { Field, Select } from "./ui";
import { ReferencePicker, type Analysis } from "./ModelReferences";

type XYZ = [number, number, number];
type Revision = {
  dimensions?: XYZ | null;
  position?: XYZ | null;
  yaw?: number | null;
  material?: string | null;
  color?: string | null;
  asset_id?: string | null;
  references?: string[];
};
type Controls = {
  seed: number;
  period: string;
  place: string;
  water_level: number;
  detail: string;
  references: string[];
};
export type WorldRequest = Partial<Controls> & {
  edits?: Record<string, Revision>;
};
type ModelSpec = {
  id: string;
  subject: string;
  kind: string;
  asset_id: string | null;
  dimensions: XYZ | null;
  position: XYZ;
  yaw: number;
  material: string;
  color: string;
  structure: string[];
  animations: string[];
  environments: string[];
  relationship: string;
  triangles_estimate: number;
  detail: string;
  method: string;
  confidence: number;
  uncertainty: string[];
  references: string[];
  editable: boolean;
};
export type WorldPlan = Controls & {
  regions: { id: string; kind: string; origin: XYZ; links: string[] }[];
  objects: ModelSpec[];
  warnings: string[];
};

export function revise(input: WorldRequest, id: string, changes?: Revision) {
  const edits = { ...input.edits };
  if (changes) {
    const edit = { ...edits[id], ...changes };
    if (edit.asset_id) {
      delete edit.dimensions;
      delete edit.color;
      delete edit.material;
    }
    edits[id] = edit;
  } else delete edits[id];
  return { ...input, edits };
}

type EditorProps = {
  request: WorldRequest;
  set: (input: WorldRequest) => void;
  references: Analysis[];
};

export function WorldSettings({
  request,
  change,
  references,
  world,
}: {
  request?: WorldRequest;
  change: (value?: WorldRequest) => void;
  references: Analysis[];
  world?: WorldPlan | null;
}) {
  const settings = { ...world, ...request };
  return (
    <div className="worldSettings" onChange={(e) => e.stopPropagation()}>
      <label className="row">
        <Globe2 size={17} />
        <b className="grow">World settings</b>
        <input
          aria-label="Enable world planning"
          type="checkbox"
          checked={!!request}
          onChange={(e) => change(e.target.checked ? {} : undefined)}
        />
      </label>
      {request && (
        <div className="stack">
          <p>
            Build an illustrative world. Place and period guide review and
            require independent verification.
          </p>
          <div className="directorOptions">
            <Field label="Place">
              <input
                value={settings.place ?? ""}
                maxLength={100}
                onChange={(e) => change({ ...request, place: e.target.value })}
              />
            </Field>
            <Field label="Period">
              <input
                value={settings.period ?? ""}
                maxLength={100}
                onChange={(e) => change({ ...request, period: e.target.value })}
              />
            </Field>
            <Field label="World seed">
              <input
                type="number"
                min={0}
                max={2147483647}
                step="1"
                value={settings.seed ?? 42}
                onChange={(e) =>
                  change({ ...request, seed: Number(e.target.value) })
                }
              />
            </Field>
            <Field label="World detail">
              <Select
                value={settings.detail ?? "auto"}
                onChange={(detail) => change({ ...request, detail })}
                options={[
                  ["auto", "Automatic"],
                  ["proxy", "Proxy"],
                  ["full", "Full detail"],
                ]}
              />
            </Field>
            <Field label="Cave water (m)">
              <input
                type="number"
                min="1.15"
                max="1.5"
                step=".01"
                value={settings.water_level ?? 1.35}
                onChange={(e) =>
                  change({ ...request, water_level: Number(e.target.value) })
                }
              />
            </Field>
          </div>
          <p>
            Link sources here for context. Assign a study to a specific object
            to use its measurements.
          </p>
          <ReferencePicker
            list={references}
            ids={settings.references ?? []}
            update={(refs) => change({ ...request, references: refs })}
          />
        </div>
      )}
    </div>
  );
}

function Axes({
  name,
  value,
  update,
}: {
  name: string;
  value: XYZ;
  update: (v: XYZ) => void;
}) {
  return (
    <div className="directorOptions axes">
      {value.map((v, i) => (
        <Field key={i} label={name + " " + "XYZ"[i] + " (m)"}>
          <input
            type="number"
            step="any"
            value={v}
            onChange={(e) => {
              const next: XYZ = [...value];
              next[i] = Number(e.target.value);
              update(next);
            }}
          />
        </Field>
      ))}
    </div>
  );
}

const buildable = new Set([
  "cf_arcade",
  "cf_bridge",
  "cf_tower",
  "cf_helix",
  "cf_bench",
  "cf_suite",
]);

// Display proposed metric footprints in the same XY plane used by preflight.
// Collision decisions stay in the planner, including height and replacement meshes.
function Footprints({
  world,
  request,
}: {
  world: WorldPlan;
  request: WorldRequest;
}) {
  const shapes = world.objects.flatMap((object, i) => {
    const revision = request.edits?.[object.id];
    const size = revision?.dimensions ?? object.dimensions;
    if (!object.editable || !size || size[0] <= 0 || size[1] <= 0) return [];
    const [x, y] = revision?.position ?? object.position;
    const angle = revision?.yaw ?? object.yaw;
    const a = Math.abs(Math.sin((angle * Math.PI) / 180));
    const b = Math.abs(Math.cos((angle * Math.PI) / 180));
    return [
      {
        id: object.id,
        index: i + 1,
        x,
        y,
        angle,
        color: revision?.color ?? object.color,
        width: size[0],
        depth: size[1],
        dx: (b * size[0] + a * size[1]) / 2,
        dy: (a * size[0] + b * size[1]) / 2,
      },
    ];
  });
  if (shapes.length < 2) return null;
  const x0 = Math.min(...shapes.map((s) => s.x - s.dx)),
    x1 = Math.max(...shapes.map((s) => s.x + s.dx));
  const y0 = Math.min(...shapes.map((s) => s.y - s.dy)),
    y1 = Math.max(...shapes.map((s) => s.y + s.dy));
  const scale = Math.min(410 / (x1 - x0), 122 / (y1 - y0));
  return (
    <figure className="footprints">
      <svg
        viewBox="0 0 440 150"
        role="img"
        aria-label="Proposed footprints from above"
      >
        {shapes.map((s) => (
          <g
            key={s.id}
            transform={
              "translate(" +
              (220 + scale * (s.x - (x0 + x1) / 2)) +
              " " +
              (75 - scale * (s.y - (y0 + y1) / 2)) +
              ")"
            }
          >
            <title>
              {s.id} · {s.width} × {s.depth} m
            </title>
            <rect
              transform={"rotate(" + -s.angle + ")"}
              x={(-s.width * scale) / 2}
              y={(-s.depth * scale) / 2}
              width={s.width * scale}
              height={s.depth * scale}
              fill={s.color}
              fillOpacity={0.4}
              stroke={s.color}
            />
            <text textAnchor="middle" y="4" fill="white">
              {s.index}
            </text>
          </g>
        ))}
      </svg>
      <figcaption>
        Plan view · {(x1 - x0).toFixed(1)} × {(y1 - y0).toFixed(1)} m · +Y up
      </figcaption>
    </figure>
  );
}
function ObjectEditor({
  object: o,
  project,
  request,
  set,
  references,
  dirty,
  sequence,
}: EditorProps & {
  object: ModelSpec;
  project: Project;
  dirty: boolean;
  sequence?: number;
}) {
  const assets = useStore((s) => s.assets);
  const [building, pending] = useState(false);
  const revision = request.edits?.[o.id] ?? {};
  const apply = (edit: Revision) => set(revise(request, o.id, edit));
  const scene = project.scenes.find((s) =>
    s.objects.some((x) => x.id === o.id && buildable.has(x.asset_id)),
  );
  const models = assets.filter(
    (a) =>
      a.approved &&
      !["rejected", "placeholder"].includes(a.production_class || "") &&
      a.category === "model",
  );
  const source = revision.asset_id ?? "";
  const resolved = models.find((a) => a.id === o.asset_id);
  const material = revision.material ?? o.material;
  const dimensions = revision.dimensions ?? o.dimensions;
  async function build() {
    pending(true);
    try {
      await api("models/build", {
        project,
        scene_id: scene?.scene_id,
        object_id: o.id,
      });
      notify("Queued geometry and preview. Check progress here or in Renders.");
    } catch (e) {
      notify(e);
    } finally {
      pending(false);
    }
  }
  return (
    <details className="objectControls">
      <summary>
        <span
          className="swatch"
          style={{ background: revision.color ?? o.color }}
        />
        <b>
          {sequence && sequence + ". "}
          {o.subject}
        </b>{" "}
        · {o.method} · {Math.round(o.confidence * 100)}% confidence
      </summary>
      <div className="stack">
        <p>
          {o.kind} · {o.id} · {o.detail} ·{" "}
          {o.triangles_estimate.toLocaleString()} estimated triangles
          <br />
          {[o.relationship, ...o.structure, ...o.animations, ...o.environments]
            .filter(Boolean)
            .join(" · ")}
        </p>
        {o.uncertainty.map((u, i) => (
          <p key={i} className="requirement unresolved">
            {u}
          </p>
        ))}
        {o.kind === "human" && o.environments.includes("cave") && (
          <Field label="Diver performance">
            <Select
              value={source}
              options={[
                ["", "Automatic · reviewed suit or legacy preview"],
                ...assets
                  .filter(
                    (a) =>
                      a.category === "model" &&
                      a.tags.includes("field-suit") &&
                      a.bones?.length === 163 &&
                      a.skin_audit?.status === "pass" &&
                      !["rejected", "placeholder"].includes(
                        a.production_class || "",
                      ),
                  )
                  .map((a): [string, string] => [
                    a.id,
                    a.name + " · fitted swim · " + a.id.slice(0, 6),
                  ]),
              ]}
              onChange={(asset_id) => apply({ asset_id: asset_id || null })}
            />
          </Field>
        )}
        {!o.editable ? (
          <p>
            {dimensions
              ? dimensions.join(" × ") + " m"
              : "Dimensions unconfirmed"}{" "}
            · {o.material} · Position {o.position.join(", ")} m. This subject
            uses a fixed stage or motion rig.
          </p>
        ) : (
          <>
            <Field label="Model source">
              <Select
                value={source}
                options={[
                  ["", "Automatic · reuse or generate"],
                  ...models.map(
                    (a) =>
                      [a.id, a.name + " · " + a.id.slice(0, 6)] as [
                        string,
                        string,
                      ],
                  ),
                ]}
                onChange={(asset_id) => apply({ asset_id: asset_id || null })}
              />
            </Field>
            {!source && resolved && (
              <p>
                Using {resolved.name} · {resolved.id.slice(0, 12)}. Edits
                trigger a new search.
              </p>
            )}
            {source ? (
              <>
                <img
                  className="liveFrame"
                  src={media(source, true)}
                  alt="Replacement preview"
                />
                <p>
                  Library models retain their original materials and dimensions.
                </p>
              </>
            ) : (
              <>
                {dimensions && (
                  <Axes
                    name="Size"
                    value={dimensions}
                    update={(dimensions) => apply({ dimensions })}
                  />
                )}
                <div className="directorOptions">
                  <Field label="Surface">
                    <Select
                      value={material}
                      options={[
                        ...new Set([
                          o.material,
                          "stone",
                          "timber",
                          "concrete",
                          "metal",
                          "glass",
                        ]),
                      ]}
                      onChange={(material) =>
                        apply({
                          material:
                            material === o.material && resolved
                              ? null
                              : material,
                        })
                      }
                    />
                  </Field>
                  <Field label="Base colour">
                    <input
                      type="color"
                      value={revision.color ?? o.color}
                      onChange={(e) => apply({ color: e.target.value })}
                    />
                  </Field>
                </div>
                <p>
                  Link a measured study to apply estimated dimensions and
                  colour. Manual object values take priority.
                </p>
                <ReferencePicker
                  list={references}
                  ids={revision.references ?? o.references}
                  update={(references) => apply({ references })}
                />
              </>
            )}
            <Axes
              name="Position"
              value={revision.position ?? o.position}
              update={(position) => apply({ position })}
            />
            <Field label="Yaw (degrees)">
              <input
                className="textinput"
                type="number"
                min="-360"
                max="360"
                step="any"
                value={revision.yaw ?? o.yaw}
                onChange={(e) => apply({ yaw: Number(e.target.value) })}
              />
            </Field>
            <div className="row">
              {scene && !source && (
                <button
                  type="button"
                  className="secondary"
                  disabled={dirty || building}
                  onClick={build}
                >
                  <Box />
                  Build reusable model
                </button>
              )}
              {request.edits?.[o.id] && (
                <button
                  type="button"
                  className="filelink"
                  onClick={() => set(revise(request, o.id))}
                >
                  <RotateCcw />
                  Reset object
                </button>
              )}
            </div>
          </>
        )}
      </div>
    </details>
  );
}

export function WorldInspector({
  world,
  project,
  dirty,
  regenerate,
  ...props
}: EditorProps & {
  world: WorldPlan;
  project: Project;
  dirty: boolean;
  regenerate: () => void;
}) {
  return (
    <section className="board worldInspector" aria-label="World plan">
      <div className="row">
        <b className="grow">World plan</b>
        <small>Illustrative · seed {world.seed}</small>
      </div>
      <p>
        {world.objects.length}{" "}
        {world.objects.length === 1 ? "object" : "objects"} ·{" "}
        {world.regions.length}{" "}
        {world.regions.length === 1 ? "region" : "regions"} · {world.detail}{" "}
        detail. Confidence reflects the modelling choice. Historical accuracy
        and visual quality require review.
      </p>
      {world.warnings.map((w, i) => (
        <p className="requirement unresolved" key={i}>
          {w}
        </p>
      ))}
      <details>
        <summary>Region connections</summary>
        {world.regions.map((region) => (
          <p key={region.id}>
            <b>{region.id}</b> · {region.kind} · {region.origin.join(", ")} m{" "}
            {region.links.length ? "→ " + region.links.join(", ") : ""}
          </p>
        ))}
      </details>
      <Footprints world={world} request={props.request} />
      {world.objects.map((o, i) => (
        <ObjectEditor
          key={o.id}
          sequence={world.objects.length > 1 ? i + 1 : undefined}
          object={o}
          project={project}
          dirty={dirty}
          {...props}
        />
      ))}
      <p>
        Regenerate to validate edits in a new project. The current project stays
        intact.
      </p>
      <button type="button" className="secondary" onClick={regenerate}>
        <RotateCcw />
        Regenerate world
      </button>
    </section>
  );
}
