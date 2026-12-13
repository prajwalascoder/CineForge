"""Resolution independent editorial marks. All times are local to one shot."""

import math
from functools import lru_cache

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

from engine.core.config import ROOT

# accent, ink, cool fill, saturation
PALETTES = {
    "Investigative": ("#ffad62", "#0b1821", "#14394a", 0.89),
    "Geographical": ("#8deadd", "#082127", "#0a313d", 0.87),
    "Engineering": ("#6ae0e3", "#041824", "#0a1c30", 0.89),
    "Aviation": ("#ffbd65", "#101e32", "#19314a", 0.94),
}


def ease(t):
    x = max(0, min(1, t))
    return x * x * (3 - 2 * x)


@lru_cache(maxsize=128)
def face(size, bold):
    return ImageFont.truetype(
        str(ROOT / "assets" / ("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf")),
        max(7, round(size)),
    )


def masked_photo(image, mask, size, u):
    """Two depth planes with a user-supplied white foreground mask."""
    w, h = size
    source = ImageOps.fit(
        image, (round(w * 1.14), round(h * 1.14)), method=Image.Resampling.LANCZOS
    )
    mask = ImageOps.fit(mask.convert("L"), source.size)

    def plane(im, parallax):
        x = round((source.width - w) / 2 + (ease(u) - 0.5) * parallax * w)
        y = round((source.height - h) / 2)
        return im.crop((x, y, x + w, y + h))

    bg = plane(source.filter(ImageFilter.GaussianBlur(w * 0.005)), 0.028)
    return Image.composite(plane(source, 0.062), bg, plane(mask, 0.062))


