"""Portable, resumable offline finishing for the CineForge DXB aerial .blend."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import zlib

NAME = "DXB_Aerial_Shot_01"
STILLS = (0, 120, 239)
MOTION = range(115, 127)
V2_STILLS = (0, 60, 120, 180, 239)


def blender():
    path = shutil.which(os.environ.get("BLENDER_BIN", "blender"))
    if path:
        return path
    dirs = [Path("/Applications"), Path.home() / "Applications"]
    patterns = [(d, "Blender*.app/Contents/MacOS/Blender") for d in dirs]
    if os.name == "nt":
        patterns.extend(
            (Path(os.environ[k]), "Blender Foundation/Blender */blender.exe")
            for k in ("PROGRAMFILES", "LOCALAPPDATA")
            if k in os.environ
        )
    for d, pattern in patterns:
        for p in sorted(
            d.glob(pattern), key=lambda p: ("4.5" in str(p), str(p)), reverse=True
        ):
            if p.is_file() and os.access(p, os.X_OK):
                return str(p)
    raise SystemExit("Install Blender 4.5 LTS or set BLENDER_BIN.")


def valid(path, width, height):
    """Check actual PNG size, CRCs and terminal chunk before trusting a resumed frame."""
    if not path.is_file():
        return False
    buf = path.read_bytes()
    if (
        buf[:8] != b"\x89PNG\r\n\x1a\n"
        or buf[12:16] != b"IHDR"
        or buf[16:24] != struct.pack(">II", width, height)
    ):
        return False
    at = 8
    while at + 12 <= len(buf):
        size = int.from_bytes(buf[at : at + 4], "big")
        end = at + 8 + size
        if end + 4 > len(buf) or zlib.crc32(buf[at + 4 : end]) != int.from_bytes(
            buf[end : end + 4], "big"
        ):
            return False
        if buf[at + 4 : at + 8] == b"IEND":
            return end + 4 == len(buf)
        at = end + 4
    return False


def encode(directory, indices, file, size):
    temp = file.with_suffix(".part.mp4")
    subprocess.run(
        [
            "ffmpeg",
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            "-framerate",
            "24",
            "-start_number",
            str(indices[0]),
            "-i",
            str(directory / "%04d.png"),
            "-frames:v",
            str(len(indices)),
            "-an",
            "-vf",
            "scale=out_color_matrix=bt709",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-preset",
            "slow",
            "-crf",
            "14",
            "-colorspace",
            "bt709",
            "-color_primaries",
            "bt709",
            "-color_trc",
            "bt709",
            "-movflags",
            "+faststart",
            str(temp),
        ],
        check=True,
    )
    meta = json.loads(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-count_frames",
                "-show_streams",
                "-of",
                "json",
                str(temp),
            ]
        )
    )["streams"]
    v = meta[0]
    if (
        len(meta) != 1
        or int(v["nb_read_frames"]) != len(indices)
        or v["avg_frame_rate"] != "24/1"
        or (v["width"], v["height"]) != size
        or abs(float(v["duration"]) - len(indices) / 24) > 0.0001
    ):
        raise ValueError("Export metadata mismatch")
    temp.replace(file)


# Executed only by Blender, with auto-execution from the project disabled.
CHECK = """
import bpy
s=bpy.context.scene
r=s.render
c=s.cycles
assert (s.frame_start,s.frame_end,r.fps,r.fps_base)==(0,239,24,1)
assert (r.resolution_x,r.resolution_y,r.resolution_percentage)==(1920,1080,100)
assert r.engine=='CYCLES' and c.use_adaptive_sampling and c.samples==256
assert c.adaptive_min_samples==32 and abs(c.adaptive_threshold-.01)<.000001
assert c.use_denoising and c.denoiser=='OPENIMAGEDENOISE'
assert c.denoising_input_passes=='RGB_ALBEDO_NORMAL' and r.use_motion_blur
assert s.view_settings.view_transform=='AgX' and r.image_settings.file_format=='PNG'
assert not [i.name for i in bpy.data.images if i.source=='FILE' and not i.packed_file and i.filepath]
print('CineForge: multi-airline scene' if any("fleet_family" in o for o in s.objects) else 'CineForge: original scene')
print('CineForge: verified production settings,',s['stands_occupied'],'stands,',s['service_runs'],'service runs')
"""
PREVIEW = """
r.resolution_percentage=50
c.samples=4
c.adaptive_min_samples=4
print('Motion preview ONLY: 960 x 540, 4 samples')
"""


def run():
    ap = argparse.ArgumentParser()
    folder = Path(__file__).resolve().parent
    default_name = NAME + "_V2" if (folder / (NAME + "_V2.blend")).is_file() else NAME
    ap.add_argument(
        "--scene",
        type=Path,
        default=folder / (default_name + ".blend"),
    )
    ap.add_argument(
        "--stage", choices=["check", "stills", "motion", "film"], default="film"
    )
    ap.add_argument(
        "--preview", action="store_true", help="Separate 540p motion study only"
    )
    ap.add_argument("--threads", type=int, default=0)
    ap.add_argument(
        "--device",
        choices=["CPU", "OPTIX", "CUDA", "HIP", "METAL", "ONEAPI"],
        default="CPU",
    )
    args = ap.parse_args()
    scene = args.scene.resolve(strict=True)
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        sys.exit("Install FFmpeg with FFprobe and libx264.")
    variant = "preview" if args.preview else "production"
    size = (960, 540) if args.preview else (1920, 1080)
    digest = hashlib.sha256(scene.read_bytes()).hexdigest()
    output = scene.parent / (variant + "-" + digest[:16] + "-" + args.device)
    directory = output / "frames"
    directory.mkdir(exist_ok=True, parents=True)
    print("Working directory", output, flush=True)
    cmd = [
        blender(),
        "-b",
        "--factory-startup",
        "--disable-autoexec",
        str(scene),
        "--python-exit-code",
        "1",
        "--python-expr",
        CHECK + (PREVIEW if args.preview else ""),
        "-t",
        str(args.threads),
        "-o",
        str(directory / "####"),
    ]

    def render(indices):
        todo = [i for i in indices if not valid(directory / f"{i:04}.png", *size)]
        if todo:
            selection = ["-f", ",".join(map(str, todo))] if todo else []
            subprocess.run(
                cmd + selection + ["--", "--cycles-device", args.device], check=True
            )
        for i in indices:
            if not valid(directory / f"{i:04}.png", *size):
                sys.exit(f"Broken or missing frame {i}. Re-run to recover.")
        hashes = [
            hashlib.sha256((directory / f"{i:04}.png").read_bytes()).digest()
            for i in indices
        ]
        if len(set(hashes)) != len(indices):
            sys.exit("Identical PNGs detected. Inspect animation and resume.")

    preflight = subprocess.run(
        cmd + ["--", "--cycles-device", args.device],
        check=True,
        stdout=subprocess.PIPE,
        text=True,
    ).stdout
    print(preflight, flush=True)
    # A freshly built scene.blend has a generic filename. Inspect the actual
    # fleet so renaming a V1 file cannot satisfy the five-frame V2 review.
    is_v2 = "CineForge: multi-airline scene" in preflight
    if not is_v2 and (
        scene.stem.endswith("_V2") or "CineForge: original scene" not in preflight
    ):
        sys.exit("Cannot verify the expected scene version. Check the Blender file.")
    stills = V2_STILLS if is_v2 else STILLS
    movie_name = NAME + "_V2" if is_v2 else NAME
    if args.stage == "check":
        return
    for step, indices in [("stills", stills), ("motion", MOTION), ("film", range(240))]:
        render(indices)
        if step != "stills":
            filename = (
                "motion-115-126.mp4"
                if step == "motion"
                else movie_name + ("-preview" if args.preview else "") + ".mp4"
            )
            encode(directory, indices, output / filename, size)
        print("Completed", step, output, flush=True)
        if args.stage == step:
            return
        if (
            input("Inspect " + step + ". Type yes to continue rendering: ")
            .strip()
            .lower()
            != "yes"
        ):
            return


if __name__ == "__main__":
    run()
