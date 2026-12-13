"""Stream decoded frames for animation QA. Keep only two luma samples in memory."""

import json
import subprocess
import sys
from pathlib import Path

import numpy as np

from engine.core.config import BLENDER, DATA, ROOT, run
from engine.core.models import Project, Render
from engine.scene_compiler.plan import compile_plan


def measure(path):
    project = Project.model_validate_json(path.with_suffix(".json").read_bytes())
    segments, _ = compile_plan(Render(project=project))
    total = sum(s.length for s in segments)
    stream = json.loads(
        run(
            [
                "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "v",
                "-show_streams",
                "-of",
                "json",
                str(path),
            ]
        )
    )["streams"][0]
    fps = project.settings.fps
    duration = float(stream["duration"])
    if int(stream["nb_frames"]) != total or abs(duration - total / fps) > 0.5 / fps:
        raise ValueError(f"Unexpected duration or frame count for {path.name}")
    changes = []
    run_length = longest = 0
    previous = None
    with subprocess.Popen(
        [
            "ffmpeg",
            "-v",
            "error",
            "-i",
            str(path),
            "-vf",
            "scale=160:90",
            "-pix_fmt",
            "gray",
            "-f",
            "rawvideo",
            "-",
        ],
        stdout=subprocess.PIPE,
    ) as proc:
        while raw := proc.stdout.read(160 * 90):
            sample = np.frombuffer(raw, dtype=np.uint8).astype(np.int16)
            if previous is not None:
                change = float(np.abs(sample - previous).mean())
                changes.append(change)
                run_length = run_length + 1 if change < 0.05 else 0
                longest = max(longest, run_length)
            previous = sample
        if proc.wait() or len(changes) != total - 1:
            raise ValueError("Incomplete decode")
    views = []
    for seg in segments:
        if not seg.scene.cinematic:
            continue
        root = DATA / "render_cache" / seg.plate
        if not (root / "scene.blend").is_file():
            raise ValueError("Missing editable scene " + seg.scene.scene_id)
        samples = json.loads((root / "camera.json").read_bytes())
        if len(samples) != seg.length:
            raise ValueError("Missing camera samples")
        visible = sum(
            any(
                point and all(0 <= v <= 1 for v in point)
                for point in row["at"].values()
            )
            for row in samples
        )
        runs = [
            json.loads(line) for line in (root / "runs.jsonl").read_text().splitlines()
        ]
        views.append(
            {
                "id": seg.scene.scene_id,
                "projected_frames": visible,
                "frames": seg.length,
                "peak_bytes": max(row["peak_rss"] for row in runs),
                "blender_seconds": round(sum(row["seconds"] for row in runs), 2),
            }
        )
        if seg.scene.template == "character" and any(
            c.persona for c in project.characters
        ):
            result = run(
                [
                    BLENDER,
                    "-b",
                    "--factory-startup",
                    "--disable-autoexec",
                    str(root / "scene.blend"),
                    "--python-exit-code",
                    "1",
                    "-P",
                    str(ROOT / "engine/renderer/stage/inspect_group.py"),
                ]
            )
            views[-1]["atlas"] = json.loads(
                next(r[8:] for r in result.splitlines() if r.startswith(b"FOOTING "))
            )
    count = min(15, total)
    run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-i",
            str(path),
            "-vf",
            f"fps={count * fps}/{total},scale=320:-2,tile=3x{(count + 2) // 3}",
            "-frames:v",
            "1",
            str(path.with_suffix(".sheet.jpg")),
        ]
    )
    return {
        "frames": total,
        "duration": duration,
        "fps": fps,
        "mean_luma_delta": round(float(np.mean(changes)), 3) if changes else None,
        "duplicate_pairs": changes.count(0),
        "longest_quiet_run": longest,
        "shots": views,
    }


if __name__ == "__main__":
    directory = Path(sys.argv[1])
    results = {k: measure(directory / (k + ".mp4")) for k in (sys.argv[2:] or "ABCDF")}
    text = json.dumps(results, indent=2)
    (directory / "diagnostics.json").write_text(text + "\n")
    print(text)
