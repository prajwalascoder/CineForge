"""Render real inspection views and continuous exercises through CineForge."""

import argparse
import json
import shutil
from pathlib import Path
from time import monotonic

from engine.assets import library
from engine.compositor.movie import render
from engine.core.config import DATA
from engine.core.models import (
    Camera,
    Environment,
    Film,
    Lighting,
    Object,
    Project,
    Render,
    Scene,
    Settings,
    Shot,
)
from engine.scene_compiler.plan import compile_plan
from scripts.review_phase75 import frame_count
from scripts.verify_phase7 import review


def view(pos, aim=(0, 0, 0.91), lens=50):
    return Camera(
        target="operator",
        position=pos,
        offset=(aim[0], aim[1], aim[2] - 0.92),
        follow=False,
        focal_length_mm=lens,
    )


def exercise(asset, kind):
    cameras = [
        view((0, -5.3, 1.14)),
        view((5.3, 0, 1.14)),
        view((0, 5.3, 1.14)),
        view((0.52, -1.09, 1.71), (0, -0.06, 1.621), 59),
        view((0.94, -0.78, 1.08), (0.248, -0.17, 0.942), 61),
        view((1.44, -2.1, 1.35), (0, -0.05, 1.275), 74),
    ]
    if kind == "stride":
        cameras = [view((5.85, -2.68, 1.28), (0, -1.22, 0.91), 59)]
    if kind == "lift":
        cameras = [view((4.34, -3.62, 1.55), (0, -0.78, 0.9), 50)]
    still = kind == "inspect"
    stage = Scene(
        title=kind,
        template="model",
        cinematic=True,
        asset_id=asset.id,
        scene_id=kind,
        film=Film(rig="product", exposure=-0.48, kelvin=5700),
        environment=Environment(preset="studio"),
        lighting=Lighting(preset="Studio"),
        duration_seconds=len(cameras) / 12 if still else 10,
        objects=[Object(id="operator", asset_id=asset.id, performance=kind)],
        camera=cameras[0],
        shots=[
            Shot(id=f"view{i}", start=i / 12, camera=c) for i, c in enumerate(cameras)
        ],
    )
    return Project(
        name="Field operator · " + kind,
        scenes=[stage],
        settings=Settings(
            profile="720p" if still else "Preview",
            fps=12,
            backend="CPU",
            samples=8 if still else 3,
            lod="full",
        ),
        notes="Unapproved diagnostic study, fitted MakeHuman in protective equipment. Contact-keyed motion, no recorded performance.",
    )


def shoot(project, dest, refresh=False):
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "project.json").write_text(project.model_dump_json(indent=2))
    request = Render(project=project, refresh=refresh)
    parts, _ = compile_plan(request)
    now = monotonic()
    movie = dest / "study.mp4"
    hits = render(request, movie, lambda _, message: print(message, flush=True))
    seconds = monotonic() - now
    for seg in parts:
        directory = DATA / "render_cache" / seg.plate
        sub = dest / seg.scene.scene_id if len(parts) > 1 else dest
        sub.mkdir(exist_ok=True)
        for key in ("scene.blend", "runs.jsonl", "camera.json", "motion.jsonl"):
            if (directory / key).exists():
                shutil.copy2(directory / key, sub / key)
        if seg.scene.scene_id == "inspect":
            for i, name in enumerate(
                ("front", "side", "rear", "head", "hand", "fabric")
            ):
                shutil.copy2(directory / f"{i:07}.jpg", dest / (name + ".jpg"))
    report = review(movie, dest, project=project)
    count, unique = frame_count(movie)
    values = {
        "seconds": seconds,
        "frames": count,
        "unique": unique,
        "reused": hits,
        "repeats": report["longest_repeated_pairs"],
    }
    (dest / "metrics.json").write_text(json.dumps(values, indent=2))
    print(values, flush=True)
    if count != unique:
        raise ValueError("Inspect repeated frames")


def deformation(asset, dest, refresh=False):
    """A posed 1080p diagnostic using the same skinned exercise as C."""
    from engine.renderer.frames import raw_frames

    p = exercise(asset, "lift")
    p.settings = Settings.preset("1080p", backend="CPU", lod="full", delivery="study")
    s = p.scenes[0]
    s.camera = view((1.73, -2.76, 1.07), (0, -0.22, 0.66), 41)
    s.shots = [Shot(id="contact", start=0, camera=s.camera)]
    p = Project.model_validate_json(p.model_dump_json())
    frame = 90
    request = Render(project=p, first=frame, last=frame, refresh=refresh)
    parts, files = compile_plan(request)
    (seg,) = parts
    dest.mkdir(exist_ok=True, parents=True)
    (dest / "project.json").write_text(p.model_dump_json(indent=2))
    raw_frames(
        seg,
        p,
        files,
        lambda hit, path: print("cached" if hit else "rendered", path),
        lambda: None,
        print,
    )
    directory = DATA / "render_cache" / seg.plate
    for name in ("scene.blend", "runs.jsonl"):
        shutil.copy2(directory / name, dest / name)
    shutil.copy2(directory / f"{frame:07}.jpg", dest / "grip.jpg")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument(
        "task", choices=["inspect", "stride", "lift", "swim", "sequence", "deformation"]
    )
    parser.add_argument("--refresh", action="store_true")
    args = parser.parse_args()
    library.seed()
    folder = args.directory.resolve()
    src = folder / "assets/Field-operator.blend"
    with src.open("rb") as stream:
        asset = library.ingest(
            stream,
            src.name,
            "CC0 base and textile, adapted equipment. Human review pending.",
            "Innerscene / MakeHuman and Rob Tuytel / Poly Haven, fitted in CineForge",
            ["field-suit", "character", "adult", "diver"],
        )
    if args.task == "deformation":
        return deformation(asset, folder / "deformation", args.refresh)
    if args.task in ("swim", "sequence"):
        from scripts.study_cave import route

        p = route(folder, asset, args.task)
    else:
        p = exercise(asset, args.task)
    shoot(p, folder / args.task, args.refresh)


if __name__ == "__main__":
    main()
