import json
import math
import os
import subprocess
import textwrap
import time
from dataclasses import replace
from functools import lru_cache
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory

import psutil
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

from engine.core.config import BLENDER, DATA, ROOT, run
from engine.core.models import Object
from engine.geospatial.route import route_frame
from engine.motion_graphics import charts, editorial
from engine.scene_compiler.motion import stage_data


def picture(im, scene, size, u, camera):
    w, h = size
    iw, ih = im.size
    k = camera.preset
    u = u * u * (3 - 2 * u)
    z = {
        "Dolly in": 1 + 0.18 * u,
        "Dolly out": 1.18 - 0.18 * u,
        "Static": 1,
        "Close-up": 1.3,
        "Tracking shot": 1 + 0.065 * u,
    }.get(k, 1.14)
    z *= max(0.5, camera.focal_length_mm / 50) ** 0.42
    f = max(w / iw, h / ih) * z
    x = {"Pan left": 1 - u, "Pan right": u, "Tracking shot": 0.5 + 0.2 * u}.get(k, 0.5)
    left = (iw - w / f) * x
    top = (ih - h / f) * 0.5
    im = im.transform(
        size,
        Image.Transform.AFFINE,
        (1 / f, 0, left, 0, 1 / f, top),
        Image.Resampling.BICUBIC,
    )
    tint = {
        "Low key": "#091125",
        "Cool dusk": "#3463b5",
        "Moonlight": "#11275d",
        "Overcast": "#7c8996",
        "Studio": "#e1edff",
        "Golden hour": "#ff9843",
    }.get(scene.lighting.preset)
    if tint:
        im = Image.blend(
            im,
            Image.new("RGB", size, tint),
            0.025 if scene.lighting.preset == "Golden hour" else 0.12,
        )
    return ImageEnhance.Brightness(im).enhance(scene.lighting.intensity / 100)


def typeface(h, bold=True):
    return ImageFont.truetype(
        str(ROOT / "assets" / ("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf")),
        max(9, int(h)),
    )


