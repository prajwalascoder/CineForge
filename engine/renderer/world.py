"""Reusable world jobs use CineForge's existing subprocess, queue and progress hooks."""

import hashlib
import json
import shutil
import subprocess
import time
from pathlib import Path
from typing import Literal

from engine.assets.worlds import load, resolve, save, sha
from engine.core.config import BLENDER, DATA, ROOT
from engine.core.models import Model
from engine.director.world import Plan
from engine.renderer import cloud_gpu
from engine.renderer.frames import background, valid
from engine.scene_compiler.world_shot import compile_world


class Request(Model):
    plan: Plan
    task: Literal["still", "scene", "movie", "shot"]
    frame: int = 0
    shot: int = 0
    offline: bool = False
    remote: cloud_gpu.Remote | None = None


class Job(Request):
    weather: dict


def prepare(req):
    if req.remote:
        if req.offline:
            raise ValueError("Disable offline mode before sending a scene")
        if req.remote.host != cloud_gpu.host():
            raise ValueError("Check the configured SSH host before submitting")
        if (
            req.task == "scene"
            or req.plan.format == "Blender"
            or req.plan.device != "GPU"
        ):
            raise ValueError(
                "Choose GPU and an image or video output for a remote render"
            )
    b = compile_world(req.plan, req.offline)
    if not b["weather"]["available"]:
        raise ValueError(
            "Weather unavailable. Choose a cached report or explicit manual values."
        )
    if not 0 <= req.frame < b["count"]:
        raise ValueError("Frame is outside the active timeline")
    if req.task == "shot" and not any(q["index"] == req.shot for q in b["shots"]):
        raise ValueError("Disabled shot")
    return Job(**req.model_dump(), weather=b["weather"])


def encode(dest, suffix, codec, start, n, p, cancel):
    output = dest / ("movie.mov" if codec == "ProRes" else "movie.mp4")
    opts = {
        "H264": ["libx264", "-crf", "16", "-pix_fmt", "yuv420p"],
        "H265": ["libx265", "-crf", "18", "-pix_fmt", "yuv420p", "-tag:v", "hvc1"],
        "ProRes": ["prores_ks", "-profile:v", "3", "-pix_fmt", "yuv422p10le"],
    }[codec]
    part = output.with_stem("encoding")
    with (dest / "ffmpeg.log").open("a") as log:
        proc = subprocess.Popen(
            [
                "ffmpeg",
                "-nostdin",
                "-v",
                "error",
                "-y",
                "-framerate",
                str(p.fps),
                "-start_number",
                str(start),
                "-i",
                str(dest / "frames" / ("%d." + suffix)),
                "-frames:v",
                str(n),
                "-an",
                "-c:v",
                *opts,
                "-threads",
                str(p.threads),
                "-movflags",
                "+faststart",
                str(part),
            ],
            stderr=log,
        )
        try:
            while proc.poll() is None:
                cancel()
                time.sleep(0.15)
        finally:
            if proc.poll() is None:
                proc.terminate()
                proc.wait()
    if proc.returncode:
        raise ValueError("Encoder failed. See ffmpeg.log")
    streams = json.loads(
        subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(part)]
        )
    )["streams"]
    v = streams[0]
    if (
        len(streams) != 1
        or int(v["nb_frames"]) != n
        or v["avg_frame_rate"] != str(p.fps) + "/1"
        or [v["width"], v["height"]] != p.size
        or abs(float(v["duration"]) - n / p.fps) > 0.001
    ):
        raise ValueError("Output verification failed")
    part.replace(output)
    return output


