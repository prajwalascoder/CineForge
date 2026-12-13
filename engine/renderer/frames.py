import json
import os
import subprocess
import textwrap
import time
from functools import lru_cache
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory

import psutil
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

from engine.core.config import BLENDER, DATA, ROOT, run
from engine.core.models import Object
from engine.geospatial.route import route_frame
from engine.motion_graphics import charts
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

    if s.template == "title":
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


def blender_frames(seg, p, files, indices, tmp, cancel):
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
    job = {
        "scene": data,
        "settings": p.settings.model_dump(),
        "size": p.settings.size,
        "clips": {
            k: [str(path), a.up_axis]
            for k, (a, path) in files.items()
            if a.category == "animation"
        },
        "models": {
            k: str(path)
            for k, (a, path) in files.items()
            if a.category == "model" and k in model_ids
        },
        "characters": {c.id: c.model_dump() for c in p.characters},
        "length": seg.length,
        "frames": indices,
        "out": str(tmp),
        "cache": str(tmp.parent),
        "hdri": str(files[s.environment.hdri][1]) if s.environment.hdri else None,
        "axes": {k: a.up_axis for k, (a, _) in files.items() if a.category == "model"},
    }
    spec = tmp / "job.json"
    log = tmp.parent / "blender.log"
    script = "stage/main.py" if s.cinematic else "blender_scene.py"
    remaining = list(indices)
    for backend in dict.fromkeys([p.settings.backend, "CPU"]):
        if backend == "EEVEE" and not eevee_ready():
            with log.open("a") as f:
                print("EEVEE draw test failed. Using Cycles CPU.", file=f)
            continue
        attempted = remaining.copy()
        job["frames"] = remaining
        job["settings"]["backend"] = backend
        spec.write_text(json.dumps(job))
        begin = time.monotonic()
        peak = 0
        with log.open("a") as f:
            proc = subprocess.Popen(
                [
                    BLENDER,
                    "-b",
                    "--factory-startup",
                    "--disable-autoexec",
                    "--python-exit-code",
                    "1",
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
                                "frames": len(attempted) - len(remaining),
                                "backend": backend,
                                "exit": proc.returncode,
                                "requested": attempted,
                            }
                        ),
                        file=metrics,
                    )
        if not remaining:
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


def frames(seg, p, files, progress, cancel):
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
            missing = [i for i, file in paths.items() if not valid(file, size)]
            for _ in range(len(batch) - len(missing)):
                progress(True)
            pending = (
                blender_frames(seg, p, files, missing, tmp, cancel)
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
                if photo is not None:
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
                    t = (s.media_offset + i / p.settings.fps) % duration
                    raw = run(
                        [
                            "ffmpeg",
                            "-loglevel",
                            "error",
                            "-stream_loop",
                            "-1",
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
                        and s.template == "character"
                        and p.settings.samples < 4
                    ):
                        im = Image.blend(
                            im, im.filter(ImageFilter.MedianFilter(3)), 0.84
                        )
                    frame_file.unlink()
                    (tmp / f"{i}.ready").unlink()
                finish(im, seg, p, i).save(tmp / "next.jpg", quality=95, subsampling=0)
                os.replace(tmp / "next.jpg", path)
                progress(False)
            output.extend(paths.values())
    return output
