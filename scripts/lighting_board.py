"""Reproducible side-by-side lighting proofs against the delivered Phase 2 cuts."""

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from engine.core.config import ROOT
from scripts.verify_phase3 import stills


def board(out, baseline):
    frame = Image.new("RGB", (1656, 1618), "#0d141b")
    draw = ImageDraw.Draw(frame)
    font = str(ROOT / "assets/DejaVuSans.ttf")

    def text(x, y, label, sz, color="#edf3fb"):
        draw.text((x, y), label, font=ImageFont.truetype(font, sz), fill=color)

    text(20, 15, "CINEFORGE    /    LIGHT & MATERIAL STUDIES", 26)
    text(20, 68, "02     •     Original preview", 22, "#abbfcf")
    text(836, 68, "03A     •     Cycles lighting proof", 22, "#efb05f")
    for i, (k, name, t, f) in enumerate(
        [
            ("A", "AFTER HOURS", 13.5, 436),
            ("B", "FIRST LIGHT", 8, 161),
            ("C", "ALIGNMENT", 1, 20),
        ]
    ):
        y = 113 + i * 500
        old = next(iter(stills(baseline / f"{k}.mp4", [t], 12).values()))
        with Image.open(out / "Proofs" / f"{k}{f}.jpg") as new:
            for x, pic in [(20, old), (836, new)]:
                frame.paste(pic.resize((800, 450), Image.Resampling.LANCZOS), (x, y))
        text(20, y + 460, f"{name}     /     {t:.2f} s", 17)
        text(836, y + 460, f"1280 × 720     /     {f / 24:.2f} s", 17)
    frame.save(out / "Lighting.jpg", quality=95)


if __name__ == "__main__":
    board(Path(sys.argv[1]), Path(sys.argv[2]))
