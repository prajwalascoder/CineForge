"""Verify the completed Northwell Preview export against the original render cache."""

import argparse
import hashlib
import json
import shutil
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from engine.core.config import BLENDER, DATA, ROOT
from engine.core.models import Project, Render
from engine.motion_graphics.editorial import face
from engine.scene_compiler.plan import compile_plan


def bundle(dest):
    path = ROOT / "templates/northwell/project.json"
    project = Project.model_validate_json(path.read_bytes())
    segments, _ = compile_plan(Render(project=project))
    movie = dest / "Northwell.mp4"
    info = json.loads(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "v:0",
                "-show_entries",
                "stream=width,height,codec_name,duration,nb_frames,avg_frame_rate",
                "-of",
                "json",
                str(movie),
            ]
        )
    )["streams"][0]
    assert (
        info["width"],
        info["height"],
        info["avg_frame_rate"],
        info["nb_frames"],
        float(info["duration"]),
    ) == (640, 360, "12/1", "720", 60)
    for folder in ("Blender", "Cameras"):
        (dest / folder).mkdir(exist_ok=True)
    stats = {}
    for s in segments:
        name = s.scene.scene_id
        plate = DATA / "render_cache" / s.plate
        shutil.copyfile(plate / "scene.blend", dest / "Blender" / f"{name}.blend")
        shutil.copyfile(plate / "camera.json", dest / "Cameras" / f"{name}.json")
        runs = [
            json.loads(line) for line in (plate / "runs.jsonl").read_text().splitlines()
        ]
        stats[name] = {
            "start": s.offset / 12,
            "frames": s.length,
            "blender_job_seconds": round(sum(r["seconds"] for r in runs), 3),
            "max_rss_mib": round(max(r["peak_rss"] for r in runs) / 2**20, 1),
            "jobs": len(runs),
        }
    shutil.copyfile(path, dest / "project.json")
    subprocess.run(
        [
            BLENDER,
            "-b",
            "-t",
            "2",
            "--factory-startup",
            "--disable-autoexec",
            "--python-exit-code",
            "1",
            "-P",
            str(ROOT / "engine/renderer/stage/inspect_northwell.py"),
            "--",
            str(dest),
        ],
        check=True,
    )
    motion = json.loads((dest / "motion.json").read_text())
    sheet = Image.new("RGB", (1224, len(segments) * 264 + 16), "#091923")
    compare = Image.new("RGB", (1316, 4 * 398 + 62), "#091923")
    ImageDraw.Draw(compare).text(
        (12, 16), "01   /   Blender render", font=face(22, True), fill="#8ddfd4"
    )
    ImageDraw.Draw(compare).text(
        (664, 16), "02   /   Finished frame", font=face(22, True), fill="#8ddfd4"
    )
    moments = {"inlet": 68, "core": 26, "cutaway": 65, "couple": 40}
    seen = set()
    with subprocess.Popen(
        [
            "ffmpeg",
            "-v",
            "error",
            "-i",
            str(movie),
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "pipe:1",
        ],
        stdout=subprocess.PIPE,
    ) as proc:
        for i, s in enumerate(segments):
            name = s.scene.scene_id
            assert motion[name]["frames"] == s.length
            picks = [round((s.length - 1) * f) for f in (0.1, 0.5, 0.86)]
            changes = []
            last = None
            for j in range(s.length):
                data = proc.stdout.read(640 * 360 * 3)
                assert len(data) == 640 * 360 * 3
                seen.add(hashlib.sha256(data).digest())
                frame = np.frombuffer(data, dtype=np.uint8).astype(np.int16)
                if last is not None:
                    changes.append(float(np.abs(frame - last).mean()))
                last = frame
                if j in picks:
                    x = 12 + picks.index(j) * 404
                    y = 12 + i * 264
                    sheet.paste(
                        Image.frombytes("RGB", (640, 360), data).resize(
                            (396, 223), Image.Resampling.LANCZOS
                        ),
                        (x, y),
                    )
                    ImageDraw.Draw(sheet).text(
                        (x, y + 229),
                        f"{(s.offset + j) / 12:05.2f}s    /    {s.scene.title}",
                        font=face(14, True),
                        fill="#c9e6ed",
                    )
                if j == moments.get(name):
                    y = 54 + list(moments).index(name) * 398
                    with Image.open(
                        DATA / "render_cache" / s.plate / f"{j:07}.jpg"
                    ) as im:
                        compare.paste(im, (12, y))
                    compare.paste(Image.frombytes("RGB", (640, 360), data), (664, y))
                    ImageDraw.Draw(compare).text(
                        (12, y + 367),
                        s.scene.title,
                        font=face(16, True),
                        fill="#c9e6ed",
                    )
            stats[name].update(
                min_frame_difference=round(min(changes), 4),
                mean_frame_difference=round(sum(changes) / len(changes), 4),
                **motion[name],
            )
        assert not proc.stdout.read(1) and proc.wait() == 0
    assert len(seen) == 720
    sheet.save(dest / "Contact.jpg", quality=94)
    compare.save(dest / "Comparison.jpg", quality=94)
    report = {
        "video": info,
        "distinct_decoded_frames": len(seen),
        "sha256": hashlib.sha256(movie.read_bytes()).hexdigest(),
        "shots": stats,
    }
    (dest / "results.json").write_text(json.dumps(report, indent=2) + "\n")
    print(info, len(seen), "distinct frames")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    bundle(parser.parse_args().folder.resolve())
