"""Independent inspection of a CineForge location export. Never grants approval."""

import argparse
import json
import subprocess
from pathlib import Path

import numpy as np

from engine.core.config import BLENDER, ROOT
from scripts.verify_phase7 import review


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
    detail = []
    for f in frames:
        y = f.astype(np.float32)
        residual = (
            4 * y[1:-1, 1:-1] - y[2:, 1:-1] - y[:-2, 1:-1] - y[1:-1, :-2] - y[1:-1, 2:]
        )
        detail.append(float(np.mean(np.abs(residual))))
    return {
        "mean_luma_range": [float(means.min()), float(means.max())],
        "max_one_frame_luma_change": float(np.max(np.abs(np.diff(means)))),
        "max_one_frame_detail_change": float(np.max(np.abs(np.diff(detail)))),
        "review_frames": (np.flatnonzero(np.abs(np.diff(means)) > 5) + 1).tolist(),
        "note": "8-bit luma and mean absolute Laplacian changes include subject and camera motion. Inspect shimmer and noise manually.",
    }


def verify(folder, references=()):
    from scripts.location import PROFILES

    info = json.loads((folder / "provenance.json").read_text(encoding="utf8"))
    settings = info["settings"]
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
    movie = folder / "reconstruction.mp4"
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
    if result["longest_repeated_pairs"]:
        raise ValueError("Repeated decoded frames")
    stats = temporal(movie)
    (folder / "inspection/temporal.json").write_text(json.dumps(stats, indent=2))
    if stats["review_frames"]:
        print("Inspect abrupt luminance changes at", stats["review_frames"])
    print("Check inspection/review.jpg and take-report.json. Human review required.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export", type=Path)
    parser.add_argument("references", type=Path, nargs="*")
    args = parser.parse_args()
    verify(args.export.resolve(), args.references)
