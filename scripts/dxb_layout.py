"""Reduce mapped detail to the DXB aerial camera envelope, in metres."""

import gzip
import json
import math
import sys
from pathlib import Path

from shapely import LineString, Polygon, box, get_parts
from shapely.ops import polygonize
from shapely import unary_union
from engine.geospatial.site import projection

ROAD = dict(
    motorway=17,
    trunk=15,
    primary=12,
    secondary=10,
    tertiary=9,
    unclassified=7,
    residential=7,
    service=5,
    living_street=6,
)
PARK = {
    "grass",
    "garden",
    "park",
    "pitch",
    "forest",
    "wood",
    "farmland",
    "cemetery",
    "scrub",
}


def visible(x, y, margin):
    dx, dy = 4100 - x, 4400 - y
    distance = 0.47 * dx + 0.88 * dy
    return (
        1200 - margin < distance < 20300 + margin
        and abs(0.88 * dx - 0.47 * dy) < 0.65 * distance + margin + 1280
    )


def merge_land(district):
    """Merge coincident OSM land-use layers before triangulating, preserving holes."""
    from shapely import constrained_delaunay_triangles

    layers = {"district", "commercial", "industrial", "water", "park", "parking"}
    groups = {k: [] for k in sorted(layers)}
    keep = []
    for item in district:
        i, k, v, p = item
        if k in layers and len(p) > 3:
            groups[k].append(Polygon(p).buffer(0))
        else:
            keep.append(item)
    for k, polys in groups.items():
        joined = unary_union(polys, grid_size=0.05)
        for tri in get_parts(constrained_delaunay_triangles(joined)):
            keep.append([0, k, 0, list(tri.exterior.coords)])
    return keep


def compact(work):
    site = json.loads((work / "geo.json").read_bytes())
    cfg = site["profile"]
    tower = projection(cfg["origin"], cfg["axis_deg"])(55.3576175, 25.2507036)
    features = site["geometry"]
    airport = {
        k: v
        for k, v in features.items()
        if v["kind"] not in ("building", "road", "parking", "gate", "aerodrome")
    }
    district, coast = [], []
    bounds = box(-14200, -17500, 9900, 3800)
    with gzip.open(work / "city.gz", "rt") as f:
        source = json.loads(next(f))
        for i, k, v, p in map(json.loads, f):
            if k == "coastline":
                coast.append(LineString(p))
                continue
            if not visible(*p[0], 300 if k == "building" else 1450):
                continue
            far = math.dist(p[0], (3900, 4250)) > 8400
            if k == "building":
                if str(i) in airport or len(p) < 4 or p[0] != p[-1]:
                    continue
                area = Polygon(p).area
                if area < (165 if far else 26):
                    continue
                if len(p) > 5:
                    p = list(Polygon(p).simplify(3 if far else 0.85).exterior.coords)
                district.append([i, k, v, p])
            elif (
                k == "residential"
                and p[0] == p[-1]
                and len(p) > 3
                and Polygon(p).area > 9000
            ):
                district.append([i, "district", 0, p])
            elif k in ROAD or k.endswith("_link"):
                if far and k == "service":
                    continue
                width = ROAD.get(k, 7)
                if v and v.isnumeric() and 0 < int(v) < 9:
                    width = int(v) * 3.45 + 1.2
                pts = list(LineString(p).simplify(3 if far else 1).coords)
                district.append([i, "road", round(width, 1), pts])
            elif (
                k in PARK | {"water", "parking", "industrial", "commercial"}
                and len(p) > 3
                and p[0] == p[-1]
            ):
                district.append(
                    [
                        i,
                        "park" if k in PARK else k,
                        0,
                        list(Polygon(p).simplify(1.2).exterior.coords),
                    ]
                )
    # OSM coastline direction has the sea to its right. Test against a known
    # point offshore to disambiguate islands/land. Preserve interior rings.
    sea = list(
        polygonize(
            unary_union([bounds.boundary] + [c.intersection(bounds) for c in coast])
        )
    )
    print(
        "Largest coast polygons:",
        [
            (round(a.area), tuple(round(x) for x in a.bounds))
            for a in sorted(sea, key=lambda a: -a.area)[:6]
        ],
    )
    from shapely import Point, constrained_delaunay_triangles

    for a in sea:
        if a.contains(Point(-13800, 2600)) and a.area < bounds.area * 0.85:
            for triangle in get_parts(constrained_delaunay_triangles(a.simplify(5))):
                district.append([0, "water", 0, list(triangle.exterior.coords)])
    survey = dict(
        district=merge_land(district),
        source=source,
        airport=airport,
        tower=tower,
        light=cfg["light"],
        sun=site["sun"],
        tiles=site["sources"],
    )
    from collections import Counter

    print(Counter(d[1] for d in district), tower)
    print([x[:3] for x in district if x[1] == "building" and (x[2] or 0) > 350])
    with gzip.open(work / "layout.json.gz", "wt") as f:
        json.dump(survey, f, separators=(",", ":"))


if __name__ == "__main__":
    compact(Path(sys.argv[1]))
