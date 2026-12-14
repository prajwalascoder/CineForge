"""Measure continuous full-detail daylight samples through the regular director."""

import argparse
import json
import shutil
from pathlib import Path
from time import perf_counter

from engine.assets.library import seed
from engine.compositor.movie import render
from engine.core import config
from engine.core.models import Render
from engine.director.universal import Brief, propose
from engine.scene_compiler.plan import compile_plan
from scripts.verify_phase7 import review

STUDIES = ("airfield", "road", "rail")


def benchmark(name, folder):
    brief = Brief.model_validate_json(
        (config.ROOT / "templates" / "phase7" / f"{name}.json").read_bytes()
    )
    proposal = propose(brief)
    project = proposal.project
    if not project:
        raise ValueError(proposal.checks)
    settings = project.settings
    if settings.viewport or settings.backend != "CPU":
        raise ValueError("Benchmark requires Cycles CPU.")
    # Surround the first cut with continuous frames, or use the scene midpoint.
    scene = project.scenes[0]
    center = next((s.start for s in scene.shots if s.start > 0), scene.duration_seconds / 2)
    first = max(0, round((center - .5) * settings.fps))
    request = Render(project=project, first=first, last=first + settings.fps - 1, refresh=True)
    segments, _ = compile_plan(request)
    cache = config.DATA / "render_cache" / segments[0].plate
    dest = folder / name
    dest.mkdir(parents=True, exist_ok=True)
    movie = dest / "study.mp4"
    (dest / "request.json").write_text(request.model_dump_json(indent=2), encoding="utf8")
    start = perf_counter()
    try:
        hits = render(request, movie)
    except Exception:
        log = cache / "blender.log"
        if log.is_file():
            print(log.read_text(errors="replace")[-1800:])
        raise
    elapsed = perf_counter() - start
    report = review(movie, dest)
    if (
        hits
        or report["frames"] != settings.fps
        or report["fps"] != settings.fps
        or report["size"] != settings.size
        or report["longest_repeated_pairs"]
    ):
        raise ValueError(f"Unexpected cache reuse, timing, dimensions or duplicate frames in {name}")
    for path in ["scene.blend", "camera.json", "motion.jsonl"]:
        if path == "scene.blend" or (cache / path).is_file():
            shutil.copyfile(cache / path, dest / path)
    result = dict(
        study=name, first=first, last=request.last, frames=report["frames"],
        profile=settings.profile, fps=settings.fps, samples=settings.samples,
        backend=settings.backend, render_and_encode_seconds=round(elapsed, 3),
        cached_frames=hits, fidelity=settings.fidelity,
    )
    print(json.dumps(result), flush=True)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--study", choices=STUDIES)
    args = parser.parse_args()
    if not config.BLENDER:
        parser.error("Install Blender 4.5 LTS or set BLENDER_BIN.")
    seed()
    machine = config.capabilities()
    print(json.dumps(machine), flush=True)
    studies = [args.study] if args.study else STUDIES
    results = [benchmark(name, args.folder) for name in studies]
    (args.folder / "benchmark.json").write_text(
        json.dumps(dict(machine=machine, results=results), indent=2), encoding="utf8"
    )
