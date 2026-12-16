import { useEffect, useState } from "react";
import { Ruler, X } from "lucide-react";
import { api, media, notify, show, useStore, type Asset } from "./model";
import { Field, Select, Icon } from "./ui";

type View = {
  asset_id: string;
  kind: string;
  view: string;
  span_px?: number | null;
  span_m?: number | null;
};
type Measurements = [number | null, number | null, number | null];
type Corrections = {
  subject: string;
  material: string;
  color?: string | null;
  dimensions: Measurements;
};
export type Analysis = {
  id: string;
  subject: string;
  material: string;
  color?: string | null;
  estimates: Measurements;
  corrections: Corrections;
  views: (View & { notes: string[] })[];
  warnings: string[];
};
const empty: Corrections = {
  subject: "",
  material: "",
  dimensions: [null, null, null],
};

export function useReferences(active = true) {
  const [list, setList] = useState<Analysis[]>([]);
  const open = useStore((s) => s.modal === "Model references");
  useEffect(() => {
    if (!active) return;
    let live = true;
    api<Analysis[]>("references")
      .then((x) => live && setList(x))
      .catch(notify);
    return () => {
      live = false;
    };
  }, [active, open]);
  return { list, setList };
}

function title(a: Analysis) {
  return [a.subject || "Study", a.material, a.id.slice(0, 8)]
    .filter(Boolean)
    .join(" · ");
}

export function ReferencePicker({
  list,
  ids,
  update,
}: {
  list: Analysis[];
  ids: string[];
  update: (next: string[]) => void;
}) {
  const available = list.filter((a) => !ids.includes(a.id));
  return (
    <div className="referencePicker">
      {ids.map((id) => {
        const item = list.find((a) => a.id === id);
        return (
          <div className="row" key={id}>
            <span className="grow">
              {item ? title(item) : id}
              {item && (
                <small>
                  {" "}
                  · {item.estimates.map((n) => n ?? "—").join(" × ")} m
                </small>
              )}
            </span>
            <Icon
              label="Unlink reference"
              onClick={() => update(ids.filter((k) => k !== id))}
            >
              <X />
            </Icon>
          </div>
        );
      })}
      <div className="row flex-wrap">
        {!!available.length && (
          <Select
            label="Link reference"
            value=""
            options={[
              ["", "Link a saved study"],
              ...available.map((a) => [a.id, title(a)] as [string, string]),
            ]}
            onChange={(id) => {
              if (id) update([...ids, id]);
            }}
          />
        )}
        <button
          type="button"
          className="filelink"
          onClick={() => show("Model references")}
        >
          <Ruler />
          Model references
        </button>
      </div>
    </div>
  );
}

type Point = [number, number];
export function distance(a: Point, b: Point, w: number, h: number) {
  return (
    Math.round(Math.hypot((b[0] - a[0]) * w, (b[1] - a[1]) * h) * 100) / 100
  );
}

function Calibration({
  view,
  change,
}: {
  view: View;
  change: (v: View) => void;
}) {
  const [points, setPoints] = useState<Point[]>([]);
  return (
    <>
      <p>
        Click both ends of a known distance or enter its pixel span. Give its
        length in metres. Use a straight-on, tightly cropped view for estimates.
      </p>
      <div className="calibration">
        <img
          alt="Measure reference"
          src={media(view.asset_id)}
          onClick={(e) => {
            const image = e.currentTarget;
            const r = image.getBoundingClientRect();
            const p: Point = [
              (e.clientX - r.left) / r.width,
              (e.clientY - r.top) / r.height,
            ];
            if (points.length === 1) {
              const span = distance(
                points[0],
                p,
                image.naturalWidth,
                image.naturalHeight,
              );
              if (span > 0) {
                setPoints([points[0], p]);
                change({ ...view, span_px: span });
              }
            } else {
              setPoints([p]);
              change({ ...view, span_px: null });
            }
          }}
        />
        <svg aria-hidden="true">
          {points.length === 2 && (
            <line
              x1={points[0][0] * 100 + "%"}
              y1={points[0][1] * 100 + "%"}
              x2={points[1][0] * 100 + "%"}
              y2={points[1][1] * 100 + "%"}
            />
          )}
          {points.map(([x, y], i) => (
            <circle key={i} cx={x * 100 + "%"} cy={y * 100 + "%"} r={4} />
          ))}
        </svg>
      </div>
      <div className="directorOptions">
        <Field label="Pixel span">
          <input
            type="number"
            step="any"
            min="0.001"
            value={view.span_px ?? ""}
            onChange={(e) => {
              setPoints([]);
              change({
                ...view,
                span_px: e.target.value ? +e.target.value : null,
              });
            }}
          />
        </Field>
        <Field label="Known length (m)">
          <input
            type="number"
            step="any"
            min="0.001"
            value={view.span_m ?? ""}
            onChange={(e) =>
              change({
                ...view,
                span_m: e.target.value ? +e.target.value : null,
              })
            }
          />
        </Field>
      </div>
    </>
  );
}

