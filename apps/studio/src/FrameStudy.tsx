import { useRef, useState } from "react";
import { media, type Asset, notify } from "./model";

// Measurements are intentionally descriptive. A bright side of an image is
// not reliable evidence of the position of the physical source of light.
export function frameStats(data: Uint8ClampedArray, width: number) {
  const values = [0, 0, 0, 0];
  const colors = new Map<number, number>();
  const height = data.length / (4 * width);
  for (let i = 0; i < data.length; i += 4) {
    const x = (i / 4) % width,
      y = Math.floor(i / (4 * width));
    const r = data[i],
      g = data[i + 1],
      b = data[i + 2];
    const luma = 2126 * r + 7152 * g + 722 * b;
    values[x < width / 2 ? 0 : 1] += luma;
    values[y < height / 2 ? 2 : 3] += luma;
    const bin = (r >> 5) * 256 + (g >> 5) * 16 + (b >> 5);
    colors.set(bin, (colors.get(bin) || 0) + 1);
  }
  const palette = [...colors.entries()]
    .sort((a, b) => b[1] - a[1])
    .slice(0, 5)
    .map(
      ([bin]) =>
        "#" +
        [8, 4, 0]
          .map((s) => (((bin >> s) & 15) * 32 + 16).toString(16))
          .join(""),
    );
  return {
    palette,
    light: values.map((v) => Math.round((v * 2) / (10000 * width * height))),
  };
}

export function FrameStudy({
  asset,
  at,
  onPin,
}: {
  asset: Asset;
  at: number;
  onPin: (t: number) => void;
}) {
  const video = useRef<HTMLVideoElement>(null);
  const image = useRef<HTMLImageElement>(null);
  const [sample, setSample] = useState<ReturnType<typeof frameStats>>();
  function measure() {
    try {
      const src = video.current || image.current;
      if (!src) return;
      const w = video.current?.videoWidth || image.current?.naturalWidth;
      const h = video.current?.videoHeight || image.current?.naturalHeight;
      if (!w || !h) throw new Error("Wait for the reference to load.");
      video.current?.pause();
      const canvas = document.createElement("canvas");
      canvas.width = 320;
      canvas.height = Math.max(2, Math.min(640, 2 * Math.round((160 * h) / w)));
      const ctx = canvas.getContext("2d")!;
      ctx.drawImage(src, 0, 0, canvas.width, canvas.height);
      setSample(
        frameStats(
          ctx.getImageData(0, 0, canvas.width, canvas.height).data,
          canvas.width,
        ),
      );
      const time = video.current?.currentTime || 0;
      if (time !== at) onPin(time);
    } catch (e) {
      notify(e);
    }
  }
  return (
    <div className="stack">
      <small>
        Reference only · {asset.name} · {asset.license}
      </small>
      {asset.category === "video" ? (
        <video
          ref={video}
          controls
          src={media(asset.id)}
          onLoadedMetadata={(e) => {
            e.currentTarget.currentTime = at;
          }}
          onPlay={() => setSample(undefined)}
          onSeeking={() => setSample(undefined)}
          style={{ width: "100%" }}
        />
      ) : (
        <img
          ref={image}
          src={media(asset.id)}
          alt="Cut reference"
          style={{ width: "100%" }}
        />
      )}
      <button className="secondary" onClick={measure}>
        {asset.category === "video"
          ? "Pin and measure frame"
          : "Measure reference"}
      </button>
      {asset.category === "video" && <small>Pinned at {at.toFixed(3)} s</small>}
      {sample && (
        <>
          <div className="row" aria-label="Reference palette">
            {sample.palette.map((color) => (
              <span
                key={color}
                title={color}
                style={{ backgroundColor: color, height: 18, flex: 1 }}
              />
            ))}
          </div>
          <small>
            Mean brightness out of 255 · left {sample.light[0]} / right{" "}
            {sample.light[1]} · top {sample.light[2]} / bottom {sample.light[3]}
          </small>
        </>
      )}
    </div>
  );
}
