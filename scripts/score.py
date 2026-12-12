"""Synthesize an original 40-second ambient score in five eight-second phrases."""

import subprocess

import numpy as np

rate = 44100
t = np.arange(rate * 8) / rate
out = []
for root, third, fifth in [
    (146.83, 174.61, 220),
    (116.54, 146.83, 174.61),
    (130.81, 164.81, 196),
    (110, 130.81, 164.81),
    (146.83, 174.61, 220),
]:
    part = np.zeros_like(t)
    for f in [root / 2, root, third, fifth, 2 * fifth]:
        for offset in [-0.16, 0.16]:
            part += np.sin(2 * np.pi * (f + offset) * t) * np.sin(t * np.pi / 8) ** 0.7
    for beat in range(16):
        x = np.maximum(0, t - beat / 2)
        note = [root, third, fifth, root * 2, fifth, third, root * 2, fifth][beat % 8]
        part += (
            np.sin(2 * np.pi * note * 2 * x)
            * (1 - np.exp(-60 * x))
            * np.exp(-5 * x)
            * 1.4
        )
        if beat % 4 == 0:
            part += (
                np.sin(2 * np.pi * (48 * x + 1 - np.exp(-50 * x))) * np.exp(-6 * x) * 2
            )
    out.append(part * np.clip((8 - t) * 10, 0, 1))
s = np.concatenate(out)
subprocess.run(
    [
        "ffmpeg",
        "-y",
        "-loglevel",
        "error",
        "-f",
        "f32le",
        "-ar",
        str(rate),
        "-i",
        "-",
        "-b:a",
        "112k",
        "assets/builtin/horizon.mp3",
    ],
    input=(s / np.max(abs(s)) * 0.84).astype("<f4").tobytes(),
    check=True,
)
