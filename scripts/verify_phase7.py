"""Decode real footage into paired review sheets. References stay local."""

import argparse
import hashlib
import json
import subprocess
from fractions import Fraction
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageOps

from engine.core.models import Project


def metrics(frame):
    rgb = np.asarray(frame, dtype=float) / 255
    y = rgb @ [0.2126, 0.7152, 0.0722]
    return {
        "median_luma": round(float(np.median(y)), 4),
        "dark_fraction": round(float(np.mean(y < 0.012)), 4),
        "bright_fraction": round(float(np.mean(y > 0.988)), 4),
        "luma_spread": round(float(np.ptp(np.percentile(y, [5, 95]))), 4),
    }


def tile(sheet, image, row, col, caption):
    copy = ImageOps.contain(image, (480, 270), Image.Resampling.LANCZOS)
    left, top = col * 496, row * 312
    sheet.paste(copy, (left + (496 - copy.width) // 2, top + (278 - copy.height) // 2))
    ImageDraw.Draw(sheet).text((left + 9, top + 281), caption, fill="#e2e4e6")


def review(movie, folder, references=(), project=None):
    if len(references) > 12:
        raise ValueError("Review at most twelve reference frames per sheet.")
    probe = json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-select_streams", "v:0", "-show_streams",
        "-of", "json", str(movie),
    ]))["streams"][0]
    fps = Fraction(probe["avg_frame_rate"])
    size = probe["width"], probe["height"]
    count = int(probe["nb_frames"])
    if project:
        expected = sum(max(1, int(s.duration_seconds * project.settings.fps + .5)) for s in project.scenes)
        if (count, fps, size) != (expected, project.settings.fps, project.settings.size):
            raise ValueError("Video timing or dimensions differ from the requested project.")
    rows = len(references) or min(count, 6)
    if count < rows:
        raise ValueError("More references than video frames.")
    points = {int((i + 0.5) * count / rows): i for i in range(rows)}
    sheet = Image.new("RGB", (496 * (2 if references else 1), 312 * rows), "#13181d")
    samples = []
    longest, repeats, last = 0, 0, None
    # Inspect all frames at reduced resolution. Keep only the current frame.
    w, h = (480, 270) if size[0] >= size[1] else (270, 480)
    cmd = [
        "ffmpeg", "-v", "error", "-i", str(movie), "-map", "0:v:0",
        "-vf", f"scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2",
        "-fps_mode", "passthrough", "-pix_fmt", "rgb24", "-f", "rawvideo", "-",
    ]
    with subprocess.Popen(cmd, stdout=subprocess.PIPE) as proc:
        for i in range(count):
            raw = proc.stdout.read(w * h * 3)
            if len(raw) != w * h * 3:
                raise ValueError("Incomplete FFmpeg decode")
            digest = hashlib.sha256(raw).digest()
            repeats = repeats + 1 if digest == last else 0
            longest = max(repeats, longest)
            last = digest
            if i in points:
                row = points[i]
                frame = Image.frombytes("RGB", (w, h), raw)
                item = {"frame": i, "seconds": round(float(i / fps), 4), "render": metrics(frame)}
                tile(sheet, frame, row, 0, f"RENDER   {i}   {item['seconds']} s")
                if references:
                    with Image.open(references[row]) as src:
                        ref = ImageOps.exif_transpose(src).convert("RGB")
                        item["reference"] = metrics(ref)
                        tile(sheet, ref, row, 1, f"REFERENCE   {row + 1}   LOCAL REVIEW ONLY")
                samples.append(item)
        if proc.stdout.read(1) or proc.wait():
            raise ValueError("FFmpeg stream does not match the reported frame count")
    report = {
        "frames": count, "fps": float(fps), "size": size,
        "seconds": float(count / fps), "longest_repeated_pairs": longest,
        "reference_count": len(references), "samples": samples,
        "status": "Manual visual review required" if references else "Reference images missing",
    }
    folder.mkdir(exist_ok=True, parents=True)
    sheet.save(folder / "review.jpg", quality=94)
    (folder / "review.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("video", type=Path)
    cli.add_argument("folder", type=Path)
    cli.add_argument("--reference", action="append", default=[], type=Path)
    cli.add_argument("--project", type=Path)
    args = cli.parse_args()
    spec = Project.model_validate_json(args.project.read_bytes()) if args.project else None
    print(json.dumps(review(args.video, args.folder, args.reference, spec), indent=2))
