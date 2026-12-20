"""Reconstruct a reviewed mapped set in the existing headless Blender stage."""

import argparse
import hashlib
import json
import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from engine.core.config import DATA, ROOT, capabilities
from engine.geospatial.site import acquire, identify, load_site, sha, surface_grid
from engine.renderer.frames import background, valid

MAPS = {
    "diff": "b08a20dcb306d08ee7f4a05ec216b19b7fd37e95745998ec5f81ecedaac1f0e9",
    "nor_gl": "ce12d18f283f884f4be6f6c110f81582376049caada1e226958659d3d5fbaae1",
    "rough": "cb539b0f8fdc8c63241683e01c923eb040fa701ec4c60cff27b674294746ae67",
}
PROFILES = {
    "preview": (960, 540, 2),
    "production": (1920, 1080, 32),
    "cinematic": (3840, 2160, 96),
}


def prepare(cfg, source, fetch):
    site = load_site(cfg, source, fetch)
    files = {}
    for k, digest in MAPS.items():
        url = f"https://dl.polyhaven.org/file/ph-assets/Textures/jpg/2k/concrete_floor_02/concrete_floor_02_{k}_2k.jpg"
        path = source / (k + ".jpg")
        acquire(url, path, fetch, digest)
        files[k] = str(path)
        site["sources"][k] = {
            "name": "Concrete Floor 02",
            "creator": "Rob Tuytel / Poly Haven",
            "url": url,
            "licence": "CC0",
            "sha256": digest,
            "resolution": 2048,
        }
    return site, files


def credits(dest, info):
    manifest = json.loads(
        (ROOT / "assets/phase78-licences.json").read_text(encoding="utf8")
    )
    manifest["downloads"] = info["source"]
    manifest["control_references"] = [
        info["profile"]["chart"],
        info["profile"]["reference"]["source"],
    ]
    (dest / "licences.json").write_text(json.dumps(manifest, indent=2), encoding="utf8")
    lines = [a["attribution"] for a in manifest["assets"]]
    if "elevation" in info["source"]:
        lines.append(info["source"]["elevation"]["attribution"])
    (dest / "credits.txt").write_text("\n".join(lines) + "\n", encoding="utf8")


