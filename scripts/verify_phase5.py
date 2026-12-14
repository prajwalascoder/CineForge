"""Verify a Studio job against the downloaded MP4 and retain portable scene evidence."""

import argparse
import json
import re
import shutil
import sqlite3
from fractions import Fraction
from pathlib import Path

from engine.assets.library import sha
from engine.core.config import DATA, run
from engine.core.models import Render
from engine.scene_compiler.plan import compile_plan
from scripts.verify_universal import measure


def collect(path: Path, key: str):
    if not re.fullmatch(r"[0-9a-f]{32}", key):
        raise ValueError("Expected a Studio job ID")
    with sqlite3.connect(f"file:{DATA / 'studio.sqlite3'}?mode=ro", uri=True) as db:
        row = db.execute("select spec,state from jobs where id=?", (key,)).fetchone()
    if not row or row[1] != "complete":
        raise ValueError("Job not complete")
    req = Render.model_validate_json(row[0])
    if req.scene_id or req.first or req.last is not None:
        raise ValueError("Choose a full export")
    project = req.project
    segments, files = compile_plan(req)
    report = json.loads((DATA / "jobs" / (project.id + ".plan.json")).read_bytes())
    media = DATA / "outputs" / (key + ".mp4")
    if path.resolve().is_relative_to(DATA):
        raise ValueError("Choose a destination outside the runtime")
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        shutil.copyfile(media, path)
    if sha(path) != sha(media):
        raise ValueError("Download differs from job output")
    path.with_suffix(".json").write_text(project.model_dump_json(indent=2))
    stats = measure(path)
    track = json.loads(
        run(
            [
                "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "v:0",
                "-show_streams",
                "-of",
                "json",
                str(path),
            ]
        )
    )["streams"][0]
    if (track["width"], track["height"]) != project.settings.size or Fraction(
        track["avg_frame_rate"]
    ) != project.settings.fps:
        raise ValueError("Unexpected video format")
    log = (DATA / "jobs" / (key + ".log")).read_text()
    path.with_suffix(".log").write_text(log)
    stats.update(
        sha256=sha(path),
        bytes=path.stat().st_size,
        job=key,
        resolution_ms=report["result"]["resolution_ms"],
        elapsed=float(re.findall(r"([0-9.]+)s elapsed", log)[-1]),
        encoding=float(re.findall(r"encoding ([0-9.]+)s", log)[-1]),
    )
    licence = {
        "project": project.name,
        "requirements": report["result"]["requirements"],
        "environments": report["result"]["environments"],
        "assets": [a.model_dump(exclude={"peaks"}) for a, _ in files.values()],
    }
    folder = path.parent / "Blender" / path.stem
    folder.mkdir(exist_ok=True, parents=True)
    shots = {shot["id"]: shot for shot in stats["shots"]}
    for seg in segments:
        if not seg.scene.cinematic:
            continue
        root = DATA / "render_cache" / seg.plate
        for file, suffix in [
            ("scene.blend", ".blend"),
            ("camera.json", ".camera.json"),
        ]:
            shutil.copyfile(root / file, folder / (seg.scene.scene_id + suffix))
        if seg.scene.simulation:
            shutil.copyfile(
                root / "motion.jsonl", folder / (seg.scene.scene_id + ".motion.jsonl")
            )
        shot = shots[seg.scene.scene_id]
        metrics = json.loads((root / "runs.jsonl").read_text().splitlines()[-1])
        shot["setup_s"] = metrics.get("setup")
        shot["cache_bytes"] = sum(
            f.stat().st_size
            for loc in {root, DATA / "render_cache" / seg.key}
            for f in loc.iterdir()
            if f.is_file()
        )
        shot["seconds_per_frame"] = round(shot["blender_seconds"] / seg.length, 4)
    path.with_suffix(".licences.json").write_text(json.dumps(licence, indent=2))
    path.with_suffix(".qa.json").write_text(json.dumps(stats, indent=2))
    return stats


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("job")
    parser.add_argument("file", type=Path)
    args = parser.parse_args()
    print(json.dumps(collect(args.file, args.job), indent=2))
