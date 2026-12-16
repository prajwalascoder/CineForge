"""Recut the five CineForge recovery segments without synthesizing any picture frames."""

import argparse
import json
import subprocess
import wave
from pathlib import Path
from tempfile import TemporaryDirectory

from engine.core.config import DATA
from engine.core.models import Project, Render
from engine.scene_compiler.plan import compile_plan
from scripts.verify_recovery import digest, inspect_movie

# Half-open local frame ranges at the original cadence. Keep the complete dive.
CUTS = (
    ("valley", 7, 37),
    ("stride", 17, 47),
    ("lift", 33, 75),
    ("entry", 42, 60),
    ("swim", 0, 120),
)


def edit(directory, score):
    sequence = directory / "sequence"
    project = Project.model_validate_json((sequence / "project.json").read_bytes())
    if project.settings.fps != 12 or project.settings.production:
        raise ValueError("Select the 12 fps recovery study.")
    with wave.open(str(score), "rb") as sound:
        if sound.getnframes() != 20 * sound.getframerate() or sound.getnchannels() != 2:
            raise ValueError("Supply the original twenty-second stereo mix.")
    parts, _ = compile_plan(Render(project=project))
    frames = []
    for seg, (name, start, end) in zip(parts, CUTS, strict=True):
        if seg.scene.scene_id != name or end > seg.length:
            raise ValueError("Unexpected segment order or duration.")
        folder = DATA / "render_cache" / seg.plate
        if digest(folder / "scene.blend") != digest(sequence / name / "scene.blend"):
            raise ValueError(f"Review the edited {name} scene before reuse.")
        frames.extend(folder / f"{i:07}.jpg" for i in range(start, end))
    if len(frames) != 240 or not all(f.is_file() for f in frames):
        raise ValueError("Complete the cached 30-second master before recutting.")
    dest = directory / "Tham-Luang-20s.mp4"
    with TemporaryDirectory(dir=directory) as tmp:
        movie = Path(tmp) / dest.name
        cmd = [
            "ffmpeg",
            "-v",
            "error",
            "-f",
            "image2pipe",
            "-framerate",
            "12",
            "-vcodec",
            "mjpeg",
            "-i",
            "pipe:0",
            "-i",
            str(score),
            "-c:v",
            "libx264",
            "-preset",
            "medium",
            "-crf",
            "16",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-movflags",
            "+faststart",
            "-metadata",
            "title=Tham Luang | Illustrative study",
            str(movie),
        ]
        with subprocess.Popen(cmd, stdin=subprocess.PIPE) as ff:
            for frame in frames:
                ff.stdin.write(frame.read_bytes())
            ff.stdin.close()
            if ff.wait():
                raise ValueError("Short edit encoding failed.")
        metrics = inspect_movie(movie, 240, 12, project.settings.size)
        metrics.update(cuts=CUTS, score_sha256=digest(score), approval="pending")
        movie.replace(dest)
        (directory / "short-edit.json").write_text(json.dumps(metrics, indent=2))
    return dest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("score", type=Path)
    args = parser.parse_args()
    print(edit(args.directory.resolve(strict=True), args.score.resolve(strict=True)))
