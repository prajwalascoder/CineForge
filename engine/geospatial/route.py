import json
from functools import lru_cache
from itertools import pairwise

from PIL import Image, ImageDraw, ImageFont
from pyproj import Geod, Transformer
from shapely.geometry import shape

from engine.core.config import ROOT


@lru_cache(maxsize=2)
def base_map(path, theme, source, size, modified):
    w, h = size
    bg, land, grid, line = {
        "Midnight": ("#0e1825", "#283d4c", "#243242", "#57efc8"),
        "Blueprint": ("#0b3263", "#155295", "#204773", "#fef9a6"),
        "Paper": ("#e0d8c2", "#c7bc9e", "#cfc7b1", "#994f2f"),
    }[theme]
    image = Image.new("RGB", size, bg)
    d = ImageDraw.Draw(image)
    step = max(w, h) // 16
    for x in range(0, w, step):
        d.line((x, 0, x, h), grid)
    for y in range(0, h, step):
        d.line((0, y, w, y), grid)
    geo = Geod(ellps="WGS84")
    pts = [path[0]]
    for a, b in pairwise(path):
        pts.extend(geo.npts(*a, *b, 32) + [b])
    lon, lat = pts[len(pts) // 2]
    transform = Transformer.from_crs(
        "EPSG:4326",
        f"+proj=aeqd +lon_0={lon} +lat_0={lat} +datum=WGS84",
        always_xy=True,
    )
    xy = [transform.transform(*p) for p in pts]
    xs, ys = zip(*xy)
    scale = min(w / (max(xs) - min(xs) + 1), h / (max(ys) - min(ys) + 1)) * 0.72

    cx = (max(xs) + min(xs)) / 2
    cy = (max(ys) + min(ys)) / 2

    def point(x, y):
        return (
            w / 2 + (x - cx) * scale,
            h / 2 - (y - cy) * scale,
        )

    if source:
        for f in json.loads(source.read_text(encoding="utf-8"))["features"]:
            if not f["geometry"]:
                continue
            geom = shape(f["geometry"])
            for g in getattr(geom, "geoms", [geom]):
                if g.geom_type == "Polygon":
                    d.polygon(
                        [
                            point(*transform.transform(x, y))
                            for x, y, *_ in g.exterior.coords
                        ],
                        land,
                        grid,
                    )
    points = [point(*p) for p in xy]
    d.line(points, "#748591", max(1, w // 620))
    distance = geo.line_length(*zip(*path)) / 1000
    d.text(
        (w * 0.06, h * 0.075),
        f"{distance:,.1f} km   /   WGS 84",
        font=ImageFont.truetype(ROOT / "assets/DejaVuSans.ttf", max(12, w // 42)),
        fill=line,
    )
    return image, points, line


def layer(scene, source, size):
    return base_map(
        tuple(scene.route),
        scene.theme,
        source,
        size,
        source.stat().st_mtime_ns if source else 0,
    )


def route_frame(scene, source, size, u):
    base, points, line = layer(scene, source, size)
    w = size[0]
    image = base.copy()
    d = ImageDraw.Draw(image)
    n = u * (len(points) - 1)
    a, b = points[int(n)], points[min(len(points) - 1, int(n) + 1)]
    tip = tuple(x + (y - x) * (n - int(n)) for x, y in zip(a, b))
    d.line(points[: int(n) + 1] + [tip], line, max(2, w // 260))
    for x, y in [points[0], points[-1], tip]:
        r = max(4, w // 105)
        d.ellipse((x - r, y - r, x + r, y + r), line)
    return image
