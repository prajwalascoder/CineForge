"""Independent inspection of a CineForge location export. Never grants approval."""

import argparse
import json
import subprocess
from pathlib import Path

import numpy as np

from engine.core.config import BLENDER, ROOT
from scripts.verify_phase7 import review


def detail_metrics(frame):
    """Measure flat-region residual and clipped highlights. No learned score."""
    y = frame.astype(np.float32)
    a, b, c, d = y[:-2, 1:-1], y[2:, 1:-1], y[1:-1, :-2], y[1:-1, 2:]
    flat = (np.abs(a - b) < 6) & (np.abs(c - d) < 6)
    laplace = np.abs(4 * y[1:-1, 1:-1] - a - b - c - d)
    return {
        "clipped": float(np.mean(y >= 253)),
        "detail": float(np.mean(laplace)),
        "flat_laplacian_p90": float(np.percentile(laplace[flat], 90))
        if flat.any()
        else None,
    }


def temporal(movie):
    """Triage exposure jumps and changes in fine detail. Motion also affects both."""
    raw = subprocess.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-i",
            str(movie),
            "-map",
            "0:v:0",
            "-frames:v",
            "120",
            "-vf",
            "scale=480:270",
            "-fps_mode",
            "passthrough",
            "-pix_fmt",
            "gray",
            "-f",
            "rawvideo",
            "-",
        ]
    )
    frames = np.frombuffer(raw, dtype=np.uint8).reshape(120, 270, 480)
    means = frames.mean(axis=(1, 2))
    evidence = [detail_metrics(f) for f in frames]
    detail = [v["detail"] for v in evidence]
    issues = []
    for i, v in enumerate(evidence):
        if v["clipped"] > 0.025:
            issues.append([i, "Review highlight clipping"])
        if (v["flat_laplacian_p90"] or 0) > 28:
            issues.append([i, "Inspect noise or fine texture"])
        if i > 0 and abs(detail[i] - detail[i - 1]) > 2:
            issues.append([i, "Inspect detail flicker"])
    return {
        "inspection_flags": issues,
        "frame_metrics": evidence,
        "mean_luma_range": [float(means.min()), float(means.max())],
        "max_one_frame_luma_change": float(np.max(np.abs(np.diff(means)))),
        "max_one_frame_detail_change": float(np.max(np.abs(np.diff(detail)))),
        "review_frames": (np.flatnonzero(np.abs(np.diff(means)) > 5) + 1).tolist(),
        "note": "8-bit luma and mean absolute Laplacian changes include subject and camera motion. Inspect shimmer and noise manually.",
    }


def inspect_scene(folder):
    report = folder / "take-report.json"
    if not BLENDER:
        raise RuntimeError("Set BLENDER_BIN to Blender 4.5 LTS")
    subprocess.run(
        [
            BLENDER,
            "-b",
            "--factory-startup",
            "--disable-autoexec",
            str(folder / "scene.blend"),
            "--python-exit-code",
            "1",
            "--python",
            str(ROOT / "engine/renderer/stage/inspect_site.py"),
            "--",
            str(report),
        ],
        check=True,
    )
    take = json.loads(report.read_text())
    if take["warnings"] or (take["frames"], take["fps"]) != (120, 24):
        raise ValueError(f"Inspect saved scene metadata and warnings in {report}")
    if take["max_step_delta_m"] > 0.02:
        raise ValueError("Camera step discontinuity")
    return take


