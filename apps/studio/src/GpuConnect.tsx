import { useEffect, useRef, useState } from "react";
import {
  Cloud,
  ExternalLink,
  Cpu,
  X,
  RefreshCw,
  Cable,
  ShieldCheck,
} from "lucide-react";
import { api } from "./model";
import "./gpu.css";

type Offer = {
  provider: string;
  model: string;
  vendor: string;
  region: string;
  hourly: number;
  vram: number;
  link: string;
};
type Market = { checked: string; unavailable: string[]; offers: Offer[] };
type Worker = { host: string; device: string };
export type Remote = Worker & {
  allow_transfer: true;
  minutes: number;
  hourly: number;
};
type Action = "still" | "movie" | "scene" | "shot";
type Props = {
  host: string;
  count: number;
  active: number;
  frame: number;
  offline: boolean;
  canBuild: boolean;
  blocked: string;
  submit: (task: Action, remote?: Remote) => Promise<void>;
  close: () => void;
};
function money(dollars: number) {
  return "$" + dollars.toFixed(3);
}
function External({ url, text }: { url: string; text: string }) {
  return (
    <a href={url} target="_blank" rel="noopener noreferrer">
      {text} <ExternalLink />
    </a>
  );
}
export function GpuConnect({
  host,
  count,
  active,
  frame,
  offline,
  blocked,
  canBuild,
  submit,
  close,
}: Props) {
  const ref = useRef<HTMLDialogElement>(null);
  const [market, results] = useState<Market>();
  const [min, memory] = useState(12),
    [cap, ceiling] = useState(""),
    [times, timings] = useState<Record<string, string>>({});
  const [sort, order] = useState("Hourly price"),
    [rate, price] = useState(""),
    [limit, duration] = useState(30);
  const [worker, connected] = useState<Worker>(),
    [busy, working] = useState(""),
    [warning, warn] = useState("");
  const [target, select] = useState<"still" | "movie" | "shot">("still");
  const [confirmed, confirm] = useState(false);
  const frames = target === "still" ? 1 : target === "shot" ? active : count;
  const rateValid =
    rate !== "" && +rate >= 0 && +rate <= 10000 && Number.isFinite(+rate);
  useEffect(() => {
    const node = ref.current!;
    node.showModal();
    return () => node.close();
  }, []);
  const quoteKey = (o: Offer) =>
    JSON.stringify([o.provider, o.vendor, o.model, o.region, o.hourly]);
  const total = (o: Offer) => {
    const seconds = Number(times[quoteKey(o)]);
    return seconds > 0 && Number.isFinite(seconds) && count
      ? (o.hourly * seconds * count) / 3600
      : Infinity;
  };
  const offers = (market?.offers || [])
    .filter((o) => o.vram >= min && (cap === "" || o.hourly <= +cap))
    .sort((a, b) =>
      sort === "Estimated total"
        ? total(a) - total(b) || a.hourly - b.hourly
        : a.hourly - b.hourly,
    );
  async function act(label: string, fn: () => Promise<void>) {
    working(label);
    warn("");
    try {
      await fn();
    } catch (e) {
      warn(e instanceof Error ? e.message : String(e));
    } finally {
      working("");
    }
  }
  async function send(which: Action) {
    await act("Submitting", async () => {
      if (which === "scene") await submit(which);
      else if (worker && confirmed && rateValid && !blocked && !offline) {
        await submit(which, {
          ...worker,
          allow_transfer: true,
          minutes: limit,
          hourly: +rate,
        });
      } else throw Error("Confirm the checked GPU connection first.");
      close();
    });
  }
  return (
    <dialog
      ref={ref}
      className="gpuBox"
      aria-labelledby="gpuTitle"
      onCancel={close}
    >
      <header>
        <Cloud />
        <h2 id="gpuTitle">Cloud GPU</h2>
        <span>
          {count ? count.toLocaleString() + " frames" : "No world loaded"}
        </span>
        <button title="Close GPU panel" onClick={close}>
          <X />
        </button>
      </header>
      <div className="gpuColumns">
        <section>
          <div className="gpuHeadline">
            <h3>Compare rentals</h3>
            <button
              className="wAction"
              disabled={!!busy || offline}
              onClick={() =>
                act("Checking prices", async () => {
                  results(undefined);
                  results(await api("worlds/gpu/offers", {}));
                })
              }
            >
              <RefreshCw /> {busy === "Checking prices" ? busy : "Check prices"}
            </button>
          </div>
          <p>
            Single NVIDIA GPU · USD per hour. Check price and availability at
            checkout. You rent directly from the supplier.
          </p>
          <div className="gpuFields">
            <label>
              Min VRAM (GB)
              <input
                type="number"
                min={0}
                max={256}
                value={min}
                onChange={(e) => memory(+e.target.value)}
              />
            </label>
            <label>
              Max USD/hour
              <input
                type="number"
                min={0}
                step=".05"
                placeholder="Any"
                value={cap}
                onChange={(e) => ceiling(e.target.value)}
              />
            </label>
            <label>
              Sort by
              <select value={sort} onChange={(e) => order(e.target.value)}>
                <option>Hourly price</option>
                <option>Estimated total</option>
              </select>
            </label>
          </div>
          {!market && (
            <div className="gpuHint">
              <Cpu />
              <div>
                <b>{offline ? "Offline only" : "Vast.ai & Shadeform"}</b>
                <p>
                  {offline
                    ? "Enable online access in Weather to compare or connect."
                    : "Check public listings without sharing your project. Only verified, rentable Vast.ai hosts and available on-demand Shadeform listings appear."}
                </p>
              </div>
            </div>
          )}
          {market && (
            <>
              <small>
                {offers.length} matches · checked{" "}
                {new Date(market.checked).toLocaleTimeString()} · cached up to 2
                min
              </small>
              {!!market.unavailable.length && (
                <p className="gpuWarn">
                  Price feed unavailable · {market.unavailable.join(", ")}
                </p>
              )}
              <div className="gpuOffers">
                {offers.map((o, i) => (
                  <div className="gpuRow" key={quoteKey(o) + i}>
                    <div>
                      <b>
                        {o.model} · {o.vram} GB
                      </b>
                      {i === 0 && offers.length > 1 && (
                        <small className="gpuGood">
                          {sort === "Estimated total" &&
                          offers.filter((v) => Number.isFinite(total(v)))
                            .length > 1
                            ? "Lowest entered estimate"
                            : sort === "Hourly price"
                              ? "Lowest hourly rate"
                              : ""}
                        </small>
                      )}
                      <small>
                        {o.provider} · {o.vendor}
                      </small>
                      <small>{o.region}</small>
                    </div>
                    <div>
                      <strong>{money(o.hourly)}/h</strong>
                      <small>
                        {Number.isFinite(total(o))
                          ? money(total(o)) + " total"
                          : "— total"}
                      </small>
                    </div>
                    <input
                      type="number"
                      step=".1"
                      min="0"
                      aria-label={
                        "Seconds per frame " + o.vendor + " " + o.model
                      }
                      placeholder="s/frame"
                      title="Measured seconds per frame"
                      value={times[quoteKey(o)] || ""}
                      onChange={(e) =>
                        timings({ ...times, [quoteKey(o)]: e.target.value })
                      }
                    />
                    <div>
                      <button
                        onClick={() => {
                          price(String(o.hourly));
                          confirm(false);
                        }}
                      >
                        Use rate
                      </button>
                      <External url={o.link} text="Rent" />
                    </div>
                  </div>
                ))}
                {!offers.length && (
                  <p>
                    No matching offers. Check the filters or try again later.
                  </p>
                )}
              </div>
              <p>
                Enter measured seconds per frame for each GPU to compare the
                full timeline. Totals exclude setup, idle time, storage,
                transfers and taxes.
              </p>
            </>
          )}
          <div className="gpuLinks">
            <External url="https://cloud.vast.ai/create/" text="Vast.ai" />
            <External url="https://platform.shadeform.ai/" text="Shadeform" />
            <External url="https://console.runpod.io/deploy" text="Runpod" />
          </div>
          <div className="gpuFree">
            <h3>Free community rendering</h3>
            <p>
              SheepIt shares work with volunteer computers. Queue, points and
              project restrictions apply. Only use projects you can share
              publicly.
            </p>
            <div className="gpuLinks">
              <button
                disabled={!!busy || !canBuild}
                onClick={() => send("scene")}
              >
                Build local .blend
              </button>
              <External
                url="https://www.sheepit-renderfarm.com/"
                text="Open SheepIt"
              />
            </div>
            <small>
              Download the .blend file from the queue and submit it yourself. No
              automatic upload.
            </small>
          </div>
        </section>
        <section>
          <h3>
            <Cable /> Connect a machine
          </h3>
          <p>
            Use a rented Linux GPU or your own worker. Linux needs Python 3,
            Blender 4.5 LTS and an NVIDIA driver with OptiX or CUDA.
          </p>
          <details>
            <summary>Set up SSH · {host}</summary>
            <p>
              Add the supplier’s SSH details to ~/.ssh/config. Use your own key
              and verify its server fingerprint with the provider before
              connecting.
            </p>
            <pre>
              {[
                "Host " + host,
                "  HostName YOUR_HOST",
                "  Port YOUR_PORT",
                "  User YOUR_USER",
                "  IdentityFile ~/.ssh/id_ed25519",
              ].join("\n")}
            </pre>
            <p>
              First verify <code>ssh {host}</code> in Terminal. Use a direct SSH
              endpoint that supports commands.
            </p>
          </details>
          <button
            className="gpuProbe"
            disabled={!!busy || offline}
            onClick={() =>
              act("Connecting", async () => {
                connected(undefined);
                confirm(false);
                connected(await api("worlds/gpu/check", { check: true }));
              })
            }
          >
            <ShieldCheck />
            {busy === "Connecting" ? "Checking Blender…" : "Test connection"}
          </button>
          {worker && (
            <p className="gpuGood">
              {worker.host} · {worker.device}
            </p>
          )}
          <small>
            The check sends no scene data. Credentials stay in OpenSSH.
          </small>
          <div className="gpuFields">
            <label>
              Actual USD/hour
              <input
                type="number"
                min={0}
                step=".01"
                placeholder="Enter rate"
                value={rate}
                onChange={(e) => {
                  price(e.target.value);
                  confirm(false);
                }}
              />
            </label>
            <label>
              Timeout (min)
              <input
                type="number"
                min={1}
                max={1440}
                value={limit}
                onChange={(e) => {
                  duration(+e.target.value);
                  confirm(false);
                }}
              />
            </label>
          </div>
          <label>
            Send to GPU
            <select
              value={target}
              onChange={(e) => {
                select(e.target.value as typeof target);
                confirm(false);
              }}
            >
              <option value="still">Test current frame {frame}</option>
              <option value="shot">Selected angle · {active} frames</option>
              <option value="movie">Full timeline · {count} frames</option>
            </select>
          </label>
          {rateValid && limit > 0 && (
            <p>
              {money((+rate * limit) / 60)} for {limit} minutes of compute at
              this rate.
            </p>
          )}
          <p className="gpuWarn">
            The timeout ends processing only. Stop or destroy your rental at the
            provider to end compute charges. Storage can still cost extra.
          </p>
          {blocked && <small>{blocked}</small>}
          <label className="gpuCheck">
            <input
              type="checkbox"
              checked={confirmed}
              disabled={!worker || !!blocked || offline}
              onChange={(e) => confirm(e.target.checked)}
            />
            I authorize sending the packed scene and assets to {host} for this
            job.
          </label>
          <button
            className="wAction gpuSend"
            disabled={
              !!busy ||
              !worker ||
              !confirmed ||
              !!blocked ||
              offline ||
              !rateValid ||
              !Number.isInteger(limit) ||
              limit < 1 ||
              limit > 1440 ||
              !frames
            }
            onClick={() => send(target)}
          >
            Upload & render {frames} {frames === 1 ? "frame" : "frames"}
          </button>
          {warning && (
            <p role="alert" className="gpuWarn">
              {warning}
            </p>
          )}
        </section>
      </div>
    </dialog>
  );
}
