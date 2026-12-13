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


def find_blender():
    override = os.getenv("BLENDER_BIN")
    if override:
        return shutil.which(os.path.expanduser(override))
    path = shutil.which("blender")
    if path:
        return path
    roots = []
    if platform.system() == "Darwin":
        roots = [
            (d, "Blender*.app/Contents/MacOS/Blender")
            for d in (Path.home() / "Applications", Path("/Applications"))
        ]
    elif platform.system() == "Windows":
        roots = [
            (Path(os.environ[key]), "Blender Foundation/Blender */blender.exe")
            for key in ("PROGRAMFILES", "LOCALAPPDATA")
            if os.getenv(key)
        ]
    elif platform.system() == "Linux":
        roots = [
            (d, "blender*/blender") for d in (Path("/opt"), Path.home() / ".local")
        ]
    for base, pattern in roots:
        for exe in sorted(
            base.glob(pattern), key=lambda p: ("4.5" in str(p), str(p)), reverse=True
        ):
            if exe.is_file() and os.access(exe, os.X_OK):
                return str(exe)
    return None


BLENDER = find_blender()


def run(args, **kwargs):
    return subprocess.run(args, check=True, capture_output=True, **kwargs).stdout


def capabilities():
    def version(binary):
        try:
            return (
                run(
                    [binary, "-b", "--version"]
                    if binary == BLENDER
                    else [binary, "-version"],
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
    engines = []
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
            engines = [
                line[7:] for line in report.splitlines() if line.startswith("ENGINE ")
            ]
            gpu = [l[7:] for l in report.splitlines() if l.startswith("DEVICE ")]
        except (OSError, subprocess.SubprocessError, UnicodeError):
            gpu = []
    return {
        "platform": platform.platform(),
        "cpu": threads,
        "ram": round(memory / 2**30, 1),
        "disk": round(shutil.disk_usage(DATA).free / 2**30, 1),
        "gpu": gpu,
        "registered_engines": engines,
        "blender": version(BLENDER) if BLENDER else "unavailable",
        "ffmpeg": version("ffmpeg"),
        "ffprobe": version("ffprobe"),
    }
