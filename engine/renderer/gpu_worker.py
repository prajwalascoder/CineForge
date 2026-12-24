"""Fixed Python 3 worker sent over SSH. No CineForge installation on the rental."""

import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from threading import Thread, Timer

# Blender's embedded Python handles all scene operations. Only JSON and packed
# Blender data arrive from a job, never a user-supplied script or shell argument.
CYCLES = r"""
import bpy, json, os, sys
from pathlib import Path

if bpy.app.version[:2] != (4, 5):
    raise RuntimeError("Install Blender 4.5 LTS on the worker")
prefs = bpy.context.preferences.addons["cycles"].preferences
for backend in ("OPTIX", "CUDA"):
    try:
        prefs.compute_device_type = backend
        prefs.refresh_devices()
        cards = [d for d in prefs.devices if d.type == backend]
        if not cards:
            continue
        for d in prefs.devices:
            d.use = d.type == backend
        break
    except TypeError:
        continue
else:
    raise RuntimeError("No NVIDIA OptiX or CUDA device visible to Cycles")

device = bpy.app.version_string + " / " + backend + " / " + ", ".join(d.name for d in cards)
print("CF_DEVICE " + json.dumps(device), flush=True)
job = json.loads(Path("task.json").read_text())
if job["frames"]:
    if device != job["device"]:
        raise RuntimeError("GPU or Blender changed after connection check")
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "GPU"
    scene.render.threads_mode = "AUTO"
    scene.render.use_file_extension = True
    scene.render.use_persistent_data = True
    for f in job["frames"]:
        scene.frame_set(f)
        scene.render.filepath = str(Path.cwd() / ("frame." + job["suffix"]))
        bpy.ops.render.render(write_still=True)
        print("CF_FRAME " + str(f), flush=True)
"""


def send(row):
    print(json.dumps(row), flush=True)


def main():
    packet = sys.stdin.buffer
    job = json.loads(packet.readline(2_000_000))
    with tempfile.TemporaryDirectory(prefix="cineforge-") as work:
        os.chdir(work)
        os.environ["PWD"] = work
        Path("task.json").write_text(json.dumps(job))
        cmd = ["blender", "-b", "--factory-startup", "--disable-autoexec"]
        if job["frames"]:
            remaining = job["size"]
            digest = hashlib.sha256()
            with Path("shot.blend").open("wb") as target:
                while remaining:
                    data = packet.read(min(remaining, 1024**2))
                    if not data:
                        raise EOFError("Incomplete upload")
                    target.write(data)
                    digest.update(data)
                    remaining -= len(data)
            if digest.hexdigest() != job["sha256"]:
                raise ValueError("Upload checksum mismatch")
            cmd.append(str(Path(work) / "shot.blend"))
        cmd.extend(["--python-exit-code", "1", "--python-expr", CYCLES])
        with subprocess.Popen(
            cmd,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            errors="replace",
        ) as process:

            def stop():
                if process.poll() is None:
                    process.kill()

            def disconnect():
                # Keep stdin open at the client until the worker exits. EOF
                # signals cancellation, including a terminated SSH connection.
                os.read(0, 1)
                stop()

            timer = Timer(job["seconds"], stop)
            timer.start()
            Thread(target=disconnect, daemon=True).start()
            try:
                for line in process.stdout:
                    if line.startswith("CF_DEVICE "):
                        send({"device": json.loads(line[10:])})
                    elif line.startswith("CF_FRAME "):
                        frame = Path("frame." + job["suffix"])
                        data = frame.read_bytes()
                        frame.unlink()
                        send(
                            {
                                "frame": int(line[9:]),
                                "size": len(data),
                                "sha256": hashlib.sha256(data).hexdigest(),
                            }
                        )
                        sys.stdout.buffer.write(data)
                        sys.stdout.buffer.flush()
                    else:
                        print(line.rstrip(), file=sys.stderr)
                if process.wait():
                    raise RuntimeError(
                        "Blender failed, was interrupted, or reached its time limit"
                    )
                send({"finished": True})
            finally:
                timer.cancel()
                stop()


if __name__ == "__main__":
    main()
