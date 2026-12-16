import { useState } from "react";
import {
  api,
  deliveryFor,
  patch,
  productionLabels,
  useStore,
  type Asset,
  type Project,
  type MotionLayer,
  type Scene,
  type Thing,
} from "./model";
import { Field, Input, Select } from "./ui";

type Report = {
  technical_eligibility: boolean;
  blockers: string[];
  shots: {
    scene: string;
    shot: string;
    entity: string;
    asset: string;
    tier: string;
    actual: string;
    production_class: string;
  }[];
};

export function ProductionCheck({
  project,
  sceneId,
  disabled,
}: {
  project: Project;
  sceneId?: string;
  disabled?: boolean;
}) {
  const assets = useStore((s) => s.assets);
  const [busy, wait] = useState(false);
  const [last, save] = useState<{
    key: string;
    assets: Asset[];
    report?: Report;
    error?: string;
  }>();
  const key = JSON.stringify([project, sceneId]);
  const current =
    last?.key === key && last.assets === assets && !disabled ? last : undefined;
  const report = current?.report;
  const intent = deliveryFor(project.settings);
  const run = async () => {
    wait(true);
    save(undefined);
    try {
      const report = await api<Report>("production-check", {
        project,
        scene_id: sceneId,
      });
      save({ key, assets, report });
    } catch (e) {
      save({ key, assets, error: String(e) });
    } finally {
      wait(false);
    }
  };
  return (
    <section className="productionCheck">
      <p>
        {intent === "production"
          ? "Production export · strict checks enforced"
          : intent === "study"
            ? "Illustrative export · study only"
            : "Preview only · layout and motion"}
        . Human visual approval pending.
      </p>
      <button
        className="secondary"
        disabled={busy || disabled}
        type="button"
        onClick={run}
      >
        {busy ? "Checking…" : "Check production eligibility"}
      </button>
      <div role="status">
        {current?.error && <p className="attention">{current.error}</p>}
        {report && (
          <>
            <p className={report.technical_eligibility ? "ok" : "attention"}>
              {report.technical_eligibility
                ? "Technical checks passed. Inspect rendered frames and continuous motion."
                : "Production blocked"}
            </p>
            {report.blockers.length > 0 && (
              <ul>
                {report.blockers.map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
            )}
            {report.shots.length > 0 && (
              <details>
                <summary>
                  Inspect shot requirements · {report.shots.length}
                </summary>
                {report.shots.map((shot, i) => (
                  <p key={i}>
                    {shot.scene} / {shot.shot} / {shot.entity} · {shot.asset}
                    <br />
                    {productionLabels[shot.production_class]} · {shot.actual} ·
                    requires {shot.tier}
                  </p>
                ))}
              </details>
            )}
          </>
        )}
      </div>
    </section>
  );
}

export function rigReady(
  a: Pick<
    Asset,
    "skeleton" | "bones" | "rig_issues" | "skin_audit" | "production_class"
  >,
) {
  return Boolean(
    a.skeleton === "humanoid" &&
    a.bones?.length &&
    !a.rig_issues?.length &&
    a.skin_audit?.status !== "failed" &&
    !["rejected", "placeholder"].includes(a.production_class || ""),
  );
}

function choices(models: Asset[], id: string) {
  return models
    .filter((a) => a.id !== id)
    .map(
      (a) =>
        [
          a.id,
          a.name + " · " + productionLabels[a.production_class || "preview"],
        ] as [string, string],
    );
}

export function ImportedModels({ scene }: { scene: Scene }) {
  const assets = useStore((s) => s.assets);
  const models = assets.filter(
    (a) =>
      a.category === "model" &&
      a.approved &&
      !["rejected", "placeholder"].includes(a.production_class || ""),
  );
  const clips = assets.filter(
    (a) =>
      a.animations?.length && a.commercial_use === "allowed" && rigReady(a),
  );
  return (
    <>
      {scene.objects.map((obj) => {
        const asset = assets.find(
          (a) => a.id === obj.asset_id && a.category === "model",
        );
        if (!asset) return null;
        const source = assets.find((a) => a.id === obj.clip_id);
        const rigged = rigReady(asset);
        const fitted =
          rigged &&
          asset.tags.includes("field-suit") &&
          asset.bones?.length === 163;
        const apply = (values: Partial<Thing>) => {
          const replacement = values.asset_id;
          const current = scene.direction;
          const changes: Partial<Scene> = {
            objects: scene.objects.map((item) =>
              item === obj ? { ...item, ...values } : item,
            ),
          };
          if (replacement && scene.asset_id === asset.id)
            changes.asset_id = replacement;
          if (current) {
            changes.direction = {
              ...current,
              review: "Draft",
              required: motionRequirements(
                current.required,
                scene.objects,
                changes.objects!,
              ),
            };
          }
          patch(changes);
        };
        const clear = {
          clip_id: undefined,
          motion: undefined,
          performance: undefined,
        };
        const cave = scene.environment.preset === "cave";
        const actionName = obj.motion?.action || source?.animations?.[0] || "";
        const clipLength = source?.clip_seconds?.[actionName];
        const adjust = (delta: Partial<NonNullable<Thing["motion"]>>) =>
          apply({
            motion: { category: "performance", ...obj.motion, ...delta },
          });
        return (
          <div key={obj.id} className="stack rigReview">
            <b>{asset.name}</b>
            <small>
              {productionLabels[asset.production_class || "preview"]} ·{" "}
              {asset.origin || "local"} · {asset.license}
            </small>
            {!scene.world && scene.template !== "vehicle" && (
              <Field label="Replacement model">
                <Select
                  value={obj.asset_id}
                  options={[
                    [asset.id, asset.name],
                    ...choices(models, asset.id),
                  ]}
                  onChange={(asset_id) =>
                    apply({ ...clear, asset_id, animation: "static" })
                  }
                />
              </Field>
            )}
            {rigged && !obj.performance && !scene.world && (
              <>
                <Field label="Motion source">
                  <Select
                    value={obj.clip_id || ""}
                    options={[["", "No clip"], ...choices(clips, "")]}
                    onChange={(id) =>
                      apply(
                        id
                          ? {
                              clip_id: id,
                              animation: "static",
                              motion: {
                                category: "performance",
                                action: clips.find((a) => a.id === id)
                                  ?.animations?.[0],
                              },
                            }
                          : clear,
                      )
                    }
                  />
                </Field>
                {!clips.length && (
                  <p>
                    Import a licensed humanoid animation with a compatible rig
                    to retarget motion.
                  </p>
                )}
                {source && (
                  <>
                    <Field label="Motion category">
                      <Select
                        value={obj.motion?.category || "performance"}
                        options={[
                          "performance",
                          "locomotion",
                          "idle",
                          "gesture",
                        ]}
                        onChange={(category) =>
                          apply({ motion: { ...obj.motion, category } })
                        }
                      />
                    </Field>
                    <Field label="Motion action">
                      <Select
                        value={obj.motion?.action || ""}
                        options={[
                          ["", "Source default"],
                          ...(source.animations || []),
                        ]}
                        onChange={(action) =>
                          apply({
                            motion: {
                              category: "performance",
                              ...obj.motion,
                              action: action || undefined,
                              start: 0,
                              stop: null,
                            },
                          })
                        }
                      />
                    </Field>
                    <Field label="Playback speed">
                      <Input
                        numeric
                        label="Playback speed"
                        min={0.1}
                        max={4}
                        value={obj.motion?.speed ?? 1}
                        change={(v) => adjust({ speed: +v })}
                        unit="×"
                      />
                    </Field>
                    {clipLength && clipLength > 0 && (
                      <>
                        <Field label="Clip in">
                          <Input
                            numeric
                            label="Clip in"
                            min={0}
                            max={Math.max(
                              0,
                              (obj.motion?.stop ?? clipLength) - 0.001,
                            )}
                            value={obj.motion?.start ?? 0}
                            change={(v) => adjust({ start: +v })}
                            unit="s"
                          />
                        </Field>
                        <Field label="Clip out">
                          <Input
                            numeric
                            label="Clip out"
                            min={(obj.motion?.start ?? 0) + 0.001}
                            max={clipLength}
                            value={
                              obj.motion?.stop ?? Number(clipLength.toFixed(4))
                            }
                            change={(v) =>
                              adjust({ stop: +v >= clipLength ? null : +v })
                            }
                            unit="s"
                          />
                        </Field>
                      </>
                    )}
                    <label>
                      <input
                        type="checkbox"
                        checked={!!obj.motion?.loop}
                        onChange={(e) => adjust({ loop: e.target.checked })}
                      />{" "}
                      Loop motion
                    </label>
                    {obj.motion?.loop && (
                      <Field label="Loop blend">
                        <Input
                          numeric
                          label="Loop blend"
                          min={0}
                          max={3}
                          value={obj.motion?.blend ?? 0.18}
                          change={(v) => adjust({ blend: +v })}
                          unit="s"
                        />
                      </Field>
                    )}
                    <MotionSequence
                      clips={clips}
                      duration={scene.duration_seconds}
                      layers={obj.motion?.layers ?? []}
                      change={(layers) => adjust({ layers })}
                    />
                    <p>
                      Check contact, deformation and foot sliding in a
                      continuous preview.
                    </p>
                  </>
                )}
              </>
            )}
            {fitted && !obj.clip_id && !scene.world && (
              <Field label="Fitted performance">
                <Select
                  value={obj.performance || ""}
                  options={[
                    ["", "No performance"],
                    ["inspect", "Inspect rig"],
                    ["stride", "Walk and turn"],
                    ["lift", "Crouch and lift"],
                    ...(cave ? [["swim", "Swim"] as [string, string]] : []),
                  ]}
                  onChange={(v) =>
                    apply({
                      ...clear,
                      animation: "static",
                      performance: (v || undefined) as Thing["performance"],
                      scale: 1,
                    })
                  }
                />
              </Field>
            )}
            {obj.performance && (
              <small>
                Fitted movement study · {obj.performance}. Inspect contact and
                weight transfer.
              </small>
            )}
            {asset.skin_audit?.status && (
              <small>Skin check · {asset.skin_audit.status}</small>
            )}
          </div>
        );
      })}
    </>
  );
}

// Keep non-performer dependencies (e.g. an HDR or a depth map) intact.
export function motionRequirements(
  required: string[],
  before: Thing[],
  after: Thing[],
) {
  function linked(items: Thing[]) {
    return new Set(
      items
        .flatMap((o) => [
          o.asset_id,
          o.clip_id,
          ...(o.motion?.layers || []).map((l) => l.clip_id),
        ])
        .filter((id): id is string => !!id),
    );
  }
  const old = linked(before);
  const current = linked(after);
  return Array.from(
    new Set([
      ...required.filter((id) => !old.has(id) || current.has(id)),
      ...Array.from(current).filter((id) => !old.has(id)),
    ]),
  );
}

function MotionSequence({
  clips,
  layers,
  duration,
  change,
}: {
  clips: Asset[];
  layers: MotionLayer[];
  duration: number;
  change: (layers: MotionLayer[]) => void;
}) {
  const start = Math.round(duration * 50) / 100;
  return (
    <details className="objectControls">
      <summary>Motion sequence · {layers.length} / 8</summary>
      <div className="stack">
        <p>
          Full body takes over from the previous clip. Upper body keeps the hips
          and feet on their existing path. Times are relative to this shot.
        </p>
        {layers.map((layer, index) => {
          const update = (delta: Partial<MotionLayer>) =>
            change(
              layers.map((l, i) => (index === i ? { ...l, ...delta } : l)),
            );
          const selected = clips.find((c) => c.id === layer.clip_id);
          const actions = selected?.animations ?? [];
          const len = selected?.clip_seconds?.[layer.action ?? actions[0]];
          const upper = layer.body === "upper";
          return (
            <div className="stack objectControls" key={index}>
              <b>Motion {index + 1}</b>
              <Field label="Source">
                <Select
                  value={layer.clip_id}
                  options={choices(clips, "")}
                  onChange={(clip_id) =>
                    update({
                      clip_id,
                      action: clips.find((c) => c.id === clip_id)
                        ?.animations?.[0],
                      start: 0,
                      stop: null,
                    })
                  }
                />
              </Field>
              {actions.length > 0 ? (
                <Field label="Action">
                  <Select
                    value={layer.action ?? actions[0]}
                    options={actions}
                    onChange={(action) =>
                      update({ action, start: 0, stop: null })
                    }
                  />
                </Field>
              ) : (
                <p className="requirement unresolved">
                  Replace the unavailable source.
                </p>
              )}
              <Field label="Body">
                <Select
                  value={layer.body}
                  options={[
                    ["full", "Full body"],
                    ["upper", "Upper body"],
                  ]}
                  onChange={(body) =>
                    update(
                      body === "full"
                        ? {
                            body,
                            duration: undefined,
                            at: Math.max(0.1, layer.at),
                          }
                        : {
                            body: "upper",
                            duration: Math.min(len || 1, duration - layer.at),
                          },
                    )
                  }
                />
              </Field>
              <Field label="Starts at">
                <Input
                  numeric
                  label="Starts at"
                  value={layer.at}
                  min={upper ? 0 : 0.01}
                  max={duration}
                  change={(v) => update({ at: +v })}
                  unit="s"
                />
              </Field>
              {upper && (
                <Field label="Duration">
                  <Input
                    numeric
                    label="Duration"
                    value={layer.duration ?? 1}
                    min={0.01}
                    max={duration}
                    change={(v) => update({ duration: +v })}
                    unit="s"
                  />
                </Field>
              )}
              <Field label="Fade">
                <Input
                  numeric
                  label="Fade"
                  value={layer.fade}
                  min={0}
                  max={3}
                  change={(v) => update({ fade: +v })}
                  unit="s"
                />
              </Field>
              {len && len > 0 ? (
                <>
                  <Field label="Clip in">
                    <Input
                      numeric
                      label="Clip in"
                      value={layer.start ?? 0}
                      min={0}
                      max={len}
                      change={(v) => update({ start: +v })}
                      unit="s"
                    />
                  </Field>
                  <Field label="Clip out">
                    <Input
                      numeric
                      label="Clip out"
                      value={layer.stop ?? len}
                      min={0.001}
                      max={len}
                      change={(v) => update({ stop: +v >= len ? null : +v })}
                      unit="s"
                    />
                  </Field>
                </>
              ) : null}
              <Field label="Speed">
                <Input
                  numeric
                  label="Layer speed"
                  value={layer.speed ?? 1}
                  min={0.1}
                  max={4}
                  change={(v) => update({ speed: +v })}
                  unit="×"
                />
              </Field>
              <label>
                <input
                  type="checkbox"
                  checked={!!layer.loop}
                  onChange={(e) => update({ loop: e.target.checked })}
                />{" "}
                Loop this motion
              </label>
              <button
                type="button"
                onClick={() => change(layers.filter((_, i) => i !== index))}
              >
                Remove motion
              </button>
            </div>
          );
        })}
        <Field label="Add motion">
          <Select
            label="Add motion"
            value=""
            options={[
              ["", "Choose a licensed clip"],
              ...(layers.length < 8 ? choices(clips, "") : []),
            ]}
            onChange={(clip_id) => {
              if (clip_id && layers.length < 8)
                change([
                  ...layers,
                  {
                    clip_id,
                    at: start,
                    body: "full",
                    action: clips.find((c) => c.id === clip_id)
                      ?.animations?.[0],
                    fade: Math.min(0.15, start / 3),
                  },
                ]);
            }}
          />
        </Field>
      </div>
    </details>
  );
}
