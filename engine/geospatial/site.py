"""OSM XML snapshots to local metres. No implicit network operations."""

import hashlib
import json
import math
import re
import xml.etree.ElementTree as ET
from collections import Counter
from datetime import datetime
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.request import Request, urlopen

from pyproj import Transformer
from shapely.geometry import LineString, Point, Polygon

from engine.core.config import ROOT


def profile(name):
    if not re.fullmatch(r"[a-z0-9_-]+", name):
        raise ValueError("Invalid location")
    return json.loads((ROOT / "templates/locations" / f"{name}.json").read_text())


def identify(text):
    """Match named, installed locations without selecting a generic airport."""
    for path in sorted((ROOT / "templates/locations").glob("*.json")):
        cfg = profile(path.stem)
        if any(
            re.search(r"\b" + re.escape(alias) + r"\b", text, re.IGNORECASE)
            for alias in cfg["aliases"]
        ):
            return cfg
    return None


def solar(origin, instant, axis=0):
    """NOAA fractional-year approximation. Azimuth clockwise from true north."""
    d = datetime.fromisoformat(instant)
    if d.utcoffset() is None:
        raise ValueError("Sun requires a UTC offset")
    lon, lat = origin
    h = d.hour + d.minute / 60 + d.second / 3600
    g = (
        math.tau
        / (366 if d.replace(month=12, day=31).timetuple().tm_yday == 366 else 365)
        * (d.timetuple().tm_yday - 1 + (h - 12) / 24)
    )
    c, s = math.cos, math.sin
    eq = 229.18 * (
        0.000075
        + 0.001868 * c(g)
        - 0.032077 * s(g)
        - 0.014615 * c(2 * g)
        - 0.040849 * s(2 * g)
    )
    decl = (
        0.006918
        - 0.399912 * c(g)
        + 0.070257 * s(g)
        - 0.006758 * c(2 * g)
        + 0.000907 * s(2 * g)
        - 0.002697 * c(3 * g)
        + 0.00148 * s(3 * g)
    )
    ha = math.radians(
        (h - d.utcoffset().total_seconds() / 3600) * 15 + eq / 4 + lon - 180
    )
    lat = math.radians(lat)
    e = -c(decl) * s(ha)
    n = c(lat) * s(decl) - s(lat) * c(decl) * c(ha)
    u = s(lat) * s(decl) + c(lat) * c(decl) * c(ha)
    a = math.radians(axis)
    return {
        "azimuth": math.degrees(math.atan2(e, n)) % 360,
        "elevation": math.degrees(math.asin(u)),
        "vector": [e * c(a) + n * s(a), n * c(a) - e * s(a), u],
    }


def projection(origin, axis):
    lon, lat = origin
    proj = Transformer.from_crs(
        "EPSG:4326",
        f"+proj=aeqd +lat_0={lat} +lon_0={lon} +datum=WGS84 +units=m",
        always_xy=True,
    )
    a = math.radians(axis)
    c, s = math.cos(a), math.sin(a)

    def local(lon, lat):
        x, y = proj.transform(lon, lat, errcheck=True)
        return [round(x * c + y * s, 3), round(y * c - x * s, 3)]

    return local


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def acquire(url, dest, allow, expected=None):
    if not dest.exists():
        if not allow:
            raise FileNotFoundError(
                f"Offline cache missing {dest.name}. Use --fetch or supply {url}"
            )
        dest.parent.mkdir(parents=True, exist_ok=True)
        try:
            req = Request(
                url,
                headers={
                    "User-Agent": "CineForge/7.8A (https://github.com/prajwalascoder/CineForge)"
                },
            )
            with NamedTemporaryFile(dir=dest.parent, delete=False) as tmp:
                path = Path(tmp.name)
                with urlopen(req, timeout=60) as src:
                    while data := src.read(1024 * 512):
                        tmp.write(data)
                        if tmp.tell() > 96 * 1024**2:
                            raise ValueError("Split oversized data into smaller tiles")
            if expected and sha(path) != expected:
                raise ValueError("Texture integrity check failed")
            if not expected and ET.parse(path).getroot().tag != "osm":
                raise ValueError("Expected OSM XML")
            path.replace(dest)
        finally:
            if "path" in locals():
                path.unlink(missing_ok=True)
    digest = sha(dest)
    if expected and digest != expected:
        raise ValueError(f"Unexpected texture content {dest}")
    return digest


def height(tags):
    for k, f in [("height", 1), ("building:levels", 3.25)]:
        try:
            v = float(tags.get(k, "").removesuffix("m").strip()) * f
            if 0 < v < 1200:
                return v, k
        except ValueError:
            pass
    return None, "unknown"


def import_osm(paths, origin, axis=0):
    xy = projection(origin, axis)
    coords, features = {}, {}
    for path in paths:
        tree = ET.parse(path)
        if tree.getroot().tag != "osm":
            raise ValueError("Not an OSM extract")
        for elt in tree.findall("node"):
            p = xy(float(elt.get("lon")), float(elt.get("lat")))
            coords[elt.get("id")] = p
            if elt.find('./tag[@k="aeroway"][@v="gate"]') is not None:
                tags = {t.get("k"): t.get("v") for t in elt.findall("tag")}
                features["n" + elt.get("id")] = {
                    "kind": "gate",
                    "ref": tags.get("ref"),
                    "points": [p],
                }
        for way in tree.findall("way"):
            t = {v.get("k"): v.get("v") for v in way.findall("tag")}
            kind = t.get("aeroway") or (
                "building"
                if t.get("building")
                else "road"
                if t.get("highway")
                in (
                    "service",
                    "residential",
                    "motorway",
                    "trunk",
                    "primary",
                    "secondary",
                    "tertiary",
                    "unclassified",
                )
                else "parking"
                if t.get("amenity") == "parking"
                else None
            )
            if not kind:
                continue
            try:
                points = [coords[x.get("ref")] for x in way.findall("nd")]
            except KeyError as err:
                raise ValueError(f"Incomplete OSM way {way.get('id')}") from err
            if len(points) < 2:
                continue
            h, basis = height(t)
            features[way.get("id")] = {
                "kind": kind,
                "points": points,
                "height": h,
                "basis": basis,
                "ref": t.get("ref"),
                "name": t.get("name:en", t.get("name")),
                "road": t.get("highway"),
                "width": t.get("width"),
            }
    return features