def run(key, job, update, cancel, on_frame):
    p = job.plan
    master = resolve(p.world, p.digest, True) / "master.blend"
    b = compile_world(p, weather=job.weather)
    dest = DATA / "outputs" / key
    out = dest / "frames"
    out.mkdir(exist_ok=True, parents=True)
    indices = range(p.count)
    if job.task == "still":
        indices = [job.frame]
    elif job.task == "scene" or p.format == "Blender":
        indices = []
    elif job.task == "shot":
        selected = next(q for q in b["shots"] if q["index"] == job.shot)
        indices = range(selected["first"], selected["last"] + 1)
    suffix = "exr" if p.format == "EXR" and job.task != "still" else "png"
    samples = {
        "draft": 3,
        "clean": 24,
        "production": 128,
        "cinematic": 256,
        "custom": p.samples,
    }[p.quality]
    if not BLENDER:
        raise ValueError("Install Blender 4.5 LTS")
    version = (
        subprocess.check_output([BLENDER, "-b", "--version"], timeout=20)
        .decode()
        .splitlines()[0]
    )
    revision = hashlib.sha256(
        (
            job.model_dump_json()
            + version
            + "".join(
                sha(f)
                for f in [
                    Path(__file__),
                    *(
                        [cloud_gpu.WORKER, Path(cloud_gpu.__file__)]
                        if job.remote
                        else []
                    ),
                    ROOT / "engine/scene_compiler/world_shot.py",
                    ROOT / "engine/director/world.py",
                    ROOT / "engine/renderer/stage/main.py",
                    ROOT / "engine/renderer/stage/recorded_world.py",
                    ROOT / "engine/renderer/stage/kit.py",
                    ROOT / "templates/fleets/omdb_fleet.json",
                ]
            )
        ).encode()
    ).hexdigest()
    manifest = dest / "manifest.json"
    if manifest.exists() and load(manifest)["digest"] != revision:
        raise ValueError("Source or Blender version changed. Submit a fresh job.")
    info = {
        "digest": revision,
        "job": key,
        "blender": version,
        "classification": "Illustrative reconstruction · review pending",
        "plan": p.model_dump(mode="json"),
        "compiled": b,
        "task": job.task,
        "samples": samples,
        "requested": len(indices),
        "remote": job.remote.model_dump() if job.remote else None,
        "started": time.time(),
    }
    save(manifest, info)

    def ready(f):
        file = out / f"{f}.{suffix}"
        receipt = out / f"{f}.sha"
        return file.is_file() and receipt.exists() and receipt.read_text() == sha(file)

    todo = []
    for i in indices:
        cancel()
        if not ready(i):
            todo.append(i)
    if (
        shutil.disk_usage(dest).free
        < len(todo) * p.size[0] * p.size[1] * (3 if suffix == "exr" else 0.35)
        + master.stat().st_size * 2
    ):
        raise ValueError(
            "Insufficient estimated disk space. Free space or render a shorter shot."
        )
    total = len(indices)
    done = total - len(todo)
    t = time.monotonic()
    spec = {
        "world_master": str(master),
        "compiled": b,
        "world_plan": p.model_dump(mode="json"),
        "image_format": "OPEN_EXR" if suffix == "exr" else "PNG",
        "scene": {
            "seed": 730,
            "continuity": p.digest,
            "environment": {"preset": b["kind"]},
        },
        "settings": {
            "backend": "CPU" if job.remote else p.device,
            "samples": samples,
            "fps": p.fps,
            "profile": "Production",
            "motion_blur": p.blur,
            "lod": "full",
        },
        "threads": p.threads,
        "max_rss_mb": p.memory_mb,
        "length": p.count,
        "size": p.size,
        "maps": {},
        "models": {},
        "hdri": None,
        "cache": str(dest),
        "out": str(out),
    }

    def stage_update(msg):
        update(round(96 * done / max(1, total), 2), msg)

    if job.remote and todo:
        stage_update("Checking remote Cycles GPU before transfer")
        check = cloud_gpu.probe()
        if check != {"host": job.remote.host, "device": job.remote.device}:
            raise ValueError(
                "Remote configuration changed. Reconnect before sending a scene."
            )
        cancel()
        # Build only the isolated, packed project locally. No CPU frames.
        list(background(spec, [], out, cancel, stage_update))
        deadline = time.monotonic() + 60 * job.remote.minutes
        began = time.monotonic()
        info["remote_started"] = time.time()
        save(manifest, info)
    for i in range(0, len(todo) or (1 if not total else 0), 480):
        chunk = todo[i : i + 480]
        for f in chunk:
            (out / f"{f}.ready").unlink(missing_ok=True)
        if job.remote:
            cancel()
            if time.monotonic() >= deadline:
                raise ValueError(
                    "GPU time limit reached. End the rental at the provider."
                )
            stage_update(f"Sending shot to {job.remote.host} · {len(chunk)} frames")
            stream = cloud_gpu.render(job.remote, chunk, out, suffix, cancel, deadline)
        else:
            stream = background(spec, chunk, out, cancel, stage_update)
        for f in stream:
            file = out / f"{f}.{suffix}"
            if suffix == "png":
                if not valid(file, tuple(p.size)):
                    raise ValueError(f"Failed to validate frame {f}")
                on_frame(file)
            else:
                dims = (
                    subprocess.check_output(
                        [
                            "ffprobe",
                            "-v",
                            "error",
                            "-show_entries",
                            "stream=width,height",
                            "-of",
                            "csv=p=0",
                            str(file),
                        ]
                    )
                    .decode()
                    .strip()
                )
                if dims != ",".join(map(str, p.size)):
                    raise ValueError("Invalid EXR dimensions")
            (out / f"{f}.sha").write_text(sha(file))
            done += 1
            eta = (total - done) * (time.monotonic() - t) / (done - total + len(todo))
            update(
                round(96 * done / total, 2),
                f"Frame {f} · {done}/{total} · estimated {eta / 60:.1f} min left",
            )
    cancel()
    if job.remote and todo:
        info["remote_seconds"] = round(time.monotonic() - began, 3)
        info["remote_frames"] = len(todo)
        info["compute_estimate_usd"] = round(
            info["remote_seconds"] * job.remote.hourly / 3600, 6
        )
    if sha(master) != p.digest:
        raise ValueError("Changed master")
    if total and not all(ready(f) for f in indices):
        raise ValueError("Frame recovery check failed")
    if (
        job.task in ("movie", "shot")
        and total
        and p.format in ("H264", "H265", "ProRes")
    ):
        update(98, "Encoding and checking video")
        file = encode(dest, suffix, p.format, indices[0], total, p, cancel)
    elif job.task == "still":
        file = out / f"{job.frame}.png"
    else:
        file = dest / "scene.blend"
    save(
        manifest,
        dict(
            info,
            output=file.relative_to(dest).as_posix(),
            sha256=sha(file),
            finished=time.time(),
        ),
    )
    update(100, f"{total} frames · {p.fps} fps · {file.name}")
