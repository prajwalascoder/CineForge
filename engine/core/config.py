import os
import platform
import shutil
import subprocess
from pathlib import Path

import psutil

ROOT = Path(__file__).resolve().parents[2]
DATA = Path(os.getenv("CINEFORGE_HOME", ROOT / "data")).resolve()
for d in ("library", "outputs", "render_cache", "jobs"):
    (DATA / d).mkdir(exist_ok=True, parents=True)
BLENDER = os.getenv("BLENDER_BIN") or shutil.which("blender")


def run(args, **kwargs):
    return subprocess.run(args, check=True, capture_output=True, **kwargs).stdout


def capabilities():
    def version(binary):
        try:
            return (
                run(
                    [binary, "--version" if binary == BLENDER else "-version"],
                    timeout=12,
                )
                .decode()
                .splitlines()[0]
            )
        except (OSError, subprocess.SubprocessError, IndexError, UnicodeError):
            return "unavailable"

    threads = psutil.cpu_count() or 1
    memory = psutil.virtual_memory().total
    try:
        quota, period = Path("/sys/fs/cgroup/cpu.max").read_text().split()
        threads = min(threads, max(1, int(quota) // int(period)))
        memory = min(memory, int(Path("/sys/fs/cgroup/memory.max").read_text()))
    except (OSError, ValueError):
        pass
    gpu = []
    if BLENDER:
        try:
            report = run(
                [
                    BLENDER,
                    "-b",
                    "-t",
                    "2",
                    "-noaudio",
                    "--factory-startup",
                    "--disable-autoexec",
                    "--python",
                    str(ROOT / "engine/renderer/probe.py"),
                ],
                timeout=30,
            ).decode()
            gpu = [l[7:] for l in report.splitlines() if l.startswith("DEVICE ")]
        except (OSError, subprocess.SubprocessError, UnicodeError):
            gpu = []
    return {
        "platform": platform.platform(),
        "cpu": threads,
        "ram": round(memory / 2**30, 1),
        "disk": round(shutil.disk_usage(DATA).free / 2**30, 1),
        "gpu": gpu,
        "blender": version(BLENDER) if BLENDER else "unavailable",
        "ffmpeg": version("ffmpeg"),
        "ffprobe": version("ffprobe"),
    }
