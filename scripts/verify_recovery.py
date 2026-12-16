"""Validate local review evidence. Never promote a study, upload files or start Blender."""

import argparse
import hashlib
import json
import subprocess
from fractions import Fraction
from pathlib import Path

from PIL import Image

from engine.core.config import ROOT
from engine.core.models import Project
from scripts.review_phase75 import frame_count
from scripts.review_phase76 import generate


def read(directory, path):
    return json.loads((directory / path).read_bytes())


def digest(file):
    with file.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def inspect_movie(movie, expected, fps, size):
    info = json.loads(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "v:0",
                "-show_streams",
                "-of",
                "json",
                str(movie),
            ]
        )
    )["streams"][0]
    length = Fraction(info["duration_ts"]) * Fraction(info["time_base"])
    if length != Fraction(expected, fps) or Fraction(info["avg_frame_rate"]) != fps:
        raise ValueError(f"Unexpected duration or cadence in {movie}.")
    if [info["width"], info["height"]] != list(size):
        raise ValueError(f"Unexpected frame size in {movie}.")
    actual, unique = frame_count(movie)
    if actual != expected or actual != unique:
        raise ValueError(
            f"Check the frame sequence in {movie} for missing or repeated images."
        )
    return {
        "sha256": digest(movie),
        "frames": actual,
        "distinct": unique,
        "seconds": float(length),
        "size": size,
        "fps": fps,
        "codec": info["codec_name"],
    }


def same_scene(directory, folder, report):
    data = read(directory, folder + "/" + report)
    if data["blend_sha256"] != digest(directory / folder / "scene.blend"):
        raise ValueError(
            f"Stale {report} in {folder}. Regenerate the inspection against this scene."
        )
    return data


def poster(directory, task, frame, filename):
    dest = directory / task / filename
    if dest.is_symlink():
        raise ValueError("Use a regular file for the review image.")
    subprocess.run(
        [
            "ffmpeg",
            "-loglevel",
            "error",
            "-y",
            "-i",
            str(directory / task / "study.mp4"),
            "-vf",
            f"select=eq(n\\,{frame})",
            "-frames:v",
            "1",
            "-q:v",
            "2",
            str(dest),
        ],
        check=True,
    )
    with Image.open(dest) as im:
        im.verify()


def verify(directory):
    operator = read(ROOT, "assets/phase76-operator.json")
    if digest(directory / "assets/Field-operator.blend") != operator["operator_sha256"]:
        raise ValueError(
            "Operator differs from the benchmark revision. Repeat character inspection."
        )
    result = {
        "visual_approval": "pending",
        "phase": "7.6 incomplete",
        "clips": {},
        "scenes": {},
    }
    for task, count in (
        ("inspect", 6),
        ("stride", 120),
        ("lift", 120),
        ("swim", 120),
        ("sequence", 360),
    ):
        base = directory / task
        p = Project.model_validate_json((base / "project.json").read_bytes())
        if p.settings.production or p.settings.fps != 12:
            raise ValueError("Review uses the measured 12 fps study timeline.")
        size = p.settings.size
        info = inspect_movie(base / "study.mp4", count, p.settings.fps, size)
        if sum(round(s.duration_seconds * p.settings.fps) for s in p.scenes) != count:
            raise ValueError("Project duration differs from movie.")
        result["clips"][task] = {
            **info,
            "elapsed_run_seconds": read(base, "metrics.json")["seconds"],
        }
        for scene in p.scenes:
            d = base / scene.scene_id if len(p.scenes) > 1 else base
            lines = (d / "runs.jsonl").read_text().splitlines()
            runs = [json.loads(line) for line in lines if line]
            shot = (d / "scene.blend").relative_to(directory)
            result["scenes"][str(shot)] = {
                "sha256": digest(directory / shot),
                "runs": len(runs),
                "peak_rss_bytes": max(r["peak_rss"] for r in runs),
                "interrupted_runs": sum(r["exit"] != 0 for r in runs),
            }
    for task in ("stride", "lift", "swim"):
        data = same_scene(directory, task, "audit.json")
        if data["performance"] != task or data["frames"] != 120:
            raise ValueError(f"Check performance range in {task}")
    for task in ("lift", "stride"):
        balance = same_scene(directory, task, "balance.json")
        if [r["frame"] for r in balance["frames"]] != list(range(120)):
            raise ValueError(f"Missing balance samples in {task}")
    same_scene(directory, "swim", "clearance.json")
    if digest(directory / "sequence/swim/scene.blend") != digest(
        directory / "swim/scene.blend"
    ):
        raise ValueError("Verify dive scene continuity.")
    screening = directory / "Tham-Luang-30s.mp4"
    if screening.exists():
        result["clips"]["screening"] = inspect_movie(screening, 360, 12, (640, 360))

        def stream_hash(file):
            return subprocess.check_output(
                [
                    "ffmpeg",
                    "-v",
                    "error",
                    "-i",
                    str(file),
                    "-map",
                    "0:v:0",
                    "-c",
                    "copy",
                    "-f",
                    "hash",
                    "-hash",
                    "sha256",
                    "-",
                ]
            )

        if stream_hash(screening) != stream_hash(directory / "sequence/study.mp4"):
            raise ValueError("Scored edit differs from the sequence master.")
    if (directory / "short-edit.json").exists():
        edit = read(directory, "short-edit.json")
        video = inspect_movie(directory / "Tham-Luang-20s.mp4", 240, 12, (640, 360))
        if video["sha256"] != edit["sha256"]:
            raise ValueError("Short edit differs from its edit record.")
        result["clips"]["short"] = video
    pictures = [
        ("deformation", "grip.jpg"),
        ("environment/vista", "D-wide-lit.png"),
    ]
    for view in ("D-wide", "D-close", "E-entry", "E-pool"):
        for light in ("lit", "neutral"):
            pictures.append(("environment/revised", f"{view}-{light}.png"))
    if (directory / "environment/fern").is_dir():
        for light in ("lit", "neutral"):
            pictures.append(("environment/fern", f"D-close-{light}.png"))
    for folder, file in pictures:
        with Image.open(directory / folder / file) as im:
            im.verify()
        scene_name = (
            "environment.blend" if folder.startswith("environment") else "scene.blend"
        )
        result["scenes"][folder + "/" + scene_name] = {
            "sha256": digest(directory / folder / scene_name)
        }
    for frame, file in [
        (12, "valley.jpg"),
        (76, "approach.jpg"),
        (152, "equipment.jpg"),
        (220, "pool.jpg"),
    ]:
        poster(directory, "sequence", frame, file)
    poster(directory, "swim", 72, "guide.jpg")
    (directory / "manifest.json").write_text(json.dumps(result, indent=2))
    generate(directory)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    print(
        json.dumps(
            verify(parser.parse_args().directory.resolve(strict=True))["clips"],
            indent=2,
        )
    )
