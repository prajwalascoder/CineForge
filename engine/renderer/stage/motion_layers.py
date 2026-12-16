"""Shared frame rounding and overlap policy for the compiler and headless stage."""

from typing import NamedTuple


class Window(NamedTuple):
    index: int
    first: int
    last: int  # inclusive
    fade: int
    upper: bool

    @property
    def count(self):
        return self.last - self.first + 1


def schedule(layers, length, fps):
    """Base index -1, then full-body strips, then masked overlays in NLA order."""
    full = [Window(-1, 0, length - 1, 0, False)]
    upper = []
    if len(layers) > 8 or length < 2:
        raise ValueError("Use up to eight motion layers on a multi-frame shot.")
    for i, layer in sorted(enumerate(layers), key=lambda item: item[1]["at"]):
        at = int(layer["at"] * fps + 0.5)
        seconds = layer.get("fade", 0.15)
        fade = max(1, int(seconds * fps + 0.5)) if seconds else 0
        if layer.get("body") == "upper":
            stop = int((layer["at"] + layer["duration"]) * fps + 0.5)
            last = min(length - 1, stop) if fade else stop - 1
            if at < 0 or stop > length or last - at < max(1, 2 * fade):
                raise ValueError(
                    "Fit the upper-body motion and both fades inside the shot."
                )
            if upper and at <= upper[-1].last:
                raise ValueError("Separate the upper-body motion windows.")
            upper.append(Window(i, at, last, fade, True))
        else:
            previous = full[-1]
            if at <= previous.first or at < previous.first + previous.fade:
                raise ValueError("Separate the full-body crossfades.")
            if at + max(1, fade) >= length:
                raise ValueError("Fit the full-body crossfade inside the shot.")
            full[-1] = previous._replace(last=at + fade)
            full.append(Window(i, at, length - 1, fade, False))
    return full + upper
