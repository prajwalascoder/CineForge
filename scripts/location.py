"""Reconstruct a reviewed mapped set in the existing headless Blender stage."""

import argparse
import json
import re
import shutil
import subprocess
import time
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

from engine.core.config import DATA, ROOT, capabilities
from engine.geospatial.site import acquire, identify, load_site, sha, surface_grid
from engine.renderer.frames import background, valid
from scripts import location_evidence as evidence

MAPS = json.loads((ROOT / "assets/concrete_floor_02.json").read_text())
PROFILES = {
    "preview": (960, 540, 16),
    "production": (1920, 1080, 128),
    "cinematic": (3840, 2160, 256),
}


def map_resolution(cfg, width):
    # Retain one mip across the path. At the low end of the descent the
    # nearest visible ground cannot be closer than the camera height.
    camera = cfg["camera"]
    near = min(camera[k][2] for k in ("start", "control", "end"))
    if near <= 0:
        raise ValueError("Camera intersects the apron")
    target = width * camera["lens"] / 36 * 6 / near * 1.65
    return next((size for size in (2048, 4096, 8192) if target <= size), 8192)


def prepare(cfg, source, fetch, resolution=2048):
    site = load_site(cfg, source, fetch)
    files = {}
    for k, (length, digest) in MAPS[str(resolution)].items():
        level = f"{resolution // 1024}k"
        url = f"https://dl.polyhaven.org/file/ph-assets/Textures/jpg/{level}/concrete_floor_02/concrete_floor_02_{k}_{level}.jpg"
        path = source / (f"{k}.jpg" if resolution == 2048 else f"{k}-{resolution}.jpg")
        if k == "disp" and not path.exists() and not fetch and resolution == 2048:
            # Existing 7.8A caches have the three base maps only.
            print(
                "7.8A cache: bump height missing. Run --fetch to add displacement.",
                flush=True,
            )
            continue
        acquire(url, path, fetch, digest)
        if path.stat().st_size != length:
            raise ValueError("Unexpected size for " + k)
        files[k] = str(path)
        site["sources"][k] = {
            "name": "Concrete Floor 02",
            "creator": "Rob Tuytel / Poly Haven",
            "url": url,
            "licence": "CC0",
            "sha256": digest,
            "resolution": resolution,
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
    site,
    files,
    mode,
    samples,
    backend,
    indices,
    dest,
    *,
    threads=None,
    max_rss_mb=None,
    threshold=None,
    png=False,
    cancel_file=None,
    job_id=None,
    force=False,
    resume=None,
    blender_version=None,
    progress=print,
    on_frame=None,
    cancel=None,
    verify=False,
    reviewed=None,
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
        "threshold": threshold
        if threshold is not None
        else {"preview": 0.085, "production": 0.035, "cinematic": 0.015}[mode],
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
    job_id = job_id or uuid4().hex
    revision = evidence.source()
    inputs = evidence.key([job, revision["sha256"], blender_version])
    if resume and resume["inputs_sha256"] != inputs:
        raise ValueError(
            "Source, assets, Blender or settings changed. Start a fresh job."
        )
    if resume and (force or not re.fullmatch(r"[0-9a-f]{64}", resume["cache"])):
        raise ValueError("Invalid cache reference")
    digest = (
        resume["cache"]
        if resume
        else evidence.key([inputs, job_id if force else "shared"])
    )
    job.update(build_id=job_id, inputs_sha256=inputs)
    cache = DATA / "render_cache" / digest
    cache.mkdir(exist_ok=True, parents=True)
    dest.mkdir(exist_ok=True, parents=True)
    if (dest / "reconstruction.mp4").exists():
        raise FileExistsError("Preserve previous movie. Choose a new job directory.")
    info = {
        "job_id": job_id,
        "created_utc": evidence.now(),
        "revision": revision,
        "blender_version": blender_version,
        "inputs_sha256": inputs,
        "forced": force,
        "resume_of": resume and resume["job_id"],
        "classification": "Illustrative reconstruction",
        "profile": cfg,
        "settings": settings,
        "cache": digest,
        "size": size,
        "source": site.get("sources", {}),
        "audit": site.get("audit", {}),
        "requested_indices": list(indices),
        "visual_approval": False,
        "reviewed_stills_job": reviewed and reviewed["job_id"],
        "resources": {"threads": threads, "max_rss_mb": max_rss_mb},
        "frames": {},
        "status": "running",
    }
    progress(f"Job {job_id} · {dest} · cache {digest}")
    with evidence.record_run(cache, dest, info):
        _render(
            job,
            indices,
            cache,
            dest,
            info,
            progress,
            on_frame,
            cancel,
            cancel_file,
            png,
            verify,
            reviewed,
        )
    return info


def _render(
    job,
    indices,
    cache,
    dest,
    info,
    progress,
    on_frame,
    cancel,
    cancel_file,
    png,
    verify,
    reviewed,
):
    cfg = info["profile"]
    size = job["size"]
    inputs, job_id = info["inputs_sha256"], info["job_id"]
    record = dest / "provenance.json"

    def image(i):
        return cache / f"{i:07d}.png"

    def cached(i):
        try:
            data = json.loads(image(i).with_suffix(".json").read_text())
            if (
                data["inputs_sha256"] == inputs
                and data["index"] == i
                and valid(image(i), size)
                and sha(image(i)) == data["sha256"]
            ):
                info["frames"][str(i)] = data
                return True
        except (OSError, KeyError, ValueError, TypeError):
            pass
        return False

    try:
        stage = json.loads((cache / "stage.json").read_text())
        evidence.validate_stage(stage, job)
        reusable = (
            (cache / "runs.jsonl").is_file()
            and (cache / "blender.log").is_file()
            and sha(cache / "scene.blend") == (cache / "blend.sha256").read_text()
        )
    except (OSError, KeyError, ValueError, TypeError):
        reusable = False
    missing = [i for i in indices if info["forced"] or not reusable or not cached(i)]
    if reviewed and (
        reviewed["inputs_sha256"] != inputs
        or any(
            info["frames"].get(str(i), {}).get("sha256")
            != reviewed["frames"][str(i)]["sha256"]
            for i in (0, 60, 119)
        )
    ):
        raise ValueError(
            "Reviewed frames no longer match. Render new inspection stills."
        )
    info["reused"] = sorted(map(int, info["frames"]))
    evidence.write(record, info)

    def check_cancel():
        if cancel:
            cancel()
        if cancel_file and cancel_file.exists():
            raise InterruptedError("Cancelled. Remove the flag and rerun to resume.")

    check_cancel()
    progress(f"Validated {len(indices) - len(missing)}/{len(indices)} cached frames")
    if missing or not indices:
        with TemporaryDirectory(dir=cache) as tmp:
            folder = Path(tmp)
            job.update(out=tmp, cache=str(cache), **info["resources"])
            started = time.monotonic()
            for count, f in enumerate(
                background(job, missing, folder, check_cancel, progress), 1
            ):
                path = folder / f"{f}.png"
                if not valid(path, size):
                    raise RuntimeError(f"Invalid frame {f}")
                if count == 1:
                    evidence.validate_stage(
                        json.loads((cache / "stage.json").read_text()), job
                    )
                    (cache / "blend.sha256").write_text(sha(cache / "scene.blend"))
                path.replace(image(f))
                data = {
                    "index": f,
                    "built_by": job_id,
                    "rendered_utc": evidence.now(),
                    "sha256": sha(image(f)),
                    "inputs_sha256": inputs,
                }
                evidence.write(image(f).with_suffix(".json"), data)
                info["frames"][str(f)] = data
                evidence.write(record, info)
                if on_frame:
                    on_frame(image(f), len(info["frames"]), len(indices))
                eta = round(
                    (time.monotonic() - started) / count * (len(missing) - count)
                )
                progress(
                    f"Rendered {f} · {count}/{len(missing)} missing frames · ETA {eta}s"
                )
    stage = json.loads((cache / "stage.json").read_text())
    evidence.validate_stage(stage, job)
    if (missing or not indices) and stage["build_id"] != job_id:
        raise ValueError("Blender did not build the requested job")
    if set(map(int, info["frames"])) != set(indices):
        raise ValueError("Incomplete render")
    info["scene_sha256"] = sha(cache / "scene.blend")
    info["scene_built_by"] = stage["build_id"]
    for name in ["scene.blend", "stage.json"]:
        shutil.copy2(cache / name, dest / name)
    for i in indices:
        if png:
            folder = dest / "png"
            folder.mkdir(exist_ok=True)
            shutil.copy2(image(i), folder / f"{cfg['id']}-{i:04d}.png")
        if len(indices) == 1 or i in [0, 60, 119]:
            shutil.copy2(image(i), dest / f"frame-{i:03d}.png")
    evidence.write(record, info)
    credits(dest, info)
    if list(indices) == list(range(120)):
        check_cancel()
        if len({f["sha256"] for f in info["frames"].values()}) != 120:
            raise ValueError("Repeated frames detected")
        if any(sha(image(i)) != info["frames"][str(i)]["sha256"] for i in indices):
            raise ValueError("Frames changed before assembly")
        progress("Encoding verified frame sequence")
        movie = dest / "encoding.mp4"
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
                str(movie),
            ],
            check=True,
        )

        info["video"] = evidence.probe(movie, size)
        info["video"]["decoded_mean_abs_error_rgb"] = evidence.match_stills(
            movie, dest, size
        )
        check_cancel()
        if verify:
            from scripts.verify_location import verify as audit

            audit(dest, movie=movie)
        movie.replace(dest / "reconstruction.mp4")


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
    parser.add_argument(
        "--threshold", type=float, help="Adaptive noise threshold (0.001 to 1)"
    )
    parser.add_argument("--texture", type=int, choices=(2048, 4096, 8192))
    parser.add_argument(
        "--png", action="store_true", help="Publish lossless PNG sequence"
    )
    parser.add_argument(
        "--cancel-file", type=Path, help="Create this file to cancel at the next poll"
    )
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
    selection.add_argument(
        "--check-scene",
        action="store_true",
        help="Build an editable project and evaluate contact over 120 frames without rendering pixels",
    )
    parser.add_argument("--source", type=Path)
    parser.add_argument("--out", type=Path)
    cache_mode = parser.add_mutually_exclusive_group()
    cache_mode.add_argument(
        "--force", action="store_true", help="Rebuild in an isolated cache"
    )
    cache_mode.add_argument(
        "--resume", help="Use only matching frames from this job ID"
    )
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
    base = (opts.out or DATA / "outputs" / cfg["id"]).resolve() / opts.profile
    job_id = uuid4().hex
    dest = base / job_id
    resume = None
    if opts.resume:
        if len(opts.resume) != 32 or any(
            c not in "0123456789abcdef" for c in opts.resume
        ):
            parser.error("Expected 32 lowercase hexadecimal characters")
        resume = json.loads((base / opts.resume / "provenance.json").read_text())
    hardware = capabilities()
    backend = "GPU" if opts.gpu or (not opts.cpu and hardware["gpu"]) else "CPU"
    print(
        f"Illustrative reconstruction · {backend} · independent visual review required",
        flush=True,
    )
    if opts.threshold is not None and not 0.001 <= opts.threshold <= 1:
        parser.error("Invalid noise threshold")
    resolution = opts.texture or map_resolution(cfg, PROFILES[opts.profile][0])
    s, m = prepare(cfg, src, opts.fetch, resolution)
    if opts.profile != "preview" and "disp" not in m:
        parser.error("Full material set required. Run with --fetch.")
    if opts.elevation:
        grid = surface_grid(cfg, src, opts.fetch)
        dest.mkdir(parents=True, exist_ok=True)
        (dest / "surface.json").write_text(json.dumps(grid))
        s["sources"]["elevation"] = {k: v for k, v in grid.items() if k != "xyz_m"}
    indices = (
        []
        if opts.check_scene
        else [opts.still]
        if opts.still is not None
        else list(range(120))
        if opts.film
        else [0, 60, 119]
    )
    dest.mkdir(parents=True, exist_ok=True)
    evidence.write(dest / "hardware.json", hardware)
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
        threshold=opts.threshold,
        png=opts.png,
        cancel_file=opts.cancel_file,
        verify=opts.verify,
        force=opts.force,
        resume=resume,
        job_id=job_id,
        blender_version=hardware["blender"],
    )
    if opts.check_scene:
        from scripts.verify_location import inspect_scene

        inspect_scene(dest)
    print("Completed", dest / "reconstruction.mp4" if opts.film else dest)


if __name__ == "__main__":
    main()
