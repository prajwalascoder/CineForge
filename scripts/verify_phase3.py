"""Decode each film, measure geometry and export editable scenes and review boards."""

import json
import shutil
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from engine.core.config import BLENDER, DATA, ROOT, run
from engine.core.models import Project, Render
from engine.scene_compiler.plan import compile_plan

TIMES = {
    "A": [0.65, 2.7, 4.6, 5.55, 6.6, 7.94, 8.9, 10.7, 12.4, 14.9, 16.15, 18.7],
    "B": [0.25, 1.4, 2.8, 3.7, 4.5, 5.32, 6, 6.7, 7.6, 8.32, 9.92, 11.7],
    "C": [0.08, 0.47, 0.96, 1.45, 1.99, 2.17, 2.74, 3.1, 3.66, 4, 4.39, 4.91],
}
MATCHES = {
    "A": ([1, 3.4, 7.8, 11.9, 13.5], [1.35, 5.5, 11.1, 16.2, 18.55]),
    "B": ([1, 5.7, 7, 9.9, 13.5], [1, 3.7, 5.1, 6.68, 10.4]),
    "C": ([1, 2.3, 3.6, 4.6, 5.4], [0.45, 1.77, 2.84, 3.81, 4.81]),
}


def stills(video, seconds, fps):
    frames = sorted({round(t * fps) for t in seconds})
    expr = "+".join(f"eq(n\\,{k})" for k in frames)
    data = run(
        [
            "ffmpeg",
            "-loglevel",
            "error",
            "-xerror",
            "-i",
            str(video),
            "-vf",
            "select=" + expr,
            "-fps_mode",
            "passthrough",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-",
        ]
    )
    step = 640 * 360 * 3
    assert len(data) == len(frames) * step
    return {
        n: Image.frombytes("RGB", (640, 360), data[j * step : (j + 1) * step])
        for j, n in enumerate(frames)
    }


def board(path, title, groups, cols=3, width=460):
    h = round(width * 9 / 16)
    bg = "#0d141b"
    im = Image.new(
        "RGB",
        (
            cols * (width + 8) + 24,
            sum(42 + ((len(g) + cols - 1) // cols) * (h + 30) for _, g in groups) + 78,
        ),
        bg,
    )
    d = ImageDraw.Draw(im)
    font = lambda n: ImageFont.truetype(str(ROOT / "assets/DejaVuSans.ttf"), n)
    d.text((16, 16), title, font=font(25), fill="white")
    y = 59
    for name, group in groups:
        d.text((16, y), name, font=font(18), fill="#ebb974")
        y += 34
        for j, (ts, picture) in enumerate(group):
            x = 16 + (j % cols) * (width + 8)
            im.paste(picture.resize((width, h), Image.Resampling.LANCZOS), (x, y))
            d.text((x + 1, y + h + 3), f"{ts:05.2f} s", font=font(14), fill="#b7cedb")
            if (j + 1) % cols == 0:
                y += h + 30
        y += 8
    im.save(path, quality=94)


def verify(k, out, baseline=None):
    template = ROOT / f"templates/phase3/{k}.json"
    project = Project.model_validate_json(template.read_bytes())
    seg = compile_plan(Render(project=project))[0][0]
    folder = DATA / "render_cache" / seg.key
    video = out / f"{k}.mp4"
    for part in ("Blender", "Projects", "Proofs"):
        (out / part).mkdir(parents=True, exist_ok=True)
    shutil.copyfile(template, out / "Projects" / template.name)
    proof_template = template.with_name(f"{k}-proof.json")
    shutil.copyfile(proof_template, out / "Projects" / proof_template.name)
    request = Render.model_validate_json(proof_template.read_bytes())
    proof_seg = compile_plan(request)[0][0]
    still = DATA / "render_cache" / proof_seg.key / f"{proof_seg.start:07}.jpg"
    if still.exists():
        shutil.copyfile(still, out / "Proofs" / f"{k}{proof_seg.start}.jpg")
    blend = out / "Blender" / f"{k}.blend"
    shutil.copyfile(folder / "scene.blend", blend)
    mp = out / f"{k}-motion.json"
    run(
        [
            BLENDER,
            "-b",
            "--factory-startup",
            "--disable-autoexec",
            str(blend),
            "--python-exit-code",
            "1",
            "-P",
            str(ROOT / "engine/renderer/stage/inspect_film.py"),
            "--",
            k,
            str(mp),
        ]
    )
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
    fps = project.settings.fps
    assert (
        int(stream["nb_frames"]) == seg.length
        and float(stream["duration"]) == seg.length / fps
    )
    assert (
        stream["avg_frame_rate"] == f"{fps}/1"
        and (stream["width"], stream["height"]) == project.settings.size
    )
    hashes = run(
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
    ).decode()
    keys = [
        line.split()[-1] for line in hashes.splitlines() if not line.startswith("#")
    ]
    assert len(keys) == seg.length and len(set(keys)) == seg.length
    runs = [json.loads(l) for l in (folder / "runs.jsonl").read_text().splitlines()]
    results = dict(stream)
    results.update(
        unique_frames=len(set(keys)),
        runs=[{a: b for a, b in r.items() if a != "requested"} for r in runs],
    )
    (out / f"{k}-results.json").write_text(json.dumps(results, indent=2))
    times = TIMES[k]
    old, new = MATCHES[k]
    images = stills(video, times + new, fps)
    board(
        out / f"After{k}.jpg",
        project.name,
        [
            (
                "3B    /    CPU motion preview",
                [(t, images[round(t * fps)]) for t in times],
            )
        ],
    )
    if baseline:
        original = stills(baseline / f"{k}.mp4", old, 12)
        board(
            out / f"Comparison{k}.jpg",
            project.name,
            [
                (
                    "Phase 2     /     Cycles preview",
                    [(t, original[round(t * 12)]) for t in old],
                ),
                (
                    "Phase 3     /     Blender geometry preview",
                    [(t, images[round(t * fps)]) for t in new],
                ),
            ],
            5,
            328,
        )
    print(k, results, flush=True)


if __name__ == "__main__":
    dest = Path(sys.argv[1]).resolve()
    baseline = Path(sys.argv[2]) if len(sys.argv) > 2 else None
    for k in sys.argv[3:] or "ABC":
        verify(k, dest, baseline)
