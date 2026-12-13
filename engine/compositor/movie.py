import json
import os
import subprocess
import time
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory

from engine.audio.mix import mix
from engine.core.config import run
from engine.core.models import Render
from engine.renderer.frames import frames
from engine.scene_compiler.plan import compile_plan, subtitle_text


def render(
    request: Render,
    dest: Path,
    report=lambda *a: None,
    cancel=lambda: None,
    on_frame=None,
):
    segments, files = compile_plan(request)
    total = sum(x.stop - x.start for x in segments)
    p = request.project
    done = cached = 0
    paths = []
    started = time.monotonic()

    def stage(name):
        report(
            round(90 * done / total, 1),
            f"{name} · Scene {number}/{len(segments)} · {seg.scene.title} · {done} / {total} frames",
        )

    def advance(hit, path):
        nonlocal done, cached
        done += 1
        cached += int(hit)
        if done % max(1, total // 500) == 0 or done == total or done == 1:
            if on_frame:
                on_frame(path)
            measured = done - cached
            eta = (
                (time.monotonic() - started) * (total - done) / measured
                if measured
                else None
            )
            report(
                round(90 * done / total, 1),
                f"Rendering frames · Scene {number}/{len(segments)} · Frame {int(path.stem) + 1}/{seg.length} · {done} / {total} frames · {cached} reused"
                + (f" · ETA {eta:.0f}s" if eta is not None else ""),
            )

    for number, seg in enumerate(segments, 1):
        if seg.scene.cinematic:
            stage("Checking frame cache")
        # Legacy render callbacks are frame boundaries used to pause and resume.
        paths.extend(
            frames(
                seg, p, files, advance, cancel, stage if seg.scene.cinematic else None
            )
        )
    report(91, "Mixing sound")
    dest.parent.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir=dest.parent) as directory:
        temp = Path(directory)
        audio = mix(segments, p, files, temp, cancel)
        report(94, f"Composing video · Encoding H.264 · {total} frames")
        encoding = time.monotonic()
        movie = temp / "encode.mp4"
        fps = p.settings.fps
        log = temp / "ffmpeg.log"
        with log.open("wb") as err:
            args = [
                "ffmpeg",
                "-y",
                "-loglevel",
                "error",
                "-f",
                "image2pipe",
                "-framerate",
                str(fps),
                "-vcodec",
                "mjpeg",
                "-i",
                "-",
                "-i",
                str(audio),
                "-c:v",
                "libx264",
                "-threads",
                "2",
                "-preset",
                "veryfast",
                "-pix_fmt",
                "yuv420p",
                "-crf",
                "17",
                "-c:a",
                "aac",
                "-b:a",
                "192k",
                "-movflags",
                "+faststart",
                str(movie),
            ]
            with subprocess.Popen(args, stdin=subprocess.PIPE, stderr=err) as proc:
                try:
                    for path in paths:
                        cancel()
                        proc.stdin.write(path.read_bytes())
                    proc.stdin.close()
                    if proc.wait():
                        raise RuntimeError(log.read_text()[-1200:])
                except BaseException:
                    if proc.poll() is None:
                        proc.kill()
                    raise
        report(
            99,
            f"Validating output · Checking streams · encoding {time.monotonic() - encoding:.2f}s",
        )
        streams = json.loads(
            run(["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(movie)])
        )["streams"]
        video = next(s for s in streams if s["codec_type"] == "video")
        audio_stream = next(s for s in streams if s["codec_type"] == "audio")
        if (
            (video["width"], video["height"]) != p.settings.size
            or Fraction(video["avg_frame_rate"]) != fps
            or int(video["nb_frames"]) != total
            or abs(float(video["duration"]) - total / fps) > 0.5 / fps
            or abs(float(audio_stream["duration"]) - total / fps) > 0.1
        ):
            raise RuntimeError("Output stream validation failed")
        cancel()
        dest.with_suffix(".srt").write_text(
            subtitle_text(segments, fps), encoding="utf8"
        )
        os.replace(movie, dest)
    report(
        100,
        f"Completed · {total} frames · {cached} reused · {time.monotonic() - started:.1f}s elapsed",
    )
    return cached
