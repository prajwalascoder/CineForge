"""Decode all final studies and assemble an ungraded cross-category review reel."""

import argparse
import hashlib
import json
import subprocess
from pathlib import Path

from engine.core.models import Project
from scripts.benchmark_phase75 import STUDIES, check
from scripts.verify_phase7 import review

REEL = ("aviation", "historical", "maritime", "urban", "science", "interior")


def frame_count(movie):
    result = subprocess.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-i",
            str(movie),
            "-map",
            "0:v:0",
            "-f",
            "framemd5",
            "-",
        ],
        text=True,
    )
    hashes = [
        line.split(",")[-1].strip()
        for line in result.splitlines()
        if line and not line.startswith("#")
    ]
    return len(hashes), len(set(hashes))


def frames(movie, positions, grid, width):
    points = "+".join(f"eq(n,{n})" for n in positions)
    filters = f"select='{points}',scale={width}:-2,tile={grid}:padding=4:color=0x101a20"
    subprocess.run(
        [
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-i",
            str(movie),
            "-vf",
            filters,
            "-frames:v",
            "1",
            "-q:v",
            "2",
            "-y",
            str(movie.with_name("frames.jpg")),
        ],
        check=True,
    )


def inspect(folder):
    summaries = {}
    for name in (*STUDIES, "cave-rescue"):
        dest = folder / name
        info = json.loads((dest / "measurements.json").read_bytes())
        project = Project.model_validate_json((dest / "project.json").read_bytes())
        movie = dest / "study.mp4"
        report = review(movie, dest, project=project)
        check(report)
        count, unique = frame_count(movie)
        if (
            count != info["frames"]
            or info["sha256"] != hashlib.sha256(movie.read_bytes()).hexdigest()
        ):
            raise ValueError(f"Changed file or frame count in {name}")
        if name != "cave-rescue":
            run = json.loads((dest / "runs.jsonl").read_text().splitlines()[-1])
            info["last_blender_peak_rss_bytes"] = run["peak_rss"]
        info["unique_decoded"] = unique
        summaries[name] = info
    cave = folder / "cave-rescue" / "study.mp4"
    frames(cave, [10, 31, 49, 77], "2x2", 512)
    dest = folder / "cross-category"
    dest.mkdir(exist_ok=True)
    playlist = dest / "studies.txt"
    playlist.write_text("".join(f"file '../{name}/study.mp4'\n" for name in REEL))
    movie = dest / "study.mp4"
    subprocess.run(
        [
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(playlist),
            "-map",
            "0:v:0",
            "-c",
            "copy",
            "-movflags",
            "+faststart",
            "-y",
            str(movie),
        ],
        check=True,
    )
    report = review(movie, dest)
    check(report)
    starts = []
    count = 0
    for key in REEL:
        starts.append(count + summaries[key]["frames"] // 2)
        count += summaries[key]["frames"]
    if report["frames"] != count or report["fps"] != 12:
        raise ValueError("Review reel timing changed")
    frames(movie, starts, "2x3", 480)
    summaries["cross-category"] = {
        "order": REEL,
        "frames": count,
        "seconds": report["seconds"],
        "unique_decoded": frame_count(movie)[1],
        "sha256": hashlib.sha256(movie.read_bytes()).hexdigest(),
    }
    (folder / "results.json").write_text(json.dumps(summaries, indent=2) + "\n")
    return summaries


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    print(json.dumps(inspect(parser.parse_args().folder), indent=2))
