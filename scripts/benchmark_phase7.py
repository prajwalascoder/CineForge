"""Measure continuous full-detail daylight samples through the regular director."""

import argparse
import base64
import io
import json
import shutil
from pathlib import Path
from time import perf_counter

from PIL import Image

from engine.assets.library import seed
from engine.compositor.movie import render
from engine.core import config
from engine.core.models import Render
from engine.director.universal import Brief, propose
from engine.scene_compiler.plan import compile_plan
from scripts.verify_phase7 import review

STUDIES = ("airfield", "road", "rail")


def preview_uri(sheet):
    """Small two-frame comparison for text-only CI reports."""
    with Image.open(sheet) as image:
        pair = Image.new("RGB", (960, 270))
        rows = image.height // 312
        for col, row in enumerate((rows // 4, rows - 1 - rows // 4)):
            top = row * 312 + 4
            pair.paste(image.crop((8, top, 488, top + 270)), (480 * col, 0))
    output = io.BytesIO()
    pair.save(output, format="JPEG", quality=78, optimize=True)
    return "data:image/jpeg;base64," + base64.b64encode(output.getvalue()).decode("ascii")


def benchmark(name, folder, preview=False, frames=None):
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
    count = frames or settings.fps
    first = max(0, round(center * settings.fps) - count // 2)
    request = Render(project=project, first=first, last=first + count - 1, refresh=True)
    segments, _ = compile_plan(request)
    cache = config.DATA / "render_cache" / segments[0].plate
    dest = folder / name
    dest.mkdir(parents=True, exist_ok=True)
    movie = dest / "study.mp4"
    (dest / "request.json").write_text(request.model_dump_json(indent=2), encoding="utf8")
    start = perf_counter()
    try:
        print(f"Rendering {name} frames {first}–{request.last}", flush=True)
        hits = render(request, movie, lambda _, status: print(status, flush=True))
    except Exception:
        log = cache / "blender.log"
        if log.is_file():
            print(log.read_text(errors="replace")[-1800:])
        raise
    elapsed = perf_counter() - start
    report = review(movie, dest)
    if (
        hits
        or report["frames"] != count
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
    if preview:
        print("Study preview", name, preview_uri(dest / "review.jpg"), flush=True)
    print(json.dumps(result), flush=True)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--study", choices=STUDIES)
    parser.add_argument("--frames", type=int, choices=range(2, 25), help="Contiguous frames per study")
    parser.add_argument("--preview-uri", action="store_true", help="Include small JPEG pairs in stdout")
    args = parser.parse_args()
    if not config.BLENDER:
        parser.error("Install Blender 4.5 LTS or set BLENDER_BIN.")
    seed()
    machine = config.capabilities()
    print(json.dumps(machine), flush=True)
    studies = [args.study] if args.study else STUDIES
    results = [benchmark(name, args.folder, args.preview_uri, args.frames) for name in studies]
    (args.folder / "benchmark.json").write_text(
        json.dumps(dict(machine=machine, results=results), indent=2), encoding="utf8"
    )