def load_site(cfg, folder, fetch=False):
    receipts = {}
    for key, bounds in cfg["tiles"].items():
        url = "https://api.openstreetmap.org/api/0.6/map?bbox=" + ",".join(
            map(str, bounds)
        )
        receipts[key] = {
            "url": url,
            "sha256": acquire(url, folder / key, fetch),
            "licence": "ODbL 1.0",
            "creator": "OpenStreetMap contributors",
        }
    geo = import_osm([folder / key for key in receipts], cfg["origin"], cfg["axis_deg"])

    def select(key):
        return geo[cfg["features"][key]]

    def nearest(kind, ref):
        choices = [v for v in geo.values() if v["kind"] == kind and v.get("ref") == ref]
        if len(choices) != 1:
            raise ValueError(f"Expected one mapped {kind} {ref}")
        return min(choices[0]["points"], key=lambda p: math.hypot(*p))

    gate = Point(nearest("gate", cfg["reference"]["gate"]))
    stand = nearest("parking_position", cfg["assumptions"]["stand"])
    boundary = Polygon(select("concourse")["points"])
    if (
        gate.distance(Point(0, 0)) > 2
        or gate.distance(boundary) > 20
        or gate.distance(Point(stand)) > 55
        or not boundary.is_valid
        or select("concourse")["kind"] != "terminal"
        or select("terminal")["kind"] != "terminal"
        or select("bridge")["kind"] != "jet_bridge"
    ):
        raise ValueError(
            "Gate / concourse / assumed stand mismatch. Review the current survey."
        )
    bridge = select("bridge")["points"]
    if (
        gate.distance(Point(bridge[-1])) > 22
        or math.dist(bridge[0], select("arm")["points"][1]) > 2
    ):
        raise ValueError("Check mapped jetway endpoints")
    sun = solar(cfg["origin"], cfg["time"], cfg["axis_deg"])
    if sun["elevation"] < 0:
        raise ValueError("This daylight rig requires the sun to be above the horizon")
    return {
        "geometry": geo,
        "profile": cfg,
        "stand": stand,
        "neighbors": [
            nearest("parking_position", k) for k in cfg["assumptions"]["neighbors"]
        ],
        "bridge": bridge,
        "sun": sun,
        "sources": receipts,
        "audit": {
            "counts": dict(Counter(v["kind"] for v in geo.values())),
            "gate_to_concourse_m": gate.distance(boundary),
            "gate_to_stand_m": gate.distance(Point(stand)),
            "gate_to_terminal_footprint_m": gate.distance(
                Polygon(select("terminal")["points"])
            ),
            "gate_to_bridge_m": gate.distance(LineString(bridge)),
            "stand": stand,
            "bridge": bridge,
            "sun": sun,
        },
    }


def surface_grid(cfg, folder, fetch=False):
    """Crop a one-degree Skadi tile to the configured site. Preserve vertical datum."""
    import gzip

    import numpy as np

    tile = cfg["elevation"]
    west, south = tile["southwest"]
    lat = ("N" if south >= 0 else "S") + f"{abs(south):02d}"
    name = lat + ("E" if west >= 0 else "W") + f"{abs(west):03d}.hgt.gz"
    path = folder / name
    url = f"https://s3.amazonaws.com/elevation-tiles-prod/skadi/{lat}/{name}"
    digest = acquire(url, path, fetch, tile["sha256"])
    with gzip.open(path, "rb") as stream:
        cells = np.frombuffer(stream.read(3601**2 * 2 + 1), dtype=">i2").reshape(
            3601, 3601
        )
    left, bottom, right, top = [
        op(x)
        for x, op in zip(zip(*cfg["tiles"].values()), (min, min, max, max), strict=True)
    ]
    if not (west <= left < right <= west + 1 and south <= bottom < top <= south + 1):
        raise ValueError("This crop spans multiple elevation tiles")
    # Native one-arcsecond samples in the same XY convention as the airport.
    x_indices = np.arange(
        math.ceil((left - west) * 3600), math.floor((right - west) * 3600) + 1
    )
    y_indices = np.arange(
        math.ceil((south + 1 - top) * 3600), math.floor((south + 1 - bottom) * 3600) + 1
    )
    ij = np.ix_(y_indices, x_indices)
    heights = cells[ij]
    if not heights.size or np.any(heights == -32768):
        raise ValueError("No reliable surface at this crop")
    to_local = projection(cfg["origin"], cfg["axis_deg"])
    points = [
        [*to_local(west + i / 3600, south + 1 - j / 3600), int(z)]
        for j, row in zip(y_indices, heights, strict=True)
        for i, z in zip(x_indices, row, strict=True)
    ]
    return {
        "url": url,
        "sha256": digest,
        "attribution": tile["attribution"],
        "source": tile["source"],
        "note": "Regional elevation in metres, including buildings. Do not use as a surveyed apron or wheel contact surface.",
        "rows": len(y_indices),
        "columns": len(x_indices),
        "range_m": [int(heights.min()), int(heights.max())],
        "xyz_m": points,
    }
