"""Offline OSM district cache for the long view from OMDB. Requires osmium 4.4."""

import gzip
import json
from pathlib import Path
import sys

import osmium

from engine.geospatial.site import height, projection, sha

DIGEST = "2e21bb3e1be11599f70905c5483436c02c755fab71c3ba55cc11b5c29b2505d5"
URL = "https://download.geofabrik.de/asia/gcc-states/gcc-states-261219.osm.pbf"


def compile_ways(source, output):
    if sha(source) != DIGEST:
        raise ValueError(f"Expected the reviewed GCC snapshot from {URL}")
    cfg = json.loads(Path("templates/locations/omdb.json").read_text())
    xy = projection(cfg["origin"], cfg["axis_deg"])
    ways = (
        osmium.FileProcessor(str(source))
        .with_locations()
        .with_filter(osmium.filter.EntityFilter(osmium.osm.WAY))
    )
    with gzip.open(output, "wt", compresslevel=3) as stream:
        print(
            json.dumps(
                dict(
                    attribution="© OpenStreetMap contributors, ODbL 1.0",
                    url=URL,
                    sha256=DIGEST,
                )
            ),
            file=stream,
        )
        for w in ways:
            if len(w.nodes) < 2:
                continue
            n = w.nodes[0]
            if not n.location.valid() or not (
                55.135 < n.lon < 55.47 and 25.08 < n.lat < 25.34
            ):
                continue
            t = dict(w.tags)
            kind = t.get("natural") or t.get("landuse") or t.get("leisure")
            value = None
            if "building" in t:
                kind = "building"
                value = height(t)[0]
            elif "highway" in t:
                if t.get("tunnel") == "yes":
                    continue
                kind = t["highway"]
                value = t.get("lanes")
            elif t.get("amenity") == "parking":
                kind = "parking"
            elif t.get("waterway") == "riverbank":
                kind = "water"
            if (
                kind
                not in (
                    "building coastline water parking grass park garden sports_centre pitch "
                    "forest wood cemetery sand industrial commercial residential farmland scrub "
                    "motorway trunk primary secondary tertiary unclassified service living_street "
                    "motorway_link trunk_link primary_link secondary_link tertiary_link"
                ).split()
            ):
                continue
            pts = [xy(p.lon, p.lat) for p in w.nodes if p.location.valid()]
            if len(pts) > 1:
                print(
                    json.dumps([w.id, kind, value, pts], separators=(",", ":")),
                    file=stream,
                )


if __name__ == "__main__":
    compile_ways(Path(sys.argv[1]), Path(sys.argv[2]))
