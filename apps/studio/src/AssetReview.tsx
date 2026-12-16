import { useState } from "react";
import { api, set, notify, productionLabels, type Asset } from "./model";
import { Field, Select } from "./ui";

export function AssetReview({
  asset,
  onSave,
}: {
  asset: Asset;
  onSave?: (a: Asset) => void;
}) {
  const [quality, grade] = useState(asset.quality || "unrated");
  const [attribution, credit] = useState(asset.attribution || "");
  const [redistribution, share] = useState(asset.redistribution || "unknown");
  const [approved, approve] = useState(Boolean(asset.approved));
  const [period, era] = useState(asset.period || "");
  const [purpose, useFor] = useState(asset.purpose || "");
  const [busy, save] = useState(false);
  const [status, classify] = useState(asset.production_class || "preview");
  const [origin, setOrigin] = useState(asset.origin || "local");
  const [note, record] = useState(asset.production_note || "");
  const [inspected, confirm] = useState(false);
  const blocked = ["placeholder", "rejected"].includes(status);
  const proxy = asset.generation?.parameters.detail === 0;
  return (
    <div className="stack">
      <p>
        {asset.polygons?.toLocaleString()} faces ·{" "}
        {asset.skeleton || "No classified rig"} · {asset.material_quality}
        <br />
        Detail estimate {asset.quality_score ?? 0}/100 ·{" "}
        {asset.suggested_quality || "unrated"}. Review geometry and motion
        before approval.
        {asset.rig_issues?.length ? (
          <>
            <br />
            {asset.rig_issues.join(" · ")}
          </>
        ) : null}
      </p>
      {asset.skin_audit?.status && (
        <details className="generatedDetails">
          <summary>
            Skin check · {asset.skin_audit.status} · {asset.bones?.length} bones
          </summary>
          <p>
            {Object.entries(asset.skin_audit)
              .filter(([key]) => key !== "status")
              .map(([key, value]) => key.replaceAll("_", " ") + " " + value)
              .join(" · ")}
          </p>
          <p>Shape keys · {asset.shape_keys?.join(", ") || "None reported"}</p>
          <p>
            Inspect joints, face, fingers, clothing and ground contact in motion
            before approving.
          </p>
        </details>
      )}
      {asset.category === "model" && (
        <p>
          Dimensions ·{" "}
          {asset.dimensions.map((d) => Number(d.toPrecision(5))).join(" × ")}{" "}
          {asset.generation ? "m" : "source units"}
          <br />
          UVs · {asset.uv_status || "unchecked"}{" "}
          {asset.geometry_issues?.join(" · ")}
        </p>
      )}
      {asset.generation && (
        <details className="generatedDetails">
          <summary>Generation record · {asset.generation.generator}</summary>
          <p>
            Model v{asset.version} · recipe v{asset.generation.version} ·{" "}
            {asset.generation.attempts} build attempts ·{" "}
            {asset.processing_seconds} s
          </p>
          <p>
            {asset.generation.open_edges} open edges · {asset.generation.color}{" "}
            · {asset.generation.references.length} linked studies
          </p>
          {asset.generation.repairs.map((item, i) => (
            <p key={i}>{item}</p>
          ))}
          {asset.generation.provenance.map((item, i) => (
            <p key={i}>{item}</p>
          ))}
          <p>
            {Object.entries(asset.generation.parameters)
              .map(([key, v]) => key + " " + v)
              .join(" · ")}
          </p>
          {asset.generation.previous && (
            <p>Previous model · {asset.generation.previous}</p>
          )}
          {asset.generation.references.map((id) => (
            <p key={id}>Reference · {id}</p>
          ))}
          {asset.generation.warnings.map((w, i) => (
            <p key={i} className="requirement unresolved">
              {w}
            </p>
          ))}
          <p>
            Approval permits reuse at the chosen tier. Review rights, scale,
            surfaces and silhouette. Production and historical sign-off require
            further review.
          </p>
        </details>
      )}
      {proxy && (
        <p className="requirement unresolved">
          Proxy model. Regenerate at full detail before approving for reuse.
        </p>
      )}
      <div className="directorOptions">
        <Field label="Production class">
          <Select
            value={status}
            options={Object.entries(productionLabels).filter(
              ([key]) =>
                !asset.generation || !["candidate", "approved"].includes(key),
            )}
            onChange={(value) => {
              classify(value);
              confirm(false);
              if (["placeholder", "rejected"].includes(value)) approve(false);
            }}
          />
        </Field>
        {!asset.generation && (
          <Field label="Asset origin">
            <Select
              value={origin}
              options={[
                ["local", "Local original"],
                ["licensed", "Licensed external"],
                ["scan", "Scan / photogrammetry"],
                ["reconstruction", "Reference reconstruction"],
              ]}
              onChange={setOrigin}
            />
          </Field>
        )}
        <Field label="Quality review">
          <Select
            value={quality}
            options={
              proxy
                ? ["unrated", "proxy"]
                : [
                    "unrated",
                    "placeholder",
                    "proxy",
                    "background",
                    "midground",
                    "hero",
                    "closeup",
                  ]
            }
            onChange={grade}
          />
        </Field>
        <Field label="Attribution">
          <input
            value={attribution}
            maxLength={1000}
            onChange={(e) => credit(e.target.value)}
          />
        </Field>
        <Field label="Redistribution">
          <Select
            options={["unknown", "restricted", "allowed"]}
            value={redistribution}
            onChange={share}
          />
        </Field>
        <Field label="Period">
          <input
            value={period}
            maxLength={120}
            onChange={(e) => era(e.target.value)}
          />
        </Field>
        <Field label="Purpose">
          <input
            value={purpose}
            maxLength={120}
            onChange={(e) => useFor(e.target.value)}
          />
        </Field>
      </div>
      <label>
        <input
          type="checkbox"
          disabled={proxy || blocked}
          checked={approved}
          onChange={(e) => approve(e.target.checked)}
        />{" "}
        Approve at the selected detail tier
      </label>
      <Field label="Human inspection notes">
        <textarea
          maxLength={2000}
          value={note}
          placeholder="Record review evidence, defects or replacement needs."
          onChange={(e) => record(e.target.value)}
        />
      </Field>
      {status === "approved" && (
        <label>
          <input
            type="checkbox"
            checked={inspected}
            onChange={(e) => confirm(e.target.checked)}
          />{" "}
          I inspected this exact file and approve it for production at this
          tier. Shot review remains pending.
        </label>
      )}
      <button
        className="secondary"
        disabled={
          busy ||
          (status === "approved" && (!approved || !inspected || !note.trim()))
        }
        onClick={async () => {
          save(true);
          try {
            const r = await fetch("/api/assets/" + asset.id + "/quality", {
              method: "PUT",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify({
                production_class: status,
                production_note: note,
                origin,
                inspected_checksum: inspected ? asset.checksum : "",
                quality,
                attribution,
                redistribution,
                approved,
                period,
                purpose,
                material_quality: asset.material_quality || "unrated",
                rig_quality: asset.rig_quality || "unrated",
              }),
            });
            const a = await r.json();
            if (!r.ok) throw Error(a.detail);
            set({ assets: await api("assets") });
            classify(a.production_class);
            confirm(false);
            onSave?.(a);
            notify("Asset review saved");
          } catch (e) {
            notify(e);
          } finally {
            save(false);
          }
        }}
      >
        Save review
      </button>
    </div>
  );
}

