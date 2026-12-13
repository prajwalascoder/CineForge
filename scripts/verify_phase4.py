"""Decode the actual exports and audit the editable rigs with the same measurement code."""

import json
import shutil
import sys
from pathlib import Path

from engine.core.config import BLENDER, DATA, ROOT, run
from engine.core.models import Project, Render
from engine.scene_compiler.plan import compile_plan
from scripts.verify_phase3 import board, stills


def evaluate(blend, project, report):
    run(
        [
            BLENDER,
            "-b",
            "-t",
            "2",
            "--factory-startup",
            "--disable-autoexec",
            str(blend),
            "--python-exit-code",
            "1",
            "-P",
            str(ROOT / "engine/renderer/stage/inspect_atlas.py"),
            "--",
            str(project),
            str(report),
        ]
    )
    return json.loads(report.read_bytes())


def verify(out, baseline=None):
    checks, edits, projects = [out / name for name in ("Checks", "Blender", "Projects")]
    for folder in [checks, edits, projects]:
        folder.mkdir(exist_ok=True, parents=True)
    for file in (ROOT / "templates/phase4").iterdir():
        if file.suffix in (".jpg", ".json"):
            shutil.copyfile(file, projects / file.name)
    result = {}
    for key, filename in [
        ("views", "Studio-views.mp4"),
        ("file07", "The-Seventh-File.mp4"),
    ]:
        project = projects / f"{key}.json"
        p = Project.model_validate_json(project.read_bytes())
        seg = compile_plan(Render(project=p))[0][0]
        folder = DATA / "render_cache" / seg.key
        blend = edits / f"{key}.blend"
        shutil.copyfile(folder / "scene.blend", blend)
        video = out / filename
        stream = json.loads(
            run(
                [
                    "ffprobe",
                    "-v",
                    "error",
                    "-select_streams",
                    "v",
                    "-show_entries",
                    "stream=duration,nb_frames,codec_name,avg_frame_rate,width,height",
                    "-of",
                    "json",
                    str(video),
                ]
            )
        )["streams"][0]
        fps = p.settings.fps
        assert (
            stream["avg_frame_rate"] == f"{fps}/1"
            and int(stream["nb_frames"]) == seg.length
        )
        assert (
            float(stream["duration"]) == seg.length / fps
            and (stream["width"], stream["height"]) == p.settings.size
        )
        hashes = (
            run(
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
        )
        ids = [h.split()[-1] for h in hashes if not h.startswith("#")]
        assert len(ids) == seg.length
        stream["distinct_frames"] = len(set(ids))
        if key == "file07":
            assert len(set(ids)) == seg.length
        runs = [
            json.loads(row) for row in (folder / "runs.jsonl").read_text().splitlines()
        ]
        result[key] = {
            "video": stream,
            "cache_key": seg.key,
            "runs": [
                {a: b for a, b in entry.items() if a != "requested"} for entry in runs
            ],
        }
        times = (
            [0.45, 1.45, 2.45]
            if key == "views"
            else [
                0.92,
                2.65,
                4.6,
                6.55,
                8.57,
                10.53,
                12.52,
                14.16,
                15.37,
                16.46,
                17.3,
                18.9,
                19.95,
                20.8,
                22.6,
                24.58,
                26.2,
                27.74,
            ]
        )
        images = stills(video, times, fps)
        board(
            out / f"{key}.jpg",
            p.name,
            [("Headless 3D preview", [(t, images[round(t * fps)]) for t in times])],
        )
    data = evaluate(
        edits / "file07.blend", projects / "file07.json", checks / "Phase4.json"
    )
    result["performance"] = data
    assert data["frames"] == 672 and data["bones"] == 45 and data["cameras"] == 9
    assert data["max_grasp_mm"] < 2 and data["lift_m"] > 0.32
    assert data["max_stance_drift_mm"] < 5 and data["max_ground_penetration_mm"] < 1
    assert (
        data["boundary_joint_deg"][0] < 10
        and data["peak_joint_deg"][0] < 35
        and data["peak_root_change_m_s"][0] < 0.25
    )
    if baseline:
        compare = checks / "Phase3.json"
        result["baseline"] = evaluate(
            baseline / "Blender/A.blend", baseline / "Projects/A.json", compare
        )
        groups = []
        for video, title, times in [
            (baseline / "A.mp4", "Phase 3  /  After Hours", [1.1, 10.5, 15.8, 18.5]),
            (
                out / "The-Seventh-File.mp4",
                "Phase 4A  /  The Seventh File",
                [4.73, 11.05, 19.2, 21.67],
            ),
        ]:
            images = stills(video, times, 24)
            groups.append((title, [(t, images[round(t * 24)]) for t in times]))
        board(
            out / "comparison.jpg",
            "Motion review   /   office studies",
            groups,
            cols=4,
            width=400,
        )
    (out / "results.json").write_text(json.dumps(result, indent=2) + "\n")
    print(data)


if __name__ == "__main__":
    verify(Path(sys.argv[1]), Path(sys.argv[2]) if len(sys.argv) > 2 else None)