export function ModelReferences({
  upload,
}: {
  upload: (
    file: File,
    license: string,
    source: string,
    tags: string,
    rights: string,
  ) => Promise<Asset>;
}) {
  const assets = useStore((s) => s.assets).filter((a) =>
    ["photo", "model", "map"].includes(a.category),
  );
  const { list, setList } = useReferences();
  const [views, setViews] = useState<View[]>([]);
  const [corrections, setCorrections] = useState(empty);
  const [analysis, setAnalysis] = useState<Analysis>();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [license, setLicense] = useState("");
  const [rights, setRights] = useState("unknown");
  const [source, setSource] = useState("");
  const [files, setFiles] = useState<File[]>([]);
  const [selected, setSelected] = useState(0);
  const view = views[selected];
  const asset = assets.find((a) => a.id === view?.asset_id);
  const available = assets.filter(
    (a) => !views.some((v) => v.asset_id === a.id),
  );
  function change(next: View[]) {
    setAnalysis(undefined);
    setError("");
    setViews(next);
  }
  function open(item?: Analysis) {
    setSelected(0);
    setAnalysis(item);
    setError("");
    setViews(
      item?.views.map(({ asset_id, kind, view, span_m, span_px }) => ({
        asset_id,
        kind,
        view,
        span_m,
        span_px,
      })) ?? [],
    );
    setCorrections(item?.corrections ?? empty);
  }
  function add(items: Asset[]) {
    const next = [...views];
    for (const a of items) {
      if (!next.some((v) => v.asset_id === a.id))
        next.push({ asset_id: a.id, kind: a.category, view: "perspective" });
    }
    change(next);
    setSelected(next.length - 1);
  }
  async function run(action: () => Promise<void>) {
    setBusy(true);
    setError("");
    try {
      await action();
    } catch (e) {
      setError(String(e));
    } finally {
      setBusy(false);
    }
  }
  function correct(c: Partial<Corrections>) {
    setCorrections({ ...corrections, ...c });
    setAnalysis(undefined);
  }
  function replace(v: View) {
    change(views.map((old, i) => (i === selected ? v : old)));
  }
  return (
    <div className="stack modelReferences">
      <p>
        Combine up to 12 local views of one subject. Colour, category and scale
        estimates need review. A single photo cannot recover hidden geometry.
        Only use references you have permission to process.
      </p>
      <fieldset disabled={busy} className="stack">
        {!!list.length && (
          <Field label="Saved study">
            <Select
              options={[
                ["", "New study"],
                ...list.map((a) => [a.id, title(a)] as [string, string]),
              ]}
              value={analysis?.id ?? ""}
              onChange={(id) => open(list.find((a) => a.id === id))}
            />
          </Field>
        )}
        <details>
          <summary>Upload reference images</summary>
          <div className="stack">
            <input
              type="file"
              multiple
              accept="image/jpeg,image/png,image/webp"
              aria-label="Reference images"
              onChange={(e) => setFiles(Array.from(e.target.files ?? []))}
            />
            <div className="directorOptions">
              <Field label="Reference source">
                <input
                  value={source}
                  onChange={(e) => setSource(e.target.value)}
                />
              </Field>
              <Field label="Reference licence">
                <input
                  value={license}
                  onChange={(e) => setLicense(e.target.value)}
                />
              </Field>
              <Field label="Commercial use">
                <Select
                  options={["unknown", "allowed", "restricted"]}
                  value={rights}
                  onChange={setRights}
                />
              </Field>
            </div>
            <p>
              Unknown or restricted commercial rights prevent approval of
              derived models.
            </p>
            <button
              type="button"
              className="secondary"
              disabled={!files.length || !source.trim() || !license.trim()}
              onClick={() =>
                run(async () => {
                  if (views.length + files.length > 12)
                    throw Error("Use at most 12 views.");
                  const items: Asset[] = [];
                  for (const file of files)
                    items.push(
                      await upload(file, license, source, "reference", rights),
                    );
                  add(items);
                  setFiles([]);
                })
              }
            >
              Import views
            </button>
          </div>
        </details>
        {!!available.length && views.length < 12 && (
          <Field label="Add from library">
            <Select
              value=""
              options={[
                ["", "Select image or 3D model"],
                ...available.map((a) => [a.id, a.name] as [string, string]),
              ]}
              onChange={(id) => add(available.filter((a) => a.id === id))}
            />
          </Field>
        )}
        {!views.length && (
          <p>
            For an existing 3D model, import its trusted file through Assets
            first.
          </p>
        )}
        {view && (
          <div className="board">
            <div className="row">
              <Select
                label="Active view"
                value={String(selected)}
                options={views.map((v, i) => [
                  String(i),
                  i +
                    1 +
                    " · " +
                    (assets.find((a) => a.id === v.asset_id)?.name ??
                      v.asset_id),
                ])}
                onChange={(i) => setSelected(+i)}
              />
              <button
                className="filelink"
                onClick={() => {
                  change(views.filter((_, i) => i !== selected));
                  setSelected(0);
                }}
              >
                Remove view
              </button>
            </div>
            <p>
              {asset?.source} · {asset?.license}
            </p>
            {asset?.category === "photo" && (
              <>
                <div className="directorOptions">
                  <Field label="Reference type">
                    <Select
                      value={view.kind}
                      onChange={(kind) => replace({ ...view, kind })}
                      options={[
                        ["photo", "Photograph"],
                        ["diagram", "Diagram"],
                        ["map", "Map"],
                        ["floor_plan", "Floor plan"],
                        ["technical", "Technical drawing"],
                      ]}
                    />
                  </Field>
                  <Field label="Orientation">
                    <Select
                      value={view.view}
                      onChange={(name) => replace({ ...view, view: name })}
                      options={["perspective", "front", "side", "top"]}
                    />
                  </Field>
                </div>
                <Calibration key={view.asset_id} view={view} change={replace} />
              </>
            )}
            {asset?.category === "model" && asset.thumbnail && (
              <img
                className="liveFrame"
                src={media(asset.id, true)}
                alt={asset.name}
              />
            )}
          </div>
        )}
        {!!views.length && (
          <>
            <b>Manual corrections</b>
            <div className="directorOptions">
              <Field label="Subject">
                <input
                  maxLength={120}
                  value={corrections.subject}
                  onChange={(e) => correct({ subject: e.target.value })}
                />
              </Field>
              <Field label="Material">
                <input
                  maxLength={120}
                  value={corrections.material}
                  onChange={(e) => correct({ material: e.target.value })}
                />
              </Field>
              <Field label="Colour">
                <input
                  value={corrections.color ?? ""}
                  placeholder="#rrggbb"
                  maxLength={7}
                  onChange={(e) => correct({ color: e.target.value || null })}
                />
              </Field>
            </div>
            <div className="directorOptions">
              {["Width", "Depth", "Height"].map((name, i) => (
                <Field key={name} label={name + " (m)"}>
                  <input
                    type="number"
                    min="0.001"
                    step="any"
                    value={corrections.dimensions[i] ?? ""}
                    onChange={(e) => {
                      const dimensions: Measurements = [
                        ...corrections.dimensions,
                      ];
                      dimensions[i] = e.target.value ? +e.target.value : null;
                      correct({ dimensions });
                    }}
                  />
                </Field>
              ))}
            </div>
            <div className="row flex-wrap">
              <button
                className="primary"
                onClick={() =>
                  run(async () => {
                    const a = await api<Analysis>("references/analyse", {
                      views,
                      ...corrections,
                    });
                    setList([a, ...list.filter((v) => v.id !== a.id)]);
                    setAnalysis(a);
                  })
                }
              >
                Analyse and save
              </button>
              <button className="secondary" onClick={() => open()}>
                New study
              </button>
            </div>
          </>
        )}
      </fieldset>
      {busy && <p role="status">Processing local views…</p>}
      {error && (
        <p role="alert" className="requirement unresolved">
          {error}
        </p>
      )}
      {analysis && (
        <section className="board" aria-label="Reference results">
          <b>Saved · {title(analysis)}</b>
          <p>
            Estimated X × Y × Z ·{" "}
            {analysis.estimates.map((v) => v ?? "unknown").join(" × ")} m ·{" "}
            {analysis.color}
          </p>
          {analysis.views.map((v, i) => (
            <p key={v.asset_id}>
              View {i + 1} · {v.notes.join(" ")}
            </p>
          ))}
          {analysis.warnings.map((w, i) => (
            <p key={i} className="requirement unresolved">
              {w}
            </p>
          ))}
          <p>
            Link the saved study in Generate under World settings or a specific
            object. Editing and saving creates a separate study when inputs
            change.
          </p>
          <button className="secondary" onClick={() => show("")}>
            Done
          </button>
        </section>
      )}
    </div>
  );
}
