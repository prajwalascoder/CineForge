import { useEffect, useState } from "react";
import {
  api,
  edit,
  flush,
  id,
  loadProject,
  notify,
  page,
  useStore,
  type Project,
} from "./model";
type Actor = Project["characters"][number] & {
  build: number;
  persona: {
    version: number;
    body: string;
    age: string;
    collection: string;
    hair: string;
    accessories: string[];
    licence: string;
  };
};
const ref = (c: Actor) => c.id + "@" + c.persona.version;
const lines = [
  "business",
  "formal",
  "casual",
  "industrial",
  "aviation",
  "medical",
  "rescue",
  "jacket",
];
const options = (list: string[]) =>
  list.map((x) => (
    <option key={x} value={x}>
      {x.replaceAll("_", " ")}
    </option>
  ));
export function Cast({ close }: { close: () => void }) {
  const { assets, p } = useStore();
  const [actors, update] = useState<Actor[]>([]),
    [a, set] = useState<Actor>();
  const [kind, mode] = useState("views"),
    [clip, pick] = useState(""),
    [action, choose] = useState("");
  const [speed, tempo] = useState(1),
    [start, trim] = useState(0),
    [loop, repeat] = useState(false),
    [busy, working] = useState(false);
  const [stop, setStop] = useState(""),
    [mapping, map] = useState(""),
    [inPlace, lock] = useState(false);
  const motions = assets.filter((x) => x.animations?.length && x.bones?.length);
  const source = motions.find((x) => x.id === clip);
  useEffect(() => {
    api<Actor[]>("characters")
      .then((list) => {
        update(list);
        set(list[0]);
      })
      .catch(notify);
  }, []);
  if (!a)
    return (
      <button className="secondary" onClick={close}>
        Back to review
      </button>
    );
  const actor = a;
  function dress(changes: Partial<Actor["persona"]>) {
    set({ ...actor, persona: { ...actor.persona, ...changes } });
  }
  async function act(type: string) {
    working(true);
    try {
      if (type === "save" || type === "copy") {
        const result = await api<Actor>(
          "characters",
          type === "copy" ? { ...actor, id: id() } : actor,
        );
        update([result, ...actors]);
        set(result);
        return;
      }
      if (type === "apply") {
        const next = await api<Project>("validate", {
          ...p,
          characters: p.characters.map((x) => (x.id === actor.id ? actor : x)),
        });
        edit({ characters: next.characters });
        close();
        return;
      }
      await flush();
      const project =
        type === "study"
          ? await api<Project>("studies/file07")
          : await api<Project>("screen-test", {
              character: actor,
              kind,
              clip_id: kind === "clip" ? clip : null,
              motion:
                kind === "clip"
                  ? {
                      action: action || null,
                      speed,
                      start,
                      stop: stop ? Number(stop) : null,
                      loop,
                      in_place: inPlace,
                      mapping: mapping.trim() ? JSON.parse(mapping) : {},
                    }
                  : null,
            });
      if (type === "preview") {
        await api("jobs", { project });
        page("Renders");
        return;
      }
      loadProject(await api("projects", { ...project, id: id(), revision: 0 }));
      page("Review");
      close();
    } catch (e) {
      notify(e);
    } finally {
      working(false);
    }
  }
  const look = actor.persona;
  return (
    <div className="reviewDesk">
      <div className="row reviewTools">
        <button className="secondary" onClick={close}>
          Back to review
        </button>
        <b className="grow">Character library</b>
        <button
          className="primary"
          disabled={busy}
          onClick={() => act("study")}
        >
          Open The Seventh File · 28 s
        </button>
      </div>
      <div className="reviewLayout">
        <section className="shotList" aria-label="Cast">
          {actors.map((x) => (
            <button
              key={ref(x)}
              onClick={() => set(x)}
              className={ref(actor) === ref(x) ? "picked" : ""}
            >
              {x.persona.version === 1 &&
                ["iris", "sol", "june"].includes(x.id) && (
                  <img alt="" src={"/api/characters/" + x.id + "/portrait"} />
                )}
              <span>
                {x.name}
                <small>
                  {x.persona.collection} · v{x.persona.version}
                </small>
              </span>
            </button>
          ))}
        </section>
        <section className="castFields">
          <h2>Identity and wardrobe</h2>
          <label>
            Name
            <input
              value={actor.name}
              onChange={(e) => set({ ...actor, name: e.target.value })}
            />
          </label>
          <label>
            Body
            <select
              value={look.body}
              onChange={(e) => dress({ body: e.target.value })}
            >
              {options(["female", "male", "neutral"])}
            </select>
          </label>
          <label>
            Age
            <select
              value={look.age}
              onChange={(e) => dress({ age: e.target.value })}
            >
              {options(["young adult", "adult", "older adult"])}
            </select>
          </label>
          <label>
            Height in metres
            <input
              type="number"
              min={1}
              max={2.5}
              step={0.01}
              value={actor.height}
              onChange={(e) => set({ ...actor, height: +e.target.value })}
            />
          </label>
          <label>
            Outfit
            <select
              value={look.collection}
              onChange={(e) => dress({ collection: e.target.value })}
            >
              {options(lines)}
            </select>
          </label>
          <label>
            Hair
            <select
              value={look.hair}
              onChange={(e) => dress({ hair: e.target.value })}
            >
              {options(["swept", "bun", "none"])}
            </select>
          </label>
          <label>
            Fabric
            <input
              type="color"
              value={actor.coat}
              onChange={(e) => set({ ...actor, coat: e.target.value })}
            />
          </label>
          <label>
            Skin
            <input
              type="color"
              value={actor.skin}
              onChange={(e) => set({ ...actor, skin: e.target.value })}
            />
          </label>
          <div className="row flex-wrap">
            {["watch", "earrings", "badge", "helmet"].map((x) => (
              <label key={x}>
                <input
                  type="checkbox"
                  checked={look.accessories.includes(x)}
                  onChange={(e) =>
                    dress({
                      accessories: e.target.checked
                        ? [...look.accessories, x]
                        : look.accessories.filter((v) => v !== x),
                    })
                  }
                />{" "}
                {x}
              </label>
            ))}
          </div>
          <div className="row flex-wrap">
            <button
              className="secondary"
              disabled={busy}
              onClick={() => act("save")}
            >
              Save revision
            </button>
            <button
              className="secondary"
              disabled={busy}
              onClick={() => act("copy")}
            >
              Save copy
            </button>
            {p.characters.some((c) => c.id === actor.id) && (
              <button className="secondary" onClick={() => act("apply")}>
                Apply to project
              </button>
            )}
          </div>
        </section>
        <aside className="castFields">
          <h2>Screen test</h2>
          <label>
            Movement
            <select value={kind} onChange={(e) => mode(e.target.value)}>
              <option value="views">Front, side, rear</option>
              {options([
                "portrait",
                "walk",
                "run",
                "upstairs",
                "downstairs",
                "turn",
                "listen",
                "nod",
                "wave",
                "point",
                "look_down",
              ])}
              <option value="clip">Imported action</option>
            </select>
          </label>
          {kind === "clip" && (
            <>
              <label>
                Motion
                <select
                  value={clip}
                  onChange={(e) => {
                    pick(e.target.value);
                    choose("");
                  }}
                >
                  <option value="">Choose a clip</option>
                  {motions.map((m) => (
                    <option key={m.id} value={m.id}>
                      {m.name}
                    </option>
                  ))}
                </select>
              </label>
              {source ? (
                <>
                  <small>
                    {source.license} · {source.commercial_use}
                  </small>
                  <label>
                    Action
                    <select
                      value={action}
                      onChange={(e) => choose(e.target.value)}
                    >
                      <option value="">Active</option>
                      {options(source.animations || [])}
                    </select>
                  </label>
                  <label>
                    Start in seconds
                    <input
                      type="number"
                      min={0}
                      value={start}
                      step={0.1}
                      onChange={(e) => trim(+e.target.value)}
                    />
                  </label>
                  <label>
                    End in seconds
                    <input
                      type="number"
                      placeholder="End of action"
                      min={start}
                      value={stop}
                      step={0.1}
                      onChange={(e) => setStop(e.target.value)}
                    />
                  </label>
                  <label>
                    Speed
                    <input
                      type="number"
                      min={0.1}
                      max={4}
                      value={speed}
                      step={0.1}
                      onChange={(e) => tempo(+e.target.value)}
                    />
                  </label>
                  <label>
                    <input
                      type="checkbox"
                      checked={loop}
                      onChange={(e) => repeat(e.target.checked)}
                    />{" "}
                    Loop motion
                  </label>
                  <label>
                    <input
                      type="checkbox"
                      checked={inPlace}
                      onChange={(e) => lock(e.target.checked)}
                    />{" "}
                    Keep root in place
                  </label>
                  <label>
                    Bone mapping JSON
                    <textarea
                      placeholder={'{"hips_01":"Pelvis"}'}
                      value={mapping}
                      onChange={(e) => map(e.target.value)}
                    />
                  </label>
                </>
              ) : (
                <small>
                  Import licensed BVH, FBX, glTF or Blender motion in Assets.
                </small>
              )}
            </>
          )}
          <button
            className="primary"
            disabled={busy || (kind === "clip" && !clip)}
            onClick={() => act("preview")}
          >
            Render screen test
          </button>
          <button
            className="secondary"
            disabled={busy || (kind === "clip" && !clip)}
            onClick={() => act("open")}
          >
            Open as project
          </button>
          <small>View progress and play your clip in Renders.</small>
        </aside>
      </div>
    </div>
  );
}
