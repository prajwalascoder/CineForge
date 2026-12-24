"""Record native review-frame measurements separately from artistic signoff."""

import argparse
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageChops, ImageStat

from scripts.render_dxb import MOTION, V2_STILLS, valid


def measure(directory, motion=False, size=(1920, 1080)):
    frames = sorted(set(V2_STILLS).union(MOTION if motion else []))
    previous = None
    records = []
    seen = set()
    for i in frames:
        path = directory / f"{i:04}.png"
        if not valid(path, *size):
            raise ValueError(f"Invalid or missing frame {i}")
        with Image.open(path) as im:
            rgb = im.convert("RGB")
        digest = hashlib.sha256(rgb.tobytes()).hexdigest()
        if digest in seen:
            raise ValueError(f"Duplicate decoded pixels in frame {i}")
        seen.add(digest)
        luma = rgb.convert("L")
        levels = luma.histogram()
        stats = ImageStat.Stat(luma)
        report = {
            "frame": i,
            "rgb_sha256": digest,
            "mean_luma": round(stats.mean[0], 4),
            "std_luma": round(stats.stddev[0], 4),
            "fraction_near_white": sum(levels[252:]) / sum(levels),
            "fraction_near_black": sum(levels[:4]) / sum(levels),
        }
        if records and records[-1]["frame"] + 1 == i:
            delta = ImageChops.difference(previous, luma)
            report["mean_absolute_luma_change"] = round(
                ImageStat.Stat(delta).mean[0], 4
            )
        previous = luma
        records.append(report)
    return dict(
        frames=records,
        size=size,
        scope="Decoded luma, clipping and pixel identity. Camera and object motion also change luma.",
        visual_approval=None,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path)
    parser.add_argument("--motion", action="store_true")
    args = parser.parse_args()
    print(json.dumps(measure(args.directory, args.motion), indent=2))