def card(size, style):
    _accent, ink, fill, _ = PALETTES[style]
    im = ImageOps.colorize(Image.linear_gradient("L").resize(size), fill, ink)
    d = ImageDraw.Draw(im, "RGBA")
    for x in range(0, size[0], max(1, size[0] // 25)):
        d.line((x, 0, x, size[1]), fill=(172, 204, 217, 12))
    return im


def paint(im, scene, style, t, coords):
    direction = scene.direction
    accent, ink, fill, saturation = PALETTES[style]
    if scene.cinematic:
        if im.width <= 640 and scene.template != "character":
            im = Image.blend(im, im.filter(ImageFilter.MedianFilter(3)), 0.67)
        im = ImageEnhance.Color(im).enhance(saturation)
        im = Image.blend(im, Image.new("RGB", im.size, fill), 0.048)
    mult = 2 if im.width <= 1280 else 1
    w, h = (v * mult for v in im.size)
    scale = min(w / 640, h / 360) if w >= h else w / 416
    overlay = Image.new("RGBA", (w, h))
    d = ImageDraw.Draw(overlay)
    occupied = []
    white = "#f7fcfc"

    def xy(pair):
        return pair[0] * w, pair[1] * h

    def locate(target):
        if target not in coords:
            raise ValueError(f"Projection target {target} missing from {scene.title}")
        p = coords[target]
        return xy(p) if p and all(0 <= v <= 1 for v in p) else None

    def color(c, a=1):
        return c + f"{round(255 * min(1, max(0, alpha * a))):02x}"

    def line(points, c=white, width=1, opacity=1):
        d.line(
            points,
            fill=color(c, opacity),
            width=max(1, round(width * scale)),
            joint="curve",
        )

    def write(x, y, txt, size, bold=True, c=white):
        d.text((x, y), txt, font=face(size * scale, bold), fill=color(c), anchor="lt")

    def reserve(x, y, width, height):
        if width > w * 0.934:
            raise ValueError(
                f"Shorten graphic text in {scene.title} to fit the safe area"
            )
        x = max(w * 0.033, min(w * 0.967 - width, x))
        for shift in (0, -1, 1, -2, 2, -3, 3, -4, 4):
            top = max(
                h * 0.092, min(h * 0.94 - height, y + shift * (height + 6 * scale))
            )
            if all(
                x + width <= l or x >= r or top + height <= a or top >= b
                for l, a, r, b in occupied
            ):
                occupied.append((x, top, x + width, top + height))
                return x, top
        raise ValueError(f"Too many simultaneous labels in {scene.title}")

    for g in direction.graphics:
        if not g.start <= t < g.end:
            continue
        elapsed = t - g.start
        alpha = ease(elapsed / 0.29) * ease((g.end - t) / 0.32)
        reveal = ease(elapsed / min(0.83, (g.end - g.start) * 0.52))
        u = ease(elapsed / (g.end - g.start))
        x, y = xy(g.position)
        point = locate(g.target) if g.target else None
        if g.target and not point:
            continue
        txt = g.text
        if g.kind == "counter":
            txt += f" {g.values[0] + u * (g.values[1] - g.values[0]):.0f}"
        if g.kind in ("title", "counter"):
            size = min(
                27, 0.81 * w / max(1, face(27 * scale, True).getlength(txt)) * 27
            )
            width = (
                max(
                    face(size * scale, True).getlength(txt),
                    face(10 * scale, True).getlength(g.detail.upper()),
                )
                + 22 * scale
            )
            x, y = reserve(x, y, width, 58 * scale)
            y += (1 - reveal) * 7 * scale
            for j in range(30):
                d.rectangle(
                    (
                        x + width * j / 30,
                        y,
                        x + width * (j + 1) / 30 + 1,
                        y + 56 * scale,
                    ),
                    fill=color(ink, 0.89 - 0.67 * (j / 30) ** 3),
                )
            line([(x, y), (x, y + 56 * scale * reveal)], accent, 2.4)
            write(x + 10 * scale, y + 8 * scale, g.detail.upper(), 10, True, accent)
            write(x + 10 * scale, y + 23 * scale, txt, size)
            continue
        if g.kind == "timeline":
            if (
                face(11 * scale, True).getlength(txt)
                + face(12 * scale, True).getlength(g.detail)
                > w * 0.84
            ):
                raise ValueError("Shorten timeline labels to avoid overlap")
            x, top = reserve(x, y - 24 * scale, w * 0.86, 30 * scale)
            y = top + 24 * scale
            end = x + w * 0.86
            line([(x, y), (end, y)], white, 0.7, 0.56)
            j = x + (end - x) * u
            line([(x, y), (j, y)], accent, 2)
            for i in range(6):
                a = x + (end - x) * i / 5
                line([(a, y - 3 * scale), (a, y + 3 * scale)], white)
            write(x, y - 21 * scale, txt, 11)
            write(
                end - face(12 * scale, True).getlength(g.detail),
                y - 23 * scale,
                g.detail,
                12,
                True,
                accent,
            )
            continue
        if g.kind == "compare":
            x, top = reserve(x, y - 23 * scale, 0.85 * w, 76 * scale)
            y = top + 23 * scale
            for i, v in enumerate(g.values):
                if (
                    face(12 * scale, True).getlength(f"{[txt, g.detail][i]}   {v:g}")
                    > w * 0.85
                ):
                    raise ValueError("Shorten comparison labels to fit the safe area")
                yy = y + i * 43 * scale
                end = x + 0.58 * w * abs(v) / max(1, *map(abs, g.values)) * reveal
                line([(x, yy), (end, yy)], accent if i == 0 else white, 9)
                write(x, yy - 23 * scale, f"{[txt, g.detail][i]}   {v:g}", 12)
            continue
        if g.kind in ("document", "region", "route"):
            points = [xy(p) for p in g.points]
            if g.kind == "document":
                (a, b), (c, e) = points[:2]
                box = (min(a, c), min(b, e), min(a, c) + abs(c - a) * reveal, max(b, e))
                d.rectangle(
                    box,
                    fill=color(accent, 0.34),
                    outline=color(accent),
                    width=max(1, int(scale)),
                )
            elif g.kind == "region":
                d.polygon(points, fill=color(accent, 0.24), outline=color(accent))
            else:
                q = (len(points) - 1) * u
                i = min(int(q), len(points) - 2)
                tip = tuple(
                    a + (b - a) * (q - i) for a, b in zip(points[i], points[i + 1])
                )
                line(points[: i + 1] + [tip], accent, 2.3)
                d.ellipse(
                    (
                        tip[0] - 4 * scale,
                        tip[1] - 4 * scale,
                        tip[0] + 4 * scale,
                        tip[1] + 4 * scale,
                    ),
                    fill=color(white),
                )
        if g.kind == "measure":
            second = locate(g.to)
            if second is None:
                continue
            for a, b in (point, second):
                line([(a, b), (x, b)], accent, 0.85, 0.85)
                line([(x - 5 * scale, b), (x + 5 * scale, b)], accent, 1.8)
            line(
                [(x, point[1]), (x, point[1] + reveal * (second[1] - point[1]))],
                accent,
                1.2,
            )
            x += 7 * scale
            y = (point[1] + second[1]) / 2 - 12 * scale
        if g.kind == "arrow":
            second = locate(g.to)
            if second is None:
                continue
            a, b = point
            tip = (a + reveal * (second[0] - a), b + reveal * (second[1] - b))
            line([point, tip], accent, 2)
            angle = math.atan2(b - tip[1], a - tip[0])
            for side in (-0.43, 0.43):
                line(
                    [
                        tip,
                        (
                            tip[0] + 9 * scale * math.cos(angle + side),
                            tip[1] + 9 * scale * math.sin(angle + side),
                        ),
                    ],
                    accent,
                    2,
                )
        font_size = min(
            12, 0.78 * w / max(1, face(12 * scale, True).getlength(txt)) * 12
        )
        width = (
            max(
                face(font_size * scale, True).getlength(txt),
                face(9 * scale, False).getlength(g.detail),
            )
            + 20 * scale
        )
        height = (36 if g.detail else 24) * scale
        x, y = reserve(x, y, width, height)
        if point and g.kind in ("label", "highlight"):
            px, py = point
            radius = (16 + 5 * (1 - reveal) if g.kind == "highlight" else 4) * scale
            d.ellipse(
                (px - radius, py - radius, px + radius, py + radius),
                fill=color(accent, 0.18),
                outline=color(accent),
                width=max(1, int(1.6 * scale)),
            )
            ax = x + width if x + width / 2 < px else x
            ay = y + height / 2
            line([point, (px + (ax - px) * reveal, py + (ay - py) * reveal)], white, 1)
        d.rounded_rectangle(
            (x, y, x + width, y + height), radius=2 * scale, fill=color(ink, 0.94)
        )
        line([(x, y), (x + width * reveal, y)], accent, 1.4)
        write(x + 10 * scale, y + 7 * scale, txt, font_size)
        if g.detail:
            write(x + 10 * scale, y + 22 * scale, g.detail, 9, False, accent)
    if mult > 1:
        overlay = overlay.resize(im.size, Image.Resampling.LANCZOS)
    return Image.alpha_composite(im.convert("RGBA"), overlay).convert("RGB")
