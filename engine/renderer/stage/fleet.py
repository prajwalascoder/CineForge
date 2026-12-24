"""Map aircraft assignments onto surveyed parking paths. Plain Python, SI units."""

from itertools import combinations, pairwise
from math import atan2, cos, dist, sin


def plan_airport(config, airport):
    if config["units"] != "metres" or config["schema_version"] != 1:
        raise ValueError("Unknown fleet units or schema")
    specs = config["types"]
    positions = {
        g["ref"]: g["points"]
        for g in airport.values()
        if g["kind"] == "parking_position"
    }
    planes = []
    marks = set()

    def record(code, typ, reg, ref, p, yaw):
        spec = specs[typ]
        if spec["engines"] not in (2, 4) or code not in config["paint"]:
            raise ValueError(f"Incomplete configuration for {ref}")
        if reg and reg in marks:
            raise ValueError(f"Repeated registration {reg}")
        if reg:
            marks.add(reg)
        return dict(
            stand=ref, airline=code, type=typ, registration=reg, nose=p, yaw=yaw
        )

    for ref, assignment in config["stands"].items():
        path = positions[ref]
        a, b = sorted([path[0], path[-1]], key=lambda p: abs(p[1] + 44))
        code, typ, *registration = assignment
        yaw = atan2(a[1] - b[1], a[0] - b[0])
        s = specs[typ]
        if dist(a, b) < s["length"] + 8:
            raise ValueError(f"Short lead-in at {ref}")
        nose = [a[0] + cos(yaw) * s["noseGear"], a[1] + sin(yaw) * s["noseGear"]]
        planes.append(
            record(code, typ, registration[0] if registration else "", ref, nose, yaw)
        )
    for route in config["taxi"]:
        way = airport[route["way"]]
        if way["ref"] != route["ref"]:
            raise ValueError("Unexpected taxiway reference")
        pts = sorted(way["points"])
        track = []
        for f in range(240):
            x = route["x"] + route["speed"] * f / 24
            a, b = next((a, b) for a, b in pairwise(pts) if a[0] <= x < b[0])
            slope = (b[1] - a[1]) / (b[0] - a[0])
            track.append([x, a[1] + (x - a[0]) * slope, atan2(slope, 1)])
        planes.append(
            dict(
                record(
                    route["airline"],
                    route["type"],
                    "",
                    route["ref"],
                    track[0][:2],
                    track[0][2],
                ),
                track=track,
            )
        )
    if marks != {"A6-FKF"}:
        raise ValueError("Expected the unique primary registration A6-FKF")
    return planes


def clearance(config, planes):
    """Oriented, full-span rectangles. Check each sampled pose, never certify gate use."""
    from shapely.geometry import Polygon

    def envelope(p, frame):
        t = config["types"][p["type"]]
        x, y, a = p["track"][frame] if "track" in p else (*p["nose"], p["yaw"])
        return Polygon(
            [
                (x - d * cos(a) - k * sin(a), y - d * sin(a) + k * cos(a))
                for d, k in [
                    (0, t["span"] / 2),
                    (0, -t["span"] / 2),
                    (t["length"], -t["span"] / 2),
                    (t["length"], t["span"] / 2),
                ]
            ]
        )

    fixed = {p["stand"]: envelope(p, 0) for p in planes if "track" not in p}
    pairs = list(combinations(planes, 2))
    nearest = (float("inf"),)
    for frame in range(240):
        shapes = dict(fixed)
        shapes.update({p["stand"]: envelope(p, frame) for p in planes if "track" in p})
        for p, q in pairs:
            a, b = p["stand"], q["stand"]
            if frame and a in fixed and b in fixed:
                continue
            gap = shapes[a].distance(shapes[b])
            if gap < 5:
                raise ValueError(
                    f"Insufficient separation {a}/{b}: {gap:.2f}m at {frame}"
                )
            nearest = min(nearest, (gap, a, b, frame))
    return dict(
        minimum_rectangle_gap_m=nearest[0],
        pair=nearest[1:3],
        frame=nearest[3],
        count=len(planes),
    )
