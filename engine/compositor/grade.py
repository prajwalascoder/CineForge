"""Small, bounded display-referred trim after AgX, before typography."""

import numpy as np
from PIL import Image, ImageFilter

PALETTE = {
    "neutral": (1, 1, 1, 1),
    "aviation": (1.025, 1, 0.995, 0.91),
    "investigative": (0.99, 1, 1.017, 0.79),
    "geopolitical": (0.97, 1.01, 1.03, 0.86),
    "historical": (1.05, 1, 0.94, 0.67),
    "engineering": (0.975, 1, 1.03, 0.88),
}


def grade(image, cfg, index):
    a = np.asarray(image, dtype=np.float32) / 255
    r, g, b, s = PALETTE[cfg.theme]
    y = a @ np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)
    # Protect near neutrals and the brightest highlights.
    sat = 1 + (s * cfg.saturation - 1) * np.minimum(1, np.ptp(a, axis=2) * 8)
    a = y[:, :, None] + (a - y[:, :, None]) * sat[:, :, None]
    a *= np.array((r, g, b), dtype=np.float32)
    a += cfg.shadows * ((1 - y) ** 3)[:, :, None]
    a += (cfg.contrast - 1) * (a - 0.5) * 4 * a * (1 - a)
    w, h = image.size
    if cfg.glow:
        highlights = Image.fromarray(np.uint8(np.maximum(y - 0.76, 0) * 255))
        bloom = (
            np.array(
                highlights.filter(ImageFilter.GaussianBlur(w * 0.011)), dtype=np.float32
            )
            / 255
        )
        a += cfg.glow * bloom[:, :, None]
    if cfg.vignette:
        u, v = np.ogrid[-1 : 1 : h * 1j, -1 : 1 : w * 1j]
        a *= 1 - cfg.vignette * ((u * u + v * v) * 0.5)[:, :, None]
    if cfg.grain:
        a += np.random.default_rng(index).normal(0, cfg.grain / 255, (h, w, 1))
    a = np.where(
        a > 0.91, 0.91 + 0.09 * (1 - np.exp(-np.maximum(a - 0.91, 0) / 0.09)), a
    )
    return Image.fromarray(np.uint8(np.clip(a * 255 + 0.5, 0, 255)))
