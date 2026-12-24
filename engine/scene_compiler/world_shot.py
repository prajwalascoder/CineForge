"""Compile sampled shot motion on one absolute frame clock for Blender and the editor."""

import gzip
import itertools
import json
import math
from functools import lru_cache

from engine.assets.worlds import load, resolve
from engine.core.config import ROOT
from engine.director.world import pose
from engine.geospatial.weather import astronomy, get


@lru_cache(maxsize=4)
def routes(path, mtime):
    with gzip.open(path) as f:
        a = json.load(f)["airport"]
    return {k: a[k]["points"] for k in ("87184382", "87183240")}


def movement(stand, seconds, paths):
    key, start, speed = (
        ("87184382", -24, 7.2) if stand == "Z" else ("87183240", -323, 8.15)
    )
    pts = paths[key]
    limit = min(900, pts[-1][0] - 60)
    brake = 5
    before = (limit - start) / speed - brake / 2
    elapsed = min(brake, max(0, seconds - before))
    x = start + speed * (min(seconds, before) + elapsed * (1 - elapsed / (2 * brake)))
    a, b = next((a, b) for a, b in itertools.pairwise(pts) if a[0] <= x < b[0])
    slope = (b[1] - a[1]) / (b[0] - a[0])
    return [x, a[1] + slope * (x - a[0]), math.atan(slope)]


def active_fleet(p, info, folder):
    a = p.activity
    if info["kind"] != "dxb":
        return []
    planes = info["aircraft"]
    lookup = {o["stand"]: o for o in planes}
    enabled = {
        o["stand"]
        for o in sorted(
            (o for o in planes if o["stand"] not in ("Z", "K")),
            key=lambda o: abs(o["position"][0]),
        )[: a.parked]
    }
    enabled.update(["Z", "K"][: a.taxi])
    enabled.difference_update(a.hidden)
    specs = load(ROOT / "templates/fleets/omdb_fleet.json")["types"]
    swaps = dict(a.replacements)
    if a.extra_a380:
        swaps.setdefault("F12", "F7")
    survey = folder / "approach.gz"
    path = routes(survey, survey.stat().st_mtime_ns) if survey.exists() else None
    result = []
    for o in planes:
        stand = o["stand"]
        if stand not in enabled:
            continue
        if stand in swaps:
            other = lookup.get(swaps[stand])
            if not other or other["registration"] or stand in {"Z", "K", "F8"}:
                raise ValueError("Use an unregistered parked replacement outside F8")
            if specs[other["family"]]["span"] > specs[o["family"]]["span"] and (
                stand,
                other["family"],
            ) != ("F12", "A380-800"):
                raise ValueError("Wider model lacks clearance for this stand")
            o = dict(
                o,
                replace=other["name"],
                family=other["family"],
                airline=other["airline"],
            )
        if stand in ("Z", "K"):
            if not path and p.count > p.fps * 10:
                raise ValueError(
                    "Import the V2 package with survey data to extend the taxi paths"
                )
            if path:
                step = max(1, p.fps // 2)
                times = sorted(
                    set(range(0, min(p.count, p.fps * 185), step)) | {p.count - 1}
                )
                o = dict(
                    o, track=[[f, *movement(stand, f / p.fps, path)] for f in times]
                )
        result.append(o)
    if swaps:
        from itertools import combinations

        from shapely.geometry import Polygon

        def bounds(o):
            x, y, _ = o["position"]
            spec = specs[o["family"]]
            c, s = math.cos(o["yaw"]), math.sin(o["yaw"])
            return Polygon(
                [
                    (x - u * c - v * s, y - u * s + v * c)
                    for u, v in [
                        (0, spec["span"] / 2),
                        (0, -spec["span"] / 2),
                        (spec["length"], -spec["span"] / 2),
                        (spec["length"], spec["span"] / 2),
                    ]
                ]
            )

        for o, b in combinations(result, 2):
            if bounds(o).distance(bounds(b)) < 5:
                raise ValueError(
                    "Not enough separation for the replacement at "
                    + o["stand"]
                    + " and "
                    + b["stand"]
                )
    return result


def compile_world(plan, offline=False, refresh=False, weather=None):
    path = resolve(plan.world, plan.digest)
    info = load(path / "scene.json")
    fleet = active_fleet(plan, info, path)
    shots = []
    index = 0
    for i, q in enumerate(plan.shots):
        if not q.enabled:
            continue
        n = round(q.duration * plan.fps)
        samples = sorted(
            set(range(0, n, max(1, plan.fps // 6)))
            | {n - 1}
            | {round(k[0] * (n - 1)) for k in q.camera.keys}
        )
        points = []
        for f in samples:
            span = q.source_duration or q.duration
            values = pose(
                q.camera,
                min(1, (q.offset * plan.fps + f) / max(round(span * plan.fps) - 1, 1)),
                span,
            )
            if q.camera.follow:
                target = next((o for o in fleet if o["stand"] == q.camera.follow), None)
                if target is None:
                    raise ValueError(
                        "Followed aircraft is hidden or unavailable. Clear tracking first."
                    )
                a, b, _ = target["position"]
                for left, right in zip(
                    target.get("track", []), target.get("track", [])[1:]
                ):
                    if left[0] <= index + f <= right[0]:
                        alpha = (index + f - left[0]) / (right[0] - left[0])
                        a = left[1] + alpha * (right[1] - left[1])
                        b = left[2] + alpha * (right[2] - left[2])
                        break
                x, y, z = values[:3]
                values[3] = math.degrees(math.atan2(a - x, b - y))
                values[4] = math.degrees(math.atan2(z - 4, math.hypot(a - x, b - y)))
            if points:
                values[3] += 360 * round((points[-1][4] - values[3]) / 360)
            points.append([index + f, *values])
        shots.append(
            {"index": i, "first": index, "last": index + n - 1, "points": points}
        )
        index += n
    report = weather or get(plan, offline, refresh)
    warnings = [
        "Illustrative aircraft and operations. Gate assignments are unverified.",
        "Finite equipment and crew actions stop at their endpoints. Long takes do not loop them.",
    ]
    if plan.weather.mode == "live":
        warnings.append(
            "Live report time and the selected lighting clock are independent."
        )
    if plan.activity.replacements or plan.activity.extra_a380:
        warnings.append("Recheck jet bridge fit for aircraft substitutions.")
    if info["kind"] != "dxb":
        warnings.append(
            "Custom world. Only cameras, solar lighting and render settings are calibrated. Set origin, timezone and station manually."
        )
    if report.get("warning"):
        warnings.append(report["warning"])
    if any(q.camera.position[2] < 50 for q in plan.shots):
        warnings.append(
            "Low altitude. Check for obstructions and ground contact in a still."
        )
    return {
        "count": index,
        "shots": shots,
        "kind": info["kind"],
        "original_rate": info["rate"],
        "planes": fleet,
        "sun": astronomy(plan),
        "weather": report,
        "warnings": warnings,
        "size": plan.size,
        "estimated_raw_bytes": index
        * math.prod(plan.size)
        * (6 if plan.format == "EXR" else 3),
    }