def finish(image, seg, p, i):
    s = seg.scene
    w, h = image.size
    scale = min(w, h)
    t = i / p.settings.fps
    d = ImageDraw.Draw(image, "RGBA")

    def title(txt, x, y, sz, anchor, wrap, bold=True):
        label = "\n".join(textwrap.wrap(txt, width=wrap))
        d.multiline_text(
            (x, y),
            label,
            "white",
            font=typeface(sz, bold),
            anchor=anchor,
            stroke_width=max(1, scale // 460),
            stroke_fill=(0, 0, 0, 160),
            align="center" if anchor == "mm" else "left",
        )

    if s.template == "title" and not s.direction:
        title(
            s.title,
            w / 2,
            h * (0.5 + 0.06 * max(0, 1 - t) ** 3),
            scale * 0.078,
            "mm",
            int(w / scale * 19),
        )
    if s.overlay:
        x = w * 0.07 - w * 0.04 * max(0, 1 - 2 * t) ** 2
        d.rectangle((x, h * 0.65, x + scale * 0.15, h * 0.66), "#5af2c5")
        title(s.overlay, x, h * 0.69, scale * 0.046, "la", int(w / scale * 30))
    if p.settings.subtitles and s.narration:
        words = s.narration.split()
        lines = [" ".join(words[k : k + 9]) for k in range(0, len(words), 9)]
        title(
            lines[min(len(lines) - 1, int(i * len(lines) / seg.length))],
            w / 2,
            h * 0.86,
            scale * 0.044,
            "mm",
            int(w / scale * 31),
            False,
        )
    if s.transition == "Fade":
        image = ImageEnhance.Brightness(image).enhance(
            min(1, 3 * t, 3 * (seg.length - i - 1) / p.settings.fps)
        )
        d = ImageDraw.Draw(image, "RGBA")
    label = {
        "Verified event": "RECONSTRUCTION",
        "Speculative": "SPECULATIVE RECONSTRUCTION",
        "Illustrative": "ILLUSTRATION",
        "Reconstruction": "RECONSTRUCTION",
    }[s.classification]
    if s.direction:
        if s.direction.fictional:
            label = "FICTIONAL SCENARIO"
        if s.direction.visual == "parallax":
            label = "2.5D PHOTO RECONSTRUCTION"
        if s.direction.visual == "archive":
            label = "LICENSED FOOTAGE"
    d.text(
        (w * 0.96, h * 0.045),
        label,
        font=typeface(scale * 0.023),
        anchor="ra",
        fill=(255, 255, 255, 195),
        stroke_width=1,
        stroke_fill=(0, 0, 0, 110),
    )
    if s.template == "route" and s.asset_id == "land":
        d.text(
            (w * 0.04, h * 0.94),
            "Made with Natural Earth",
            font=typeface(scale * 0.024, False),
            fill="#98a6b4",
        )
    return image


@lru_cache(maxsize=1)
def eevee_ready():
    try:
        return b"EEVEE_DRAW_OK" in run(
            [
                BLENDER,
                "-b",
                "--factory-startup",
                "--disable-autoexec",
                "--python-exit-code",
                "1",
                "-P",
                str(ROOT / "engine/renderer/stage/probe_eevee.py"),
            ],
            timeout=40,
        )
    except (OSError, subprocess.SubprocessError):
        return False


def blender_frames(seg, p, files, indices, tmp, cancel, stage=None):
    if not BLENDER:
        raise ValueError(
            "Blender unavailable. Install Blender 4.5 LTS or set BLENDER_BIN."
        )
    s = seg.scene

    data = stage_data(s) if s.cinematic else s.model_dump()
    if not data["objects"]:
        data["objects"] = [
            Object(
                asset_id=s.asset_id if s.template == "model" else s.template,
                position=(0, 0, 4 if s.template == "aircraft" else 0),
                animation={
                    "aircraft": "bank",
                    "vehicle": "drive",
                    "character": "wave",
                }.get(s.template, "orbit"),
            ).model_dump()
        ]
    model_ids = {o["asset_id"] for o in data["objects"]}
    clip_ids = {o.clip_id for o in s.objects if o.clip_id}
    clip_ids.update(layer.clip_id for o in s.objects if o.motion for layer in o.motion.layers)
    job = {
        "scene": data,
        "maps": {
            k: str(files[k][1])
            for v in s.film.surfaces.values()
            for k in v.maps.values()
        }
        if s.film
        else {},
        "settings": p.settings.model_dump(),
        "size": p.settings.size,
        "clips": {
            k: [str(path), a.up_axis]
            for k, (a, path) in files.items()
            if a.category in ("animation", "model")
            and k in clip_ids
        },
        "models": {
            k: str(path)
            for k, (a, path) in files.items()
            if a.category == "model" and k in model_ids
        },
        "characters": {c.id: c.model_dump() for c in p.characters if c.id in model_ids},
        "length": seg.length,
        "frames": indices,
        "out": str(tmp),
        "cache": str(tmp.parent),
        "hdri": str(files[s.environment.hdri][1]) if s.environment.hdri else None,
        "axes": {k: a.up_axis for k, (a, _) in files.items() if a.category == "model"},
    }
    if s.projection:
        job["planes"] = []
        # Bake manually separated layers to portable, orientation-corrected PNGs.
        for k, depth in zip(
            s.projection.images, (s.projection.near, s.projection.far), strict=True
        ):
            with Image.open(files[k][1]) as source:
                image = ImageOps.exif_transpose(source).convert("RGB")
            if depth == s.projection.near:
                with Image.open(files[s.direction.depth_mask][1]) as mask:
                    image.putalpha(
                        ImageOps.exif_transpose(mask).convert("L").resize(image.size)
                    )
            path = tmp / f"plane-{len(job['planes'])}.png"
            image.save(path)
            job["planes"].append([str(path), depth])
    yield from background(job, indices, tmp, cancel, stage, cinematic=s.cinematic)


def background(job, indices, tmp, cancel, stage=None, *, cinematic=True):
    """Shared Blender subprocess, live frame stream and resource measurements."""
    script = "stage/main.py" if cinematic else "blender_scene.py"
    if not BLENDER:
        raise ValueError("Install Blender 4.5 LTS or set BLENDER_BIN")
    spec = tmp / "job.json"
    log = tmp.parent / "blender.log"
    remaining = list(indices)
    for backend in [job["settings"]["backend"]]:
        if backend == "EEVEE" and not eevee_ready():
            raise RuntimeError("Headless EEVEE draw failed. Select Cycles CPU explicitly.")
        attempted = remaining.copy()
        job["frames"] = remaining
        job["settings"]["backend"] = backend
        spec.write_text(json.dumps(job))
        stages = tmp / "stages.log"
        stages.unlink(missing_ok=True)
        emitted = 0
        if stage:
            stage("Compiling Blender scenes")
        begin = time.monotonic()
        peak = 0
        setup = None
        with log.open("a") as f:
            proc = subprocess.Popen(
                [
                    BLENDER,
                    "-b",
                    "--factory-startup",
                    "--disable-autoexec",
                    "--python-exit-code",
                    "1",
                    *(["--threads", str(job["threads"])] if job.get("threads") else []),
                    "--python",
                    str(ROOT / "engine/renderer" / script),
                    "--",
                    str(spec),
                ],
                stdout=f,
                stderr=subprocess.STDOUT,
            )
            try:
                while True:
                    exited = proc.poll() is not None
                    if not exited:
                        try:
                            peak = max(peak, psutil.Process(proc.pid).memory_info().rss)
                        except psutil.NoSuchProcess:
                            pass
                    if job.get("max_rss_mb") and peak > job["max_rss_mb"] * 1024**2:
                        raise MemoryError("Blender exceeded configured resident memory limit")
                    if stages.is_file():
                        lines = stages.read_text(encoding="utf8").split("\n")[:-1]
                        for name in lines[emitted:]:
                            if name == "Rendering frames":
                                setup = round(time.monotonic() - begin, 3)
                            if stage:
                                stage(name)
                        emitted = len(lines)
                    while remaining and (tmp / f"{remaining[0]}.ready").exists():
                        yield remaining.pop(0)
                    if exited:
                        break
                    cancel()
                    time.sleep(0.1)
            finally:
                if proc.poll() is None:
                    proc.terminate()
                    proc.wait()
                with (tmp.parent / "runs.jsonl").open("a") as metrics:
                    print(
                        json.dumps(
                            {
                                "seconds": round(time.monotonic() - begin, 3),
                                "peak_rss": peak,
                                "setup": setup,
                                "size": job["size"],
                                "environment": job["scene"]["environment"]["preset"],
                                "samples": job["settings"]["samples"],
                                "frames": len(attempted) - len(remaining),
                                "backend": "CPU viewport"
                                if job["settings"].get("viewport")
                                else backend,
                                "exit": proc.returncode,
                                "requested": attempted,
                            }
                        ),
                        file=metrics,
                    )
        if not remaining and proc.returncode == 0:
            return
    raise RuntimeError(log.read_text(errors="replace")[-1400:])


def valid(file, size):
    try:
        with Image.open(file) as image:
            if image.size != size:
                return False
            image.load()
        return True
    except (OSError, ValueError):
        return False


def valid_pose(data, moving):
    if not isinstance(data, dict):
        return False
    fields = {"position": 3, "quaternion_wxyz": 4}
    if moving:
        fields.update(velocity=3, angular_velocity_local=3)
    for key, size in fields.items():
        values = data.get(key)
        if (
            not isinstance(values, list)
            or len(values) != size
            or any(
                type(v) not in (int, float) or abs(v) > 1e30 or not math.isfinite(v)
                for v in values
            )
        ):
            return False
    return math.isclose(sum(x * x for x in data["quaternion_wxyz"]), 1, abs_tol=0.0001)


def frames(seg, p, files, progress, cancel, stage=None):
    s = seg.scene
    if not s.direction or not s.cinematic or seg.key == seg.plate:
        if (
            s.cinematic
            and not (DATA / "render_cache" / seg.plate / "scene.blend").is_file()
        ):
            seg = replace(seg, refresh=True)
        return raw_frames(seg, p, files, progress, cancel, stage)
    # Share the unlettered plate and camera telemetry across editorial revisions.
    dest = DATA / "render_cache" / seg.key
    dest.mkdir(exist_ok=True)
    plate = DATA / "render_cache" / seg.plate

    def telemetry():
        if s.simulation:
            with (plate / "motion.jsonl").open(encoding="utf-8") as source:
                header = json.loads(source.readline())
                if (
                    not isinstance(header, dict)
                    or header.get("version") != 1
                    or header.get("fps") != p.settings.fps
                    or header.get("seed") != s.seed
                    or header.get("simulation") != s.simulation.model_dump(mode="json")
                ):
                    raise ValueError("Invalid motion metadata")
                actors = {o.id for o in s.objects}
                for i in range(seg.length):
                    frame = json.loads(source.readline())
                    if (
                        not isinstance(frame, dict)
                        or frame.get("frame") != i
                        or frame.get("time") != s.simulation.start + i / p.settings.fps
                        or not isinstance(frame.get("entities"), dict)
                        or set(frame["entities"]) != actors
                        or any(
                            not valid_pose(data, i)
                            for data in frame["entities"].values()
                        )
                    ):
                        raise ValueError("Invalid motion sample")
        rows = json.loads((plate / "camera.json").read_bytes())
        if (
            not isinstance(rows, list)
            or len(rows) != seg.length
            or not all(
                isinstance(row, dict) and isinstance(row.get("at"), dict)
                for row in rows
            )
        ):
            raise ValueError("Incomplete camera tracking data")
        return rows

    try:
        coords = telemetry()
    except (OSError, ValueError):
        coords = None
    rerender = seg.refresh or coords is None or not (plate / "scene.blend").exists()
    inputs = raw_frames(
        replace(seg, key=seg.plate, refresh=rerender), p, files, progress, cancel, stage
    )
    if rerender:
        coords = telemetry()
    if stage:
        stage("Finishing scene")
    output = []
    with TemporaryDirectory(dir=dest) as folder:
        tmp = Path(folder) / "next.jpg"
        for i, path in enumerate(inputs, seg.start):
            cancel()
            result = dest / path.name
            if (
                rerender
                or not valid(result, p.settings.size)
                or path.stat().st_mtime_ns > result.stat().st_mtime_ns
            ):
                with Image.open(path) as raw:
                    painted = editorial.paint(
                        raw.convert("RGB"),
                        s,
                        s.direction.style or p.style or "Investigative",
                        i / p.settings.fps,
                        coords[i]["at"],
                    )
                finish(painted, seg, p, i).save(tmp, quality=96, subsampling=0)
                os.replace(tmp, result)
            output.append(result)
    return output


def raw_frames(seg, p, files, progress, cancel, stage=None):
    dest = DATA / "render_cache" / seg.key
    dest.mkdir(exist_ok=True)
    s = seg.scene
    source = files[s.asset_id][1] if s.asset_id else None
    size = p.settings.size
    photo = (
        ImageOps.exif_transpose(Image.open(source)).convert("RGB")
        if s.template == "photo"
        else None
    )
    output = []
    with TemporaryDirectory(dir=dest) as temp:
        tmp = Path(temp)
        batch_size = 360 if s.cinematic else 12
        for start in range(seg.start, seg.stop, batch_size):
            cancel()
            batch = range(start, min(seg.stop, start + batch_size))
            paths = {i: dest / f"{i:07}.jpg" for i in batch}
            missing = [
                i for i, file in paths.items() if seg.refresh or not valid(file, size)
            ]
            missing_set = set(missing)
            for i in batch:
                if i not in missing_set:
                    progress(True, paths[i])
            pending = (
                blender_frames(seg, p, files, missing, tmp, cancel, stage)
                if missing
                and s.template
                in ("aircraft", "character", "vehicle", "model", "engineering")
                else missing
            )
            for i in pending:
                cancel()
                path = paths[i]
                u = i / max(1, seg.length - 1)
                cam = s.camera
                for shot in s.shots:
                    if i >= shot.start * p.settings.fps:
                        cam = shot.camera
                if s.direction and s.direction.visual in ("timeline", "data"):
                    im = editorial.card(
                        size, s.direction.style or p.style or "Investigative"
                    )
                elif (
                    s.direction
                    and s.direction.visual == "parallax"
                    and not s.projection
                ):
                    with Image.open(files[s.direction.depth_mask][1]) as mask:
                        im = editorial.masked_photo(photo, mask, size, u)
                elif s.direction and s.direction.visual == "document":
                    im = ImageOps.contain(photo, size)
                    im = ImageOps.pad(im, size, color="#0d1923")
                elif photo is not None:
                    im = picture(photo, s, size, u, cam)
                elif s.template == "title":
                    im = ImageOps.colorize(
                        Image.linear_gradient("L").resize(size), "#142d40", "#070c16"
                    )
                elif s.template == "chart":
                    im = charts.frame(s, size, u)
                elif s.template == "route":
                    im = route_frame(s, source, size, u)
                elif s.template == "video":
                    duration = files[s.asset_id][0].duration
                    t = s.media_offset + i / p.settings.fps
                    if not s.direction:
                        t %= duration
                    raw = run(
                        [
                            "ffmpeg",
                            "-loglevel",
                            "error",
                            *([] if s.direction else ["-stream_loop", "-1"]),
                            "-ss",
                            str(t),
                            "-i",
                            str(source),
                            "-frames:v",
                            "1",
                            "-f",
                            "image2pipe",
                            "-c:v",
                            "png",
                            "-",
                        ]
                    )
                    im = picture(
                        Image.open(BytesIO(raw)).convert("RGB"), s, size, u, cam
                    )
                else:
                    frame_file = tmp / f"{i}.png"
                    im = Image.open(frame_file).convert("RGB")
                    if (
                        s.cinematic
                        and p.settings.profile == "Preview"
                        and not s.film
                        and s.template == "character"
                        and p.settings.samples < 4
                    ):
                        im = Image.blend(
                            im, im.filter(ImageFilter.MedianFilter(3)), 0.84
                        )
                    if s.film:
                        from engine.compositor.grade import grade

                        im = grade(im, s.film, i)
                    frame_file.unlink()
                    (tmp / f"{i}.ready").unlink()
                if s.direction and not s.cinematic:
                    im = editorial.paint(
                        im,
                        s,
                        s.direction.style or p.style or "Investigative",
                        i / p.settings.fps,
                        {},
                    )
                (im if s.direction and s.cinematic else finish(im, seg, p, i)).save(
                    tmp / "next.jpg", quality=95, subsampling=0
                )
                os.replace(tmp / "next.jpg", path)
                progress(False, path)
            output.extend(paths.values())
    return output
