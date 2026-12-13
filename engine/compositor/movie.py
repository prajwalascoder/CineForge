import json
import os
import subprocess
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

    def advance(hit, path):
        nonlocal done, cached
        done += 1
        cached += int(hit)
        if done % max(1, total // 300) == 0 or done == total:
            if on_frame:
                on_frame(path)
            report(
                round(90 * done / total, 1),
                f"{done} / {total} frames · {cached} reused",
            )

    for seg in segments:
        paths.extend(frames(seg, p, files, advance, cancel))
    report(91, "Mixing sound")
    dest.parent.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir=dest.parent) as directory:
        temp = Path(directory)
        audio = mix(segments, p, files, temp, cancel)
        report(94, "Encoding H.264")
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
        report(99, "Checking streams")
        streams = json.loads(
            run(["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(movie)])
        )["streams"]
        video = next(s for s in streams if s["codec_type"] == "video")
        audio_stream = next(s for s in streams if s["codec_type"] == "audio")
        if (
            (video["width"], video["height"]) != p.settings.size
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
    report(100, f"{total} frames · {cached} reused")
    return cached
