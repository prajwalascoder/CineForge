"""Render three independent HD proofs and compare to matching preview frames."""

import argparse
import json
import shutil
from pathlib import Path

from PIL import Image, ImageDraw

from engine.core.config import DATA, ROOT
from engine.core.models import Project, Render, Settings
from engine.motion_graphics.editorial import face
from engine.renderer.frames import frames
from engine.scene_compiler.plan import compile_plan


def proofs(dest):
    folder = dest / "HD"
    folder.mkdir(exist_ok=True, parents=True)
    sheet = Image.new("RGB", (1316, 1240), "#091923")
    draw = ImageDraw.Draw(sheet)
    draw.text((12, 16), "Preview    /    360p", font=face(22, True), fill="#8ddfd4")
    draw.text((664, 16), "Standard    /    720p", font=face(22, True), fill="#8ddfd4")
    results = {}
    p = Project.model_validate_json(
        (ROOT / "templates/northwell/project.json").read_bytes()
    )
    for i, (name, seconds) in enumerate(
        [("dispatch", 2.5), ("couple", 3.25), ("crest", 3)]
    ):
        y = 54 + 395 * i
        for col, profile in enumerate(["Preview", "720p"]):
            p.settings = Settings.preset(profile)
            frame = round(seconds * p.settings.fps)
            segments, assets = compile_plan(
                Render(project=p, scene_id=name, first=frame, last=frame)
            )
            seg = segments[0]
            paths = frames(seg, p, assets, lambda hit: None, lambda: None)
            if col:
                shutil.copyfile(paths[0], folder / (name + ".jpg"))
                results[name] = json.loads(
                    (DATA / "render_cache" / seg.plate / "runs.jsonl")
                    .read_text()
                    .splitlines()[-1]
                )
                print(name, results[name], flush=True)
            with Image.open(paths[0]) as im:
                sheet.paste(
                    im.resize((640, 360), Image.Resampling.LANCZOS), (12 + 652 * col, y)
                )
        draw.text((12, y + 366), seg.scene.title, font=face(16, True), fill="#c9e6ed")
    sheet.save(dest / "Quality.jpg", quality=95)
    (folder / "timings.json").write_text(json.dumps(results, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    proofs(parser.parse_args().folder)