interface Inventory {
  asset_bytes: number;
  generated: {
    checksum: string;
    subject: string;
    generator: string;
    parameters: Record<string, number>;
    seed: number;
    version: number;
    scale: number;
    projects: string[];
  }[];
  assets: {
    name: string;
    id: string;
    missing: boolean;
    missing_dependencies: string[];
    projects: string[];
  }[];
}

export function LibraryUsage({
  search,
  current,
}: {
  search: string;
  current: string;
}) {
  const [data, store] = useState<Inventory>();
  const [error, fail] = useState("");
  const matches = (text: string) =>
    text.toLowerCase().includes(search.toLowerCase().trim());
  const used = (ids: string[]) => (
    <small title={ids.join(", ")}>
      {ids.includes(current) && "Current project · "}
      {ids.length} saved {ids.length === 1 ? "project" : "projects"}
    </small>
  );
  return (
    <details
      className="libraryUsage"
      onToggle={async (e) => {
        if (!e.currentTarget.open) return;
        fail("");
        try {
          store(await api<Inventory>("asset-library"));
        } catch {
          fail("Unable to read library usage. Reopen to retry.");
        }
      }}
    >
      <summary>Library usage</summary>
      {error || !data ? (
        <p>{error || "Reading saved projects…"}</p>
      ) : (
        <>
          <p>
            {data.generated.length} procedural models · {data.assets.length}{" "}
            files · {(data.asset_bytes / 1048576).toFixed(1)} MiB · includes
            past revisions
          </p>
          <a href="/api/asset-library" download="cineforge-library.json">
            Download full inventory
          </a>
          <div>
            {data.generated
              .filter((a) => matches(a.subject + " " + a.generator))
              .map((a) => (
                <p key={a.checksum}>
                  <b>{a.subject}</b> · v{a.version} · seed {a.seed} · scale{" "}
                  {a.scale} · {used(a.projects)}
                  <br />
                  {Object.entries(a.parameters)
                    .map(([k, v]) => k + " " + v)
                    .join(" · ")}
                </p>
              ))}
            {data.assets
              .filter((a) => matches(a.name))
              .map((a) => (
                <p key={a.id}>
                  {a.name} · {used(a.projects)}
                  {a.missing && " · Missing file"}
                  {a.missing_dependencies.length > 0 &&
                    " · Missing dependencies"}
                </p>
              ))}
          </div>
        </>
      )}
    </details>
  );
}
