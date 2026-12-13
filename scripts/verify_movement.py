"""Inspect the optional four-clip studio performance reel."""

import json
import shutil
import sys
from pathlib import Path

from engine.core.config import BLENDER, DATA, ROOT, run
from engine.core.models import Project, Render
from engine.scene_compiler.plan import compile_plan
from scripts.verify_phase3 import board, stills


def inspect(out):
    video = out / "Motion-studies.mp4"
    project = Project.model_validate_json(
        (ROOT / "templates/phase4/locomotion.json").read_bytes()
    )
    (out / "Blender").mkdir(exist_ok=True)
    checks = out / "Checks"
    checks.mkdir(exist_ok=True)
    report = {}
    for seg in compile_plan(Render(project=project))[0]:
        folder = DATA / "render_cache" / seg.key
        shutil.copyfile(
            folder / "scene.blend", out / "Blender" / f"{seg.scene.scene_id}.blend"
        )
        report[seg.scene.scene_id] = [
            {k: v for k, v in json.loads(row).items() if k != "requested"}
            for row in (folder / "runs.jsonl").read_text().splitlines()
        ]
    stream = json.loads(
        run(
            [
                "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "v",
                "-show_entries",
                "stream=duration,nb_frames,avg_frame_rate",
                "-of",
                "json",
                str(video),
            ]
        )
    )["streams"][0]
    assert (
        float(stream["duration"]) == 12
        and int(stream["nb_frames"]) == 144
        and stream["avg_frame_rate"] == "12/1"
    )
    ids = [
        line.split()[-1]
        for line in run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-xerror",
                "-i",
                str(video),
                "-map",
                "0:v",
                "-f",
                "framemd5",
                "-",
            ]
        )
        .decode()
        .splitlines()
        if not line.startswith("#")
    ]
    stream["distinct_frames"] = len(set(ids))
    assert len(set(ids)) == 144
    (checks / "movement.json").write_text(
        json.dumps({"video": stream, "runs": report}, indent=2) + "\n"
    )
    times = [0.28 + i * 0.75 for i in range(16)]
    images = stills(video, times, 12)
    board(
        out / "locomotion.jpg",
        project.name,
        [
            (
                "Jog, stair ascent, descent and greeting",
                [(t, images[round(t * 12)]) for t in times],
            )
        ],
        cols=4,
        width=360,
    )
    run(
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
            str(ROOT / "engine/renderer/stage/inspect_steps.py"),
            "--",
            str(out),
        ]
    )
    print(stream)


if __name__ == "__main__":
    inspect(Path(sys.argv[1]))
