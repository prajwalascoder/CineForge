"""Inspect a cached sequence, measure continuity, optionally try one new preview."""

import argparse
import json
from math import dist
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from engine.assets.library import seed
from engine.compositor.movie import render
from engine.core.config import DATA
from engine.core.models import Project, Render
from engine.director.cuts import manifest
from engine.renderer.frames import valid
from engine.scene_compiler.plan import compile_plan


def analyse(seg, size, first, stop):
    folder = DATA / "render_cache"
    anchors = folder / seg.plate / "camera.json"
    cameras = json.loads(anchors.read_bytes()) if anchors.is_file() else []
    previous = None
    jumps = []
    isolated = []
    exposure = []
    frames = range(first, stop)
    for i in frames:
        frame = folder / seg.key / f"{i:07}.jpg"
        if not valid(frame, size):
            raise ValueError(f"Recover {seg.scene.title} frame {i} first")
        with Image.open(frame) as img:
            y = np.asarray(img.convert("L").resize((320, 180)), dtype=np.int16)
        if previous is not None:
            jumps.append(float(np.abs(y - previous).mean()))
        previous = y
        exposure.append(float(y.mean()))
        center = y[1:-1, 1:-1]
        around = np.maximum.reduce(
            (y[1:-1, :-2], y[1:-1, 2:], y[:-2, 1:-1], y[2:, 1:-1])
        )
        isolated.append(float((center - around > 36).mean()))
    target = next(
        (
            sh.camera
            for sh in reversed(seg.scene.shots)
            if round(sh.start * seg.length / seg.scene.duration_seconds) <= first
        ),
        seg.scene.camera,
    ).target
    notes = []
    if jumps and min(jumps) < 0.02:
        notes.append("Check freeze or near-static interval")
    if jumps and max(jumps) > 40:
        notes.append("Check abrupt image change within cut")
    if max(isolated) > 0.0004:
        notes.append("Check bright sample noise or fine detail")
    if min(exposure) < 25 or max(exposure) > 225:
        notes.append("Check exposure")
    steps = []
    outside = 0
    if cameras:
        if len(cameras) != seg.length:
            raise ValueError("Incomplete camera telemetry")
        for i in frames:
            if i > first:
                steps.append(dist(cameras[i]["eye"], cameras[i - 1]["eye"]))
            if target:
                xy = cameras[i]["at"].get(target)
                outside += int(xy is None or not all(0 <= x <= 1 for x in xy))
        if outside:
            notes.append("Target origin outside frame. Check intentional detail crop")
    return {
        "first": first,
        "stop": stop,
        "checks": notes,
        "origin_outside": outside if cameras and target else None,
        "max_camera_step_m": max(steps, default=None),
        "isolated_highlight_fraction": float(np.mean(isolated)),
        "mean_frame_delta": float(np.mean(jumps)) if jumps else None,
        "luma_range": [min(exposure), max(exposure)],
    }


def sheet(rows, dest):
    image = Image.new("RGB", (3 * 384, len(rows) * 248), "#14191c")
    draw = ImageDraw.Draw(image)
    for i, (seg, first, stop, title) in enumerate(rows):
        for j, k in enumerate((first, (first + stop - 1) // 2, stop - 1)):
            with Image.open(DATA / "render_cache" / seg.key / f"{k:07}.jpg") as frame:
                frame.thumbnail((380, 214))
                x = j * 384
                y = i * 248
                image.paste(frame, (x + (384 - frame.width) // 2, y))
                draw.text(
                    (x + 8, y + 219), f"{title[:48]}   /   {k:04}", fill="#efebe1"
                )
    image.save(dest, quality=93)


def inspect(p, dest):
    segments = compile_plan(Render(project=p))[0]
    report = manifest(p, segments)
    rows = []
    for seg in segments:
        for cut in report[seg.scene.scene_id]["cuts"]:
            a, b = cut["first"], cut["stop"]
            cut["image_checks"] = analyse(seg, p.settings.size, a, b)
            rows.append((seg, a, b, seg.scene.title))
            if len(rows) == 8:
                sheet(rows, dest / f"cuts_{seg.offset:07}.jpg")
                rows = []
    if rows:
        sheet(rows, dest / "cuts.jpg")
    (dest / "inspection.json").write_text(json.dumps(report, indent=2), encoding="utf8")


def retry(p, scene_id, first, count, dest):
    """Two takes maximum, linked to the same frame interval. Never replace a master."""
    if (
        p.settings.profile != "Preview"
        or p.settings.production
        or p.settings.viewport
        or p.settings.backend == "EEVEE"
    ):
        raise ValueError("Use an illustrative Cycles preview project")
    original = Render(project=p, scene_id=scene_id, first=first, last=first + count - 1)
    seg = compile_plan(original)[0][0]
    s = seg.scene
    if not s.film or not s.cinematic:
        raise ValueError("Use a film stage with editable optics")
    cuts = manifest(p, [seg])[scene_id]["cuts"]
    cut = next((c for c in cuts if c["first"] <= first and seg.stop <= c["stop"]), None)
    if not cut:
        raise ValueError("Choose a single camera cut")
    render(original, dest / "before.mp4")
    a = analyse(seg, p.settings.size, first, seg.stop)
    result = {"status": "Human review required", "before": a, "corrections": []}
    other = p.model_copy(deep=True)
    revised = next(x for x in other.scenes if x.scene_id == scene_id)
    if a["origin_outside"]:
        cam = revised.camera if cut["index"] < 0 else revised.shots[cut["index"]].camera
        if cam.focal_length_mm > 18:
            cam.focal_length_mm = max(18, round(0.8 * cam.focal_length_mm))
            result["corrections"].append("Widen lens to check root framing")
    if a["isolated_highlight_fraction"] > 0.0004 and not revised.film.denoise:
        revised.film.denoise = True
        result["corrections"].append("Enable denoising for isolated highlights")
    if result["corrections"]:
        if revised.direction:
            revised.direction.review = "Draft"
        revised.decisions = {}
        request = Render(
            project=Project.model_validate_json(other.model_dump_json()),
            scene_id=scene_id,
            first=first,
            last=seg.stop - 1,
        )
        render(request, dest / "after.mp4")
        updated = compile_plan(request)[0][0]
        result["after"] = analyse(updated, p.settings.size, first, seg.stop)
        (dest / "candidate.json").write_text(
            other.model_dump_json(indent=2), encoding="utf8"
        )
        sheet(
            [(seg, first, seg.stop, "Before"), (updated, first, seg.stop, "Candidate")],
            dest / "comparison.jpg",
        )
    (dest / "comparison.json").write_text(json.dumps(result, indent=2), encoding="utf8")
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("project", type=Path)
    cli.add_argument("folder", type=Path)
    cli.add_argument("--retry", metavar="SCENE")
    cli.add_argument("--first", type=int, default=0)
    cli.add_argument("--count", type=int, default=12)
    args = cli.parse_args()
    seed()
    p = Project.model_validate_json(args.project.read_bytes())
    args.folder.mkdir(parents=True, exist_ok=False)
    if args.retry:
        if not 2 <= args.count <= 120:
            cli.error("Choose 2 to 120 consecutive frames")
        retry(p, args.retry, args.first, args.count, args.folder)
    else:
        inspect(p, args.folder)
