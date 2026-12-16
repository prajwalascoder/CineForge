"""Render saved world briefs with the regular compiler, compositor and cache."""

import argparse
import hashlib
import json
import shutil
from pathlib import Path
from time import perf_counter

from engine.assets.library import seed
from engine.compositor.movie import render
from engine.core import config
from engine.core.models import Project, Render
from engine.director.universal import Brief, propose
from engine.scene_compiler.plan import compile_plan
from scripts.verify_phase7 import review

STUDIES = (
    "thailand",
    "highlands",
    "interior",
    "aviation",
    "historical",
    "maritime",
    "urban",
    "science",
)


def check(report):
    if report["longest_repeated_pairs"]:
        raise ValueError("Repeated consecutive frames. Inspect the cut.")
    for sample in report["samples"]:
        frame = sample["render"]
        if (
            max(frame["dark_fraction"], frame["bright_fraction"]) > 0.94
            or frame["luma_spread"] < 0.025
        ):
            raise ValueError(
                f"Review clipping or low contrast at frame {sample['frame']}"
            )


def benchmark(name, folder, refresh=False):
    brief = Brief.model_validate_json(
        (config.ROOT / "templates" / "phase75" / f"{name}.json").read_bytes()
    )
    dest = folder / name
    dest.mkdir(parents=True, exist_ok=True)
    plan = propose(brief)
    (dest / "report.json").write_text(
        plan.model_dump_json(indent=2, exclude={"project"})
    )
    if not plan.project or not plan.world:
        raise ValueError(plan.checks)
    project = plan.project
    path = dest / "project.json"
    path.write_text(project.model_dump_json(indent=2))
    request = Render(
        project=Project.model_validate_json(path.read_bytes()), refresh=refresh
    )
    segments, _ = compile_plan(request)
    movie = dest / "study.mp4"
    start = perf_counter()
    hits = render(request, movie, lambda _, s: print(s, flush=True))
    elapsed = perf_counter() - start
    report = review(movie, dest, project=project)
    result = {
        "study": name,
        "render_and_encode_seconds": round(elapsed, 3),
        "cached_frames": hits,
        "frames": report["frames"],
        "seconds": report["seconds"],
        "fps": report["fps"],
        "size": report["size"],
        "samples": project.settings.samples,
        "backend": project.settings.backend,
        "sha256": hashlib.sha256(movie.read_bytes()).hexdigest(),
        "cuts": [c.start for c in project.scenes[0].shots],
        "reference_approval": False,
    }
    for seg in segments:
        cache = config.DATA / "render_cache" / seg.plate
        for item in ("scene.blend", "camera.json", "motion.jsonl", "runs.jsonl"):
            if (cache / item).exists():
                shutil.copyfile(cache / item, dest / item)
    (dest / "measurements.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result), flush=True)
    check(report)


def assemble(folder):
    """Join matching illustrative route studies using cached plates and the normal timeline."""
    clips = [
        Project.model_validate_json((folder / key / "project.json").read_bytes())
        for key in ("highlands", "thailand")
    ]
    mountain, passage = clips
    first, second = mountain.scenes[0], passage.scenes[0]
    if (
        mountain.settings != passage.settings
        or not first.world
        or not second.world
        or (first.seed, first.world.water_level)
        != (second.seed, second.world.water_level)
        or mountain.sources != passage.sources
    ):
        raise ValueError("World seed, water, evidence and render settings must agree.")
    first.scene_id = "approach"
    second.scene_id = "passage"
    project = Project(
        name="Tham Luang · illustrative passage study",
        category="Cinematic study",
        scenes=[first, second],
        sources=passage.sources,
        settings=passage.settings,
        script=mountain.script + " " + passage.script,
        notes="Dramatized adult swimmer and invented karst passage. Sources establish context only. No surveyed geometry or historical approval.",
    )
    request = Render(project=project)
    dest = folder / "cave-rescue"
    dest.mkdir(exist_ok=True)
    movie = dest / "study.mp4"
    (dest / "project.json").write_text(project.model_dump_json(indent=2))
    start = perf_counter()
    hits = render(request, movie, lambda _, s: print(s, flush=True))
    elapsed = perf_counter() - start
    report = review(movie, dest, project=project)
    info = {
        "study": "cave-rescue",
        "render_and_encode_seconds": round(elapsed, 3),
        "cached_frames": hits,
        "frames": report["frames"],
        "seconds": report["seconds"],
        "fps": report["fps"],
        "size": report["size"],
        "samples": project.settings.samples,
        "backend": project.settings.backend,
        "sha256": hashlib.sha256(movie.read_bytes()).hexdigest(),
        "reference_approval": False,
        "cuts": [0, *[first.duration_seconds + shot.start for shot in second.shots]],
    }
    (dest / "measurements.json").write_text(json.dumps(info, indent=2) + "\n")
    print(json.dumps(info), flush=True)
    check(report)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("folder", type=Path)
    cli.add_argument("--study", choices=STUDIES, action="append")
    cli.add_argument("--refresh", action="store_true")
    cli.add_argument(
        "--assemble-only",
        action="store_true",
        help="Join the two existing karst studies",
    )
    args = cli.parse_args()
    seed()
    if not args.assemble_only:
        for key in args.study or STUDIES:
            benchmark(key, args.folder, args.refresh)
    if (
        not args.study
        or args.assemble_only
        or {"highlands", "thailand"} <= set(args.study)
    ):
        assemble(args.folder)
