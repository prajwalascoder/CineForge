"""Evidence collected at the mapped renderer boundary, independent of Studio."""

import hashlib
import json
import shutil
import subprocess
import sys
from contextlib import contextmanager
from datetime import UTC, datetime
from fractions import Fraction
from pathlib import Path

from engine.core.config import ROOT
from engine.geospatial.site import sha


def now():
    return datetime.now(UTC).isoformat()


def write(path, data):
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, indent=2), encoding="utf8")
    tmp.replace(path)


def source():
    paths = [
        *sorted((ROOT / "engine/renderer/stage").glob("*.py")),
        ROOT / "engine/renderer/frames.py",
        ROOT / "engine/geospatial/site.py",
        ROOT / "scripts/location.py",
        Path(__file__),
        ROOT / "assets/concrete_floor_02.json",
    ]

    def git(*args):
        return subprocess.check_output(
            ["git", "-C", str(ROOT), *args], stderr=subprocess.DEVNULL, text=True
        ).strip()

    try:
        commit = git("rev-parse", "HEAD")
        dirty = bool(git("status", "--porcelain"))
    except (OSError, subprocess.CalledProcessError):
        commit = dirty = None
    return {
        "commit": commit,
        "dirty": dirty,
        "sha256": {p.relative_to(ROOT).as_posix(): sha(p) for p in paths},
    }


def key(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()


def validate_stage(stage, job):
    r = stage["render"]
    cfg = job["settings"]
    expected = {
        "size": list(job["size"]),
        "fps": 24,
        "percent": 100,
        "engine": "CYCLES",
        "device": cfg["backend"],
        "samples": cfg["samples"],
        "detail": cfg["lod"],
        "motion_blur": cfg["motion_blur"],
        "denoise": True,
        "view_transform": "AgX",
    }
    if (
        stage["generator"] != "airport_site/7.8B"
        or stage["inputs_sha256"] != job["inputs_sha256"]
        or any(r.get(k) != value for k, value in expected.items())
        or abs(r["threshold"] - cfg["threshold"]) > 1e-6
    ):
        raise ValueError(f"Wrong Blender generator, inputs or settings: {r}")
    required = {
        "Window reveal",
        "Belt loader",
        "Fan axis",
        "Ear defender",
        "Hydraulic jack",
        "Scissor jack",
    }
    if (
        stage["textures"]
        or not stage["materials"]
        or not stage["lights"]
        or not required.issubset(stage["components"])
        or not all(stage["components"].values())
        or any(
            stage["images"].get(Path(p).name)
            != [job["site"]["sources"][name]["resolution"]] * 2
            for name, p in job["maps"].items()
        )
    ):
        raise ValueError(
            f"Incomplete mapped scene: {stage['components']}, {stage['images']}"
        )


def match_stills(movie, dest, size):
    """Use decoded pixels to catch a stale movie even at the correct dimensions."""
    import numpy as np
    from PIL import Image

    width, height = size
    checks = {}
    args = [
        "ffmpeg",
        "-v",
        "error",
        "-nostdin",
        "-i",
        str(movie),
        "-vf",
        r"select=eq(n\,0)+eq(n\,60)+eq(n\,119)",
        "-fps_mode",
        "passthrough",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-",
    ]
    with subprocess.Popen(args, stdout=subprocess.PIPE) as decoder:
        for index in (0, 60, 119):
            raw = decoder.stdout.read(width * height * 3)
            if len(raw) != width * height * 3:
                raise ValueError(f"Cannot decode inspection frame {index}")
            rgb = np.frombuffer(raw, np.uint8).reshape(height, width, 3)
            with Image.open(dest / f"frame-{index:03d}.png") as image:
                expected = np.asarray(image.convert("RGB"), dtype=np.int16)
            # Allow H.264 chroma subsampling and quantization. A regression
            # alarm for this CRF 15 export, not a visual quality score.
            difference = float(np.abs(expected - rgb).mean())
            if difference > 6:
                raise ValueError(
                    f"Encoded frame {index} differs from the native render"
                )
            checks[str(index)] = difference
        if decoder.stdout.read(1) or decoder.wait():
            raise ValueError("Invalid inspection stream")
    return checks


def probe(path, size):
    data = json.loads(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-count_frames",
                "-show_streams",
                "-of",
                "json",
                str(path),
            ]
        )
    )
    streams = data["streams"]
    if len(streams) != 1 or streams[0]["codec_type"] != "video":
        raise ValueError("Expected one silent video stream")
    v = streams[0]
    if (
        (v["width"], v["height"]) != tuple(size)
        or int(v["nb_read_frames"]) != 120
        or Fraction(v["avg_frame_rate"]) != 24
        or Fraction(v["r_frame_rate"]) != 24
        or abs(float(v["duration"]) - 5) > 0.001
    ):
        raise ValueError("Expected 120 native frames at 24 fps over five seconds")
    return {
        k: v[k]
        for k in ["width", "height", "avg_frame_rate", "nb_read_frames", "duration"]
    } | {"sha256": sha(path)}


@contextmanager
def record_run(cache, dest, info):
    """Exclude concurrent writes. OS releases the lock even on a crashed host."""
    record = dest / "provenance.json"
    write(record, info)
    log = cache / "blender.log"
    with (cache / "writer.lock").open("a+b") as lock:
        try:
            if sys.platform == "win32":
                import msvcrt

                lock.seek(0)
                msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            info.update(status="blocked", completed_utc=now())
            write(record, info)
            raise RuntimeError("Render cache busy. Retry or use --force.") from exc

        offset = log.stat().st_size if log.exists() else 0
        try:
            yield
            info["status"] = "complete"
        except BaseException as exc:
            info.update(
                status="interrupted"
                if isinstance(exc, (KeyboardInterrupt, InterruptedError))
                else "failed",
                error=str(exc)[-1500:],
            )
            raise
        finally:
            info["completed_utc"] = now()
            write(record, info)
            if log.exists():
                with log.open("rb") as src, (dest / "blender.log").open("wb") as target:
                    src.seek(offset)
                    shutil.copyfileobj(src, target)
            if (cache / "runs.jsonl").exists():
                shutil.copy2(cache / "runs.jsonl", dest / "runs.jsonl")
