"""Prepare a depth-safe apron and the mapped stand context for the lower shot."""

import gzip
import json
from pathlib import Path
from shapely import (
    Polygon,
    LineString,
    constrained_delaunay_triangles,
    get_parts,
    unary_union,
)


def paved(airport):
    layers = {"apron": [], "taxi": [], "shoulder": [], "paint": []}
    for g in airport.values():
        p = g["points"]
        if g["kind"] == "apron" and len(p) > 2:
            layers["apron"].append(Polygon(p).buffer(0))
        if g["kind"] != "taxiway":
            continue
        if p[0] == p[-1]:
            layers["taxi"].append(Polygon(p).buffer(0))
        else:
            path = LineString(p)
            layers["taxi"].append(path.buffer((g.get("width") or 26) / 2, quad_segs=6))
            layers["shoulder"].append(path.buffer(21.5, quad_segs=6))
            layers["paint"].append(path.buffer(0.22, quad_segs=4))
    return {
        k: [
            list(t.exterior.coords)[:3]
            for t in get_parts(
                constrained_delaunay_triangles(
                    unary_union(v, grid_size=0.04).simplify(0.08)
                )
            )
        ]
        for k, v in layers.items()
    }


def prepare(survey, site, output):
    with gzip.open(survey, "rt") as f:
        data = json.load(f)
    source = json.loads(Path(site).read_text())
    data["near"] = {k: source[k] for k in ("stand", "neighbors", "profile")}
    data["paved"] = paved(data["airport"])
    with gzip.open(output, "wt", compresslevel=3) as f:
        json.dump(data, f, separators=(",", ":"))


if __name__ == "__main__":
    import sys

    prepare(*sys.argv[1:])