def verify(folder, references=(), *, movie=None):
    from scripts.location import PROFILES

    info = json.loads((folder / "provenance.json").read_text(encoding="utf8"))
    settings = info["settings"]
    take = inspect_scene(folder)
    movie = movie or folder / "reconstruction.mp4"
    result = review(movie, folder / "inspection", references)
    mode = {"Preview": "preview", "1080p": "production", "4K": "cinematic"}[
        settings["profile"]
    ]
    if (result["frames"], result["fps"], tuple(result["size"])) != (
        120,
        24,
        PROFILES[mode][:2],
    ):
        raise ValueError("Delivery dimensions or timing mismatch")
    rendered = take["settings"]
    if (rendered["width"], rendered["height"], rendered["samples_cap"]) != (
        *result["size"],
        settings["samples"],
    ):
        raise ValueError("Blender settings differ from export")
    if result["longest_repeated_pairs"]:
        raise ValueError("Repeated decoded frames")
    stats = temporal(movie)
    (folder / "inspection/temporal.json").write_text(json.dumps(stats, indent=2))
    if stats["inspection_flags"]:
        print("Review noise, exposure or texture flags in inspection/temporal.json")
    if stats["review_frames"]:
        print("Inspect abrupt luminance changes at", stats["review_frames"])
    print("Check inspection/review.jpg and take-report.json. Human review required.")


def compare(folder, baseline):
    """Match decoded 24 fps frames, keeping both originals untouched."""
    from tempfile import TemporaryDirectory

    from PIL import Image

    from engine.geospatial.site import sha
    from scripts.location_evidence import probe, write

    before = probe(baseline.resolve(), (960, 540))
    info = json.loads((folder / "provenance.json").read_text())
    indices = [0, 60, 119]
    report = {
        "baseline": before,
        "job_id": info["job_id"],
        "layout": "Left: original video. Right: native still reduced for comparison only.",
        "frames": [],
    }
    with TemporaryDirectory(dir=folder) as temp:
        path = Path(temp)
        cmd = ["ffmpeg", "-loglevel", "error", "-nostdin"]
        subprocess.run(
            [
                *cmd,
                "-i",
                str(baseline.resolve()),
                "-vf",
                r"select=eq(n\,0)+eq(n\,60)+eq(n\,119)",
                "-fps_mode",
                "passthrough",
                str(path / "old%d.png"),
            ],
            check=True,
        )
        for row, index in enumerate(indices, 1):
            original = path / f"old{row}.png"
            still = folder / f"frame-{index:03d}.png"
            expected = info["frames"][str(index)]["sha256"]
            if sha(still) != expected:
                raise ValueError(f"Changed still {index}")
            with Image.open(still) as image:
                if list(image.size) != info["size"]:
                    raise ValueError("Incorrect native resolution")
            pair = path / f"pair{row}.png"
            subprocess.run(
                [
                    *cmd,
                    "-i",
                    str(original),
                    "-i",
                    str(still),
                    "-filter_complex",
                    "[1:v]scale=960:540:flags=lanczos[after];[0:v][after]hstack",
                    "-frames:v",
                    "1",
                    str(pair),
                ],
                check=True,
            )
            with Image.open(pair) as image:
                a, b = np.split(
                    np.asarray(image.convert("RGB"), dtype=np.int16), 2, axis=1
                )
                delta = np.abs(a - b)
            report["frames"].append(
                {
                    "index": index,
                    "after_sha256": expected,
                    "mean_absolute_rgb_change_8bit": float(delta.mean()),
                    "fraction_pixels_any_channel_over_12": float(
                        (delta.max(axis=2) > 12).mean()
                    ),
                }
            )
        subprocess.run(
            [
                *cmd,
                "-i",
                str(path / "pair%d.png"),
                "-vf",
                "tile=1x3",
                "-frames:v",
                "1",
                "-q:v",
                "2",
                "-y",
                str(folder / "comparison.jpg"),
            ],
            check=True,
        )
    write(folder / "comparison.json", report)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export", type=Path)
    parser.add_argument("references", type=Path, nargs="*")
    parser.add_argument(
        "--baseline", type=Path, help="Compare native stills with the 7.8A MP4"
    )
    args = parser.parse_args()
    if args.baseline:
        compare(args.export.resolve(), args.baseline)
    if not args.baseline or (args.export / "reconstruction.mp4").is_file():
        verify(args.export.resolve(), args.references)
