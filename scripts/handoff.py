"""Package a validated local render for edit. Ranges use zero-based frame numbers."""

import argparse
import csv
import json
import shutil
import subprocess
from pathlib import Path

from engine.assets.library import seed
from engine.core import config
from engine.core.models import Project, Render
from engine.director.cuts import manifest
from engine.director.story import continuity
from engine.renderer.frames import valid
from engine.scene_compiler.plan import compile_plan


def write(path, data):
    path.write_text(json.dumps(data, indent=2, allow_nan=False), encoding="utf8")


def markers(project, report):
    for s in project.scenes:
        for i, cut in enumerate(report[s.scene_id]["cuts"]):
            yield [
                s.scene_id,
                i + 1,
                cut["frame"],
                cut["stop"] - cut["first"],
                s.title,
                cut["camera"]["preset"],
                s.narration if i == 0 else "",
                " / ".join(cut["actions"])
                or (s.direction.action if s.direction else ""),
                cut["status"],
            ]


def package(p, out, formats, inspect=False, scene_id=None):
    segments, files = compile_plan(Render(project=p))
    report = manifest(p, segments)
    notes = continuity(p)
    fps = p.settings.fps
    if scene_id and scene_id not in report:
        raise ValueError("Unknown scene")
    out.mkdir(parents=True, exist_ok=False)
    write(out / "project.json", p.model_dump(mode="json"))
    with (out / "markers.csv").open("w", encoding="utf-8-sig", newline="") as f:
        table = csv.writer(f)
        table.writerow(
            [
                "Scene",
                "Cut",
                "Start",
                "Frames",
                "Title",
                "Camera",
                "Narration at scene in",
                "Suggested sound cue",
                "Review",
            ]
        )
        for row in markers(p, report):
            table.writerow(
                [
                    "'" + v
                    if isinstance(v, str)
                    and v.lstrip().startswith(("=", "+", "-", "@"))
                    else v
                    for v in row
                ]
            )
    assets = [
        a.model_dump(
            mode="json",
            include={
                "id",
                "name",
                "license",
                "source",
                "version",
                "checksum",
                "attribution",
                "commercial_use",
                "redistribution",
            },
        )
        for a, _ in files.values()
    ]
    # Generated geometry has no imported library file. Keep its separate
    # provenance alongside file receipts so a purely procedural study has credits.
    if any(
        s.environment.preset
        in ("sorting", "cabin", "concourse", "boulevard", "chartroom")
        for s in p.scenes
    ):
        records = json.loads(
            (config.ROOT / "assets/phase77-licences.json").read_bytes()
        )
        assets.extend(records["assets"])
    write(out / "assets.json", assets)
    for n, seg in enumerate(segments, 1):
        s = seg.scene
        state = report[s.scene_id]
        state["warnings"].extend(notes[s.scene_id])
        state["subjects"] = {o.id: o.asset_id for o in s.objects}
        if scene_id and s.scene_id != scene_id:
            continue
        folder = out / f"{n:03}_{s.scene_id}"
        folder.mkdir()
        plate = config.DATA / "render_cache" / seg.plate
        cache = config.DATA / "render_cache" / seg.key
        if any(
            not valid(cache / f"{i:07}.jpg", p.settings.size) for i in range(seg.length)
        ):
            raise ValueError(f"Render or recover {s.scene_id} first")
        for file in ("camera.json", "motion.jsonl", "scene.blend", "runs.jsonl"):
            if (plate / file).is_file():
                shutil.copyfile(plate / file, folder / file)
        if s.cinematic and not (folder / "scene.blend").is_file():
            raise ValueError(f"Editable file missing for {s.scene_id}")
        if s.cinematic and (inspect or "exr" in formats):
            binary = config.find_blender()
            if not binary:
                raise ValueError(
                    "Install Blender to inspect the animation or render EXR"
                )
            base = [
                binary,
                "-b",
                "--factory-startup",
                "--disable-autoexec",
                str(folder / "scene.blend"),
                "--python-exit-code",
                "1",
            ]
            if inspect:
                subprocess.run(
                    [
                        *base,
                        "--python",
                        str(config.ROOT / "engine/renderer/stage/inspect_take.py"),
                        "--",
                        str(folder / "motion-review.json"),
                    ],
                    check=True,
                )
                state["evaluated"] = json.loads(
                    (folder / "motion-review.json").read_bytes()
                )
            if "exr" in formats:
                if p.settings.viewport:
                    raise ValueError("Choose a Cycles take for linear export")
                # Rerender geometry, bypass display-referred editorial overlays.
                subprocess.run(
                    [
                        *base,
                        "-o",
                        str(folder / "linear" / "CF_#######"),
                        "-F",
                        "OPEN_EXR",
                        "-f",
                        f"0..{seg.length - 1}",
                    ],
                    check=True,
                )
                if len(list((folder / "linear").glob("*.exr"))) != seg.length:
                    raise ValueError("Incomplete EXR sequence")
        elif "exr" in formats:
            raise ValueError("Linear EXR requires an editable cinematic scene")
        for fmt in sorted(set(formats) - {"exr"}):
            params = {
                "png": ["-start_number", "0", "CF_%07d.png"],
                "prores": [
                    "-c:v",
                    "prores_ks",
                    "-profile:v",
                    "3",
                    "-pix_fmt",
                    "yuv422p10le",
                    "edit.mov",
                ],
                "preview": [
                    "-c:v",
                    "libx264",
                    "-pix_fmt",
                    "yuv420p",
                    "-crf",
                    "16",
                    "preview.mp4",
                ],
            }[fmt]
            subprocess.run(
                [
                    "ffmpeg",
                    "-nostdin",
                    "-loglevel",
                    "error",
                    "-framerate",
                    str(fps),
                    "-i",
                    str(cache / "%07d.jpg"),
                    "-frames:v",
                    str(seg.length),
                    *params[:-1],
                    str(folder / params[-1]),
                ],
                check=True,
            )
    write(
        out / "sequence.json",
        {
            "fps": fps,
            "range": "zero-based, stop exclusive",
            "scenes": report,
            "provenance": "PNG, MOV and MP4 derive from finished JPEG frames. EXR is a linear Blender rerender without editorial overlays.",
            "status": "Human review required",
        },
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--scene")
    parser.add_argument("--inspect", action="store_true")
    parser.add_argument(
        "--formats",
        nargs="+",
        choices=["preview", "png", "exr", "prores"],
        default=["preview"],
    )
    args = parser.parse_args()
    seed()
    package(
        Project.model_validate_json(args.project.read_bytes()),
        args.folder.resolve(),
        args.formats,
        args.inspect,
        args.scene,
    )
