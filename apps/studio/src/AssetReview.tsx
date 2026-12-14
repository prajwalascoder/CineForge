import { useState } from "react";
import { api, set, notify, type Asset } from "./model";
import { Field, Select } from "./ui";

export function AssetReview({
  asset,
  onSave,
}: {
  asset: Asset;
  onSave: (a: Asset) => void;
}) {
  const [quality, grade] = useState(asset.quality || "unrated");
  const [attribution, credit] = useState(asset.attribution || "");
  const [redistribution, share] = useState(asset.redistribution || "unknown");
  const [approved, approve] = useState(Boolean(asset.approved));
  const [period, era] = useState(asset.period || "");
  const [purpose, useFor] = useState(asset.purpose || "");
  const [busy, save] = useState(false);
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
      {asset.category === "model" && (
        <p>UVs · {asset.uv_status || "unchecked"} {asset.geometry_issues?.join(" · ")}</p>
      )}
      <div className="directorOptions">
        <Field label="Quality review">
          <Select
            value={quality}
            options={[
              "unrated",
              "placeholder",
              "proxy",
              "background",
              "midground",
              "hero",
              "closeup",
            ]}
            onChange={grade}
          />
        </Field>
        <Field label="Attribution">
          <input value={attribution} maxLength={1000} onChange={(e) => credit(e.target.value)} />
        </Field>
        <Field label="Redistribution">
          <Select options={["unknown", "restricted", "allowed"]} value={redistribution} onChange={share} />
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
          checked={approved}
          onChange={(e) => approve(e.target.checked)}
        />{" "}
        Approve at the selected detail tier
      </label>
      <button
        className="secondary"
        disabled={busy}
        onClick={async () => {
          save(true);
          try {
            const r = await fetch("/api/assets/" + asset.id + "/quality", {
              method: "PUT",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify({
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
            onSave(a);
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
