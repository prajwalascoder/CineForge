import wave

from engine.core.config import run


def mix(segments, p, files, temp, cancel):
    base = ["ffmpeg", "-loglevel", "error", "-y"]
    fps = p.settings.fps
    track = p.timeline
    voice = temp / "voice.wav"
    with wave.open(str(voice), "wb") as wav:
        wav.setparams((1, 2, 48000, 0, "NONE", "not compressed"))
        for seg in segments:
            cancel()
            n = (seg.stop - seg.start) * 48000 // fps
            pcm = b""
            if seg.scene.voice and track.voice_gain:
                offset = seg.scene.trim + seg.start / fps
                filters = []
                if track.denoise:
                    filters.append("afftdn")
                filters.append("acompressor=threshold=0.15:ratio=2")
                if track.normalize:
                    filters.append("loudnorm=I=-17:TP=-2:LRA=9")
                filters.extend(
                    [
                        f"volume={track.voice_gain}",
                        f"afade=t=out:st={max(0, n / 48000 - 0.08)}:d=0.08",
                    ]
                )
                pcm = run(
                    base
                    + [
                        "-ss",
                        str(offset),
                        "-t",
                        str(n / 48000),
                        "-i",
                        str(files[seg.scene.voice][1]),
                        "-af",
                        ",".join(filters),
                        "-f",
                        "s16le",
                        "-ac",
                        "1",
                        "-ar",
                        "48000",
                        "-",
                    ]
                )
            wav.writeframes(pcm[: n * 2].ljust(n * 2, b"\0"))
    if not track.music or not track.music_gain:
        return voice
    duration = sum(x.stop - x.start for x in segments) / fps
    offset = ((segments[0].offset + segments[0].start) / fps) % files[track.music][
        0
    ].duration
    mix = temp / "audio.wav"
    graph = f"[1:a]volume={track.music_gain},afade=t=in:d=0.25,afade=t=out:st={max(0, duration - 0.5)}:d=0.5[bed];"
    if track.duck:
        graph += "[0:a]asplit=2[vo][key];[bed][key]sidechaincompress=threshold=0.025:ratio=5:attack=20:release=500[ducked];[vo][ducked]"
    else:
        graph += "[0:a][bed]"
    graph += "amix=duration=first:normalize=0,alimiter=limit=0.95[out]"
    run(
        base
        + [
            "-i",
            str(voice),
            "-stream_loop",
            "-1",
            "-ss",
            str(offset),
            "-i",
            str(files[track.music][1]),
            "-filter_complex",
            graph,
            "-map",
            "[out]",
            "-ar",
            "48000",
            "-t",
            str(duration),
            str(mix),
        ]
    )
    return mix
