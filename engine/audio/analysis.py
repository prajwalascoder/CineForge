import re
import shutil
import subprocess
from io import BytesIO

from engine.assets.library import fetch, ingest
from engine.core.config import run


def analyse(key):
    a, path = fetch(key)
    if a.category != "audio":
        raise ValueError("Select an audio track")
    report = subprocess.run(
        [
            "ffmpeg",
            "-hide_banner",
            "-nostats",
            "-i",
            str(path),
            "-af",
            "silencedetect=noise=-42dB:d=0.35,ebur128=peak=true",
            "-f",
            "null",
            "-",
        ],
        check=True,
        capture_output=True,
    ).stderr.decode(errors="replace")
    silence = [float(x) for x in re.findall(r"silence_duration: ([0-9.]+)", report)]
    integrated = re.findall(r"I:\s+([\-0-9.]+) LUFS", report)
    return {
        "lufs": integrated[-1] if integrated else None,
        "silence": round(sum(silence), 2),
        "gaps": len(silence),
    }


def speech_tool():
    return shutil.which("espeak-ng") or shutil.which("espeak")


def narrate(text):
    binary = speech_tool()
    if not binary:
        raise ValueError("Install eSpeak NG to generate offline scratch narration.")
    if not text.strip() or len(text) > 6000:
        raise ValueError("Provide 1–6000 characters of narration")
    raw = run(
        [binary, "-v", "en-us", "-s", "145", "--stdout", "--stdin"],
        input=text.encode("utf-8"),
        timeout=90,
    )
    wav = run(
        [
            "ffmpeg",
            "-loglevel",
            "error",
            "-i",
            "-",
            "-c:a",
            "libmp3lame",
            "-b:a",
            "128k",
            "-f",
            "mp3",
            "-",
        ],
        input=raw,
    )
    return ingest(
        BytesIO(wav),
        "Scratch voice.mp3",
        "User script • verify publishing rights",
        "Local eSpeak scratch voice",
        ["voice", "generated"],
    )