def execute(
    site, files, mode, samples, backend, indices, dest, *, threads=None, max_rss_mb=None
):
    cfg = site["profile"]
    width, height, default = PROFILES[mode]
    size = (width, height)
    settings = {
        "profile": "Preview"
        if mode == "preview"
        else "1080p"
        if mode == "production"
        else "4K",
        "fps": 24,
        "samples": samples or default,
        "backend": backend,
        "motion_blur": mode != "preview",
        "lod": "proxy" if mode == "preview" else "full",
    }
    job = {
        "site": site,
        "scene": {
            "environment": {"preset": cfg["id"]},
            "seed": cfg["seed"],
            "continuity": cfg["id"],
        },
        "settings": settings,
        "size": size,
        "length": 120,
        "maps": files,
        "models": {},
        "hdri": None,
    }
    version = {p.name: sha(p) for p in (ROOT / "engine/renderer/stage").glob("*.py")}
    digest = hashlib.sha256(
        json.dumps([job, version], sort_keys=True).encode()
    ).hexdigest()
    cache = DATA / "render_cache" / digest
    cache.mkdir(exist_ok=True, parents=True)
    print("Cache", cache, flush=True)
    dest.mkdir(exist_ok=True, parents=True)

    def image(i):
        return cache / f"{i:07d}.png"

    previous = dest / "provenance.json"
    if (dest / "reconstruction.mp4").exists() and (
        not previous.is_file()
        or json.loads(previous.read_text()).get("cache") != digest
    ):
        raise FileExistsError(
            "Export contains a different take. Use a new --out directory."
        )
    missing = [i for i in indices if not valid(image(i), size)]
    if not all(
        (cache / name).is_file() for name in ("scene.blend", "stage.json", "runs.jsonl")
    ):
        missing = list(indices)
    if missing:
        with TemporaryDirectory(dir=cache) as tmp:
            folder = Path(tmp)
            job.update(
                out=tmp, cache=str(cache), threads=threads, max_rss_mb=max_rss_mb
            )
            for f in background(job, missing, folder, lambda: None, print):
                path = folder / f"{f}.png"
                if not valid(path, size):
                    raise RuntimeError(f"Invalid frame {f}")
                path.replace(image(f))
                print("Rendered", f, flush=True)
    for name in ["scene.blend", "stage.json", "runs.jsonl"]:
        shutil.copy2(cache / name, dest / name)
    for i in indices:
        if len(indices) == 1 or i in [0, 60, 119]:
            shutil.copy2(image(i), dest / f"frame-{i:03d}.png")
    info = {
        "classification": "Illustrative reconstruction",
        "profile": cfg,
        "settings": settings,
        "cache": digest,
        "source": site["sources"],
        "audit": site["audit"],
    }
    info["requested_indices"] = list(indices)
    info["visual_approval"] = False
    info["resources"] = {"threads": threads, "max_rss_mb": max_rss_mb}
    (dest / "provenance.json").write_text(json.dumps(info, indent=2))
    credits(dest, info)
    if len(indices) == 120:
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-y",
                "-framerate",
                "24",
                "-i",
                str(cache / "%07d.png"),
                "-frames:v",
                "120",
                "-c:v",
                "libx264",
                "-pix_fmt",
                "yuv420p",
                "-crf",
                "15",
                "-metadata",
                "comment=Illustrative reconstruction. Map data © OpenStreetMap contributors, ODbL 1.0. https://www.openstreetmap.org/copyright",
                "-movflags",
                "+faststart",
                str(dest / "reconstruction.mp4"),
            ],
            check=True,
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("site", nargs="?", default="omdb")
    parser.add_argument("--fetch", action="store_true")
    parser.add_argument(
        "--elevation",
        action="store_true",
        help="Export regional HGT samples in local metric coordinates",
    )
    parser.add_argument("--profile", choices=PROFILES, default="preview")
    parser.add_argument("--samples", type=int)
    device = parser.add_mutually_exclusive_group()
    device.add_argument(
        "--gpu", action="store_true", help="Require a supported Cycles GPU"
    )
    device.add_argument(
        "--cpu", action="store_true", help="Force CPU even on a GPU host"
    )
    parser.add_argument("--threads", type=int)
    parser.add_argument("--max-rss-mb", type=int)
    parser.add_argument(
        "--time", help="ISO 8601 date, time and offset for lighting only"
    )
    parser.add_argument("--exposure", type=float)
    parser.add_argument("--haze", type=float)
    parser.add_argument(
        "--verify", action="store_true", help="Audit the finished movie and saved rig"
    )
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument("--still", type=int, choices=range(120))
    selection.add_argument("--film", action="store_true")
    parser.add_argument("--source", type=Path)
    parser.add_argument("--out", type=Path)
    opts = parser.parse_args()
    if opts.verify and not opts.film:
        parser.error("--verify requires --film")
    if opts.threads is not None and not 1 <= opts.threads <= 1024:
        parser.error("Use 1 to 1024 threads")
    if opts.max_rss_mb is not None and opts.max_rss_mb < 256:
        parser.error("Expected at least 256 MiB")
    cfg = identify(opts.site)
    if not cfg or opts.site.casefold() not in {
        alias.casefold() for alias in cfg["aliases"]
    }:
        parser.error("Unknown location. Use a mapped name or airport code.")
    if opts.time:
        cfg["time"] = opts.time
    for key, value, lo, hi in [
        ("exposure", opts.exposure, -8, 8),
        ("haze", opts.haze, 0, 0.005),
    ]:
        if value is not None:
            if not lo <= value <= hi:
                parser.error(f"{key} must be between {lo} and {hi}")
            cfg["light"][key] = value
    if opts.samples is not None and not 1 <= opts.samples <= 1024:
        parser.error("Invalid samples")
    src = (opts.source or DATA / "locations" / cfg["id"]).resolve()
    dest = (opts.out or DATA / "outputs" / cfg["id"] / opts.profile).resolve()
    hardware = capabilities()
    backend = "GPU" if opts.gpu or (not opts.cpu and hardware["gpu"]) else "CPU"
    print(
        f"Illustrative reconstruction · {backend} · independent visual review required",
        flush=True,
    )
    s, m = prepare(cfg, src, opts.fetch)
    if opts.elevation:
        grid = surface_grid(cfg, src, opts.fetch)
        dest.mkdir(parents=True, exist_ok=True)
        (dest / "surface.json").write_text(json.dumps(grid))
        s["sources"]["elevation"] = {k: v for k, v in grid.items() if k != "xyz_m"}
    indices = (
        [opts.still]
        if opts.still is not None
        else list(range(120))
        if opts.film
        else [0, 60, 119]
    )
    execute(
        s,
        m,
        opts.profile,
        opts.samples,
        backend,
        indices,
        dest,
        threads=opts.threads,
        max_rss_mb=opts.max_rss_mb,
    )
    (dest / "hardware.json").write_text(json.dumps(hardware, indent=2))
    if opts.verify:
        from scripts.verify_location import verify

        verify(dest)


if __name__ == "__main__":
    main()
