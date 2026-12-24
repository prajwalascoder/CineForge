"""One trusted SSH destination, set locally. Studio never provisions or bills."""

import json
import os
import re
import shlex
import shutil
import subprocess
import time
from pathlib import Path
from queue import Empty, Queue
from threading import Thread
from typing import Literal

from pydantic import Field

from engine.assets.worlds import sha
from engine.core.models import Model

WORKER = Path(__file__).with_name("gpu_worker.py")


class Remote(Model):
    host: str = Field(pattern=r"^[a-zA-Z0-9][a-zA-Z0-9_.-]{0,127}$")
    device: str = Field(min_length=1, max_length=350)
    minutes: int = Field(ge=1, le=1440)
    hourly: float = Field(ge=0, le=10000)
    allow_transfer: Literal[True]


def host():
    alias = os.environ.get("CINEFORGE_GPU_HOST", "cineforge-gpu")
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]{0,127}", alias):
        raise ValueError("CINEFORGE_GPU_HOST must name an OpenSSH config entry")
    return alias


def command(alias):
    if not shutil.which("ssh"):
        raise ValueError("Install the OpenSSH client first")
    if alias != host():
        raise ValueError("SSH destination changed. Check the connection again.")
    return [
        "ssh",
        "-T",
        "-oBatchMode=yes",
        "-oStrictHostKeyChecking=yes",
        "-oForwardAgent=no",
        "-oForwardX11=no",
        "-oClearAllForwardings=yes",
        "-oControlMaster=no",
        "-oControlPath=none",
        "-oConnectTimeout=12",
        "-oServerAliveInterval=15",
        "-oServerAliveCountMax=2",
        alias,
        "python3 -u -c " + shlex.quote(WORKER.read_text(encoding="utf8")),
    ]


def probe():
    alias = host()
    try:
        # The runner watches stdin for disconnection during renders. Leave
        # the pipe open here too until the worker has finished its GPU check.
        with subprocess.Popen(
            command(alias),
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
        ) as proc:
            lines = []

            def read():
                for line in proc.stdout:
                    lines.append(line.decode(errors="replace").strip())

            reader = Thread(target=read, daemon=True)
            reader.start()
            try:
                proc.stdin.write(b'{"frames":[],"seconds":40}\n')
                proc.stdin.flush()
                proc.wait(timeout=55)
            finally:
                if proc.poll() is None:
                    proc.kill()
                    proc.wait()
                reader.join(timeout=2)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise ValueError(
            "SSH check failed or timed out. Verify the host and key."
        ) from exc
    for line in lines:
        if line.startswith('{"device":') and proc.returncode == 0:
            return {"host": alias, "device": json.loads(line)["device"]}
    problems = [
        line
        for line in lines
        if "Error:" in line
        or "ssh:" in line
        or "denied" in line
        or "verification failed" in line
    ]
    raise ValueError("GPU check failed. " + " ".join((problems or lines)[:2])[:330])


def receive(proc, file, indices, out, suffix, remote, events):
    payload = {
        "size": file.stat().st_size,
        "sha256": sha(file),
        "frames": indices,
        "suffix": suffix,
        "device": remote.device,
        "seconds": remote.minutes * 60,
    }
    proc.stdin.write(json.dumps(payload).encode() + b"\n")
    with file.open("rb") as src:
        shutil.copyfileobj(src, proc.stdin, 1024**2)
    proc.stdin.flush()

    def record():
        line = proc.stdout.readline(4096)
        if not line.endswith(b"\n"):
            raise ValueError(
                "Worker interrupted. Check the Blender log and resume verified frames."
            )
        return json.loads(line)

    if record().get("device") != remote.device:
        raise ValueError("Unexpected GPU identity")
    for expected in indices:
        item = record()
        n = item["size"]
        if (
            item["frame"] != expected
            or type(n) is not int
            or not 0 < n <= 256 * 1024**2
        ):
            raise ValueError("Invalid GPU frame header")
        target = out / f"{expected}.{suffix}"
        tmp = target.with_suffix(".part")
        try:
            with tmp.open("wb") as f:
                while n:
                    block = proc.stdout.read(min(1024**2, n))
                    if not block:
                        raise ValueError("Truncated GPU frame")
                    f.write(block)
                    n -= len(block)
            if sha(tmp) != item["sha256"]:
                raise ValueError("GPU frame checksum mismatch")
            tmp.replace(target)
        finally:
            tmp.unlink(missing_ok=True)
        events.put(expected)
    if record().get("finished") is not True or proc.wait(timeout=15):
        raise ValueError("Worker failed to finalize")


def render(remote, indices, out, suffix, cancel, limit):
    events = Queue()
    with (
        (out.parent / "blender.log").open("ab") as log,
        subprocess.Popen(
            command(remote.host),
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=log,
        ) as proc,
    ):

        def exchange():
            try:
                receive(
                    proc,
                    out.parent / "scene.blend",
                    indices,
                    out,
                    suffix,
                    remote,
                    events,
                )
            except Exception as exc:  # noqa: BLE001  # isolate transport errors from the queue
                events.put(exc)
            else:
                events.put(None)

        thread = Thread(target=exchange, daemon=True)
        thread.start()
        try:
            while True:
                cancel()
                if time.monotonic() >= limit:
                    raise ValueError(
                        "GPU time limit reached. Stop the instance at your provider to end billing."
                    )
                try:
                    item = events.get(timeout=0.2)
                except Empty:
                    continue
                if item is None:
                    return
                if isinstance(item, Exception):
                    raise RuntimeError(f"GPU transfer stopped. {item}") from item  # noqa: TRY004
                yield item
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait()
            thread.join(timeout=5)
