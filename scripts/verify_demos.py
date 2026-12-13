"""Verify complete preview exports and export editable Blender sources with contact sheets."""

import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image, ImageDraw

from engine.core.config import BLENDER, DATA, ROOT, run
from engine.core.models import Project, Render
from engine.renderer.frames import typeface
from engine.scene_compiler.plan import compile_plan


def verify(key, folder):
    project = Project.model_validate_json(
        (ROOT / "templates/phase2" / f"{key}.json").read_bytes()
    )
    segments, _ = compile_plan(Render(project=project))
    file = folder / f"{key}.mp4"
    stream = json.loads(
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
                str(file),
            ]
        )
    )["streams"][0]
    fps = project.settings.fps
    length = sum(s.length for s in segments)
    assert (
        stream["avg_frame_rate"] == f"{fps}/1"
        and int(stream["nb_frames"]) == length
        and float(stream["duration"]) == length / fps
    )
    assert (stream["width"], stream["height"]) == project.settings.size
    cuts = [
        seg.offset + round(shot.start * fps)
        for seg in segments
        for shot in seg.scene.shots
    ]
    picks = [
        round(a + (b - a - 1) * t)
        for a, b in zip(cuts, cuts[1:] + [length])
        for t in ([0.48] if key == "D" else [0.08, 0.5, 0.92])
    ]
    cols = 3
    sheet = Image.new("RGB", (cols * 400, 66 + 242 * (len(picks) // cols)), "#091321")
    d = ImageDraw.Draw(sheet)
    d.text((8, 15), project.name, fill="#e7eef5", font=typeface(26))
    d.text(
        (1188, 22),
        f"ILLUSTRATION   /   {len(cuts)} SHOTS    •    {length} FRAMES    •    {fps} FPS",
        font=typeface(14),
        fill="#6cdddc",
        anchor="ra",
    )
    seen = set()
    diffs = []
    last = None
    with subprocess.Popen(
        [
            "ffmpeg",
            "-v",
            "error",
            "-i",
            str(file),
            "-pix_fmt",
            "rgb24",
            "-f",
            "rawvideo",
            "pipe:1",
        ],
        stdout=subprocess.PIPE,
    ) as proc:
        for i in range(length):
            raw = proc.stdout.read(640 * 360 * 3)
            assert len(raw) == 640 * 360 * 3
            seen.add(hashlib.sha256(raw).digest())
            pixels = np.frombuffer(raw, np.uint8).astype(np.int16)
            if last is not None and i not in cuts:
                diffs.append(float(np.abs(pixels - last).mean()))
            last = pixels
            if i in picks:
                j = picks.index(i)
                x, y = j % cols * 400, j // cols * 242 + 60
                sheet.paste(
                    Image.frombytes("RGB", (640, 360), raw).resize(
                        (390, 219), Image.Resampling.LANCZOS
                    ),
                    (x + 5, y),
                )
                d.text(
                    (x + 6, y + 220),
                    f"{i / fps:05.2f} s    /    FRAME {i:03}",
                    font=typeface(12),
                    fill="#adc2d1",
                )
        assert not proc.stdout.read() and proc.wait() == 0
    assert len(seen) == length and min(diffs) > 0
    sheet.save(folder / f"{key}.jpg", quality=94)
    result = {
        "duration": length / fps,
        "fps": fps,
        "frames": length,
        "unique_decoded_frames": len(seen),
        "min_rgb_delta": round(min(diffs), 4),
        "cut_frames": cuts,
        "size": project.settings.size,
    }
    if key != "D":
        cache = DATA / "render_cache" / segments[0].key
        blend = folder / f"{key}.blend"
        shutil.copyfile(cache / "scene.blend", blend)
        runs = [
            json.loads(line) for line in (cache / "runs.jsonl").read_text().splitlines()
        ]
        result["runs"] = [
            {k: v for k, v in row.items() if k != "requested"} for row in runs
        ]
        with TemporaryDirectory() as tmp:
            out = Path(tmp) / "motion.json"
            subprocess.run(
                [
                    BLENDER,
                    "-b",
                    "--factory-startup",
                    "--disable-autoexec",
                    str(blend),
                    "--python-exit-code",
                    "1",
                    "-P",
                    str(ROOT / "engine/renderer/stage/inspect_motion.py"),
                    "--",
                    key,
                    str(out),
                ],
                check=True,
            )
            result["motion"] = json.loads(out.read_bytes())
    return result


if __name__ == "__main__":
    folder = Path(sys.argv[1]).resolve()
    result = {k: verify(k, folder) for k in "DABC"}
    (folder / "results.json").write_text(json.dumps(result, indent=2) + "\n")
