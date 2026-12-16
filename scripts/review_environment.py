"""Assemble a matched-frame sheet from the benchmark output without grading."""

import argparse
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def contact_sheet(folder: Path, neutral: bool, vista=False):
    columns = [
        ("before", "lit", "7.5  /  Original set"),
        ("revised", "lit", "7.6  /  Practical lighting"),
    ]
    if neutral:
        columns.append(("revised", "neutral", "7.6  /  Neutral check"))
    frames = ["D-wide", "D-close", "E-entry", "E-pool"]
    output = "review.png" if neutral else "comparison.png"
    if vista:
        frames = ["D-wide"]
        columns.append(("vista", "lit", "7.6  /  Revised ridges and sky"))
        output = "vista.png"
    canvas = Image.new(
        "RGB", (len(columns) * 496 + 16, len(frames) * 300 + 80), "#191c20"
    )
    font = ImageFont.load_default(size=18)
    draw = ImageDraw.Draw(canvas)
    draw.text(
        (16, 13),
        "CineForge     /     Environment studies     /     Pending review",
        "#d1e9e6",
        font,
    )
    baseline = {}
    for col, (study, light, title) in enumerate(columns):
        x = 16 + col * 496
        draw.text((x, 47), title, "white", font)
        report = json.loads((folder / study / "measurements.json").read_text())
        data = {frame["file"]: frame for frame in report["measurements"]}
        for row, shot in enumerate(frames):
            name = f"{shot}-{light}.png"
            info = data[name]
            check = [report[k] for k in ("samples", "width", "version")] + [
                info["camera"]
            ]
            if check != baseline.setdefault(shot, check):
                raise ValueError(f"Camera or settings mismatch for {name}")
            y = 76 + 300 * row
            with Image.open(folder / study / name) as image:
                canvas.paste(image.resize((480, 270), Image.Resampling.LANCZOS), (x, y))
            draw.text((x, y + 273), f"{shot}    /    {info['s']:.2f}s", "#bbc6c5", font)
    canvas.save(folder / output)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("folder", type=Path)
    p.add_argument("--neutral", action="store_true")
    p.add_argument("--vista", action="store_true")
    args = p.parse_args()
    contact_sheet(args.folder, args.neutral, args.vista)
