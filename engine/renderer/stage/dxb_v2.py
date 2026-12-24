"""Shot 01 V2. Wider perspective, survey-driven fleet and smooth concourse shell."""

from math import cos, sin, pi, radians, tan, hypot
from itertools import pairwise
import bpy
import airport_site
from kit import add, cyl, mat, loft, line, key, pivot, scene, steel, silver
from fleet_models import deploy


def glazing(b, shell, x, step, panes, metal, frame, seam, bay):
    # Each strip is split at the *actual* top of the window, rather than
    # assigning one whole rectangular cell to glass or metal.
    n = 52

    def boundary(k):
        u = 2 * k / n - 1
        return (0.995 + 0.051 * cos(0.62 * bay)) * (max(0, 1 - u * u) ** 0.52)

    def point(k, j, count, glass, offset=0):
        start, end = (0, boundary(k)) if glass else (boundary(k), pi)
        return shell(
            x + step * (0.035 + 0.93 * k / n), start + (end - start) * j / count, offset
        )

    for k in range(n):
        for glass, count in [(True, 20), (False, 48)]:
            paint = panes[(k // 4 + bay) % len(panes)] if glass else metal
            for i in range(count):
                b.face(
                    paint,
                    point(k, i, count, glass),
                    point(k, i + 1, count, glass),
                    point(k + 1, i + 1, count, glass),
                    point(k + 1, i, count, glass),
                )
    for k in (0, n):
        side = x if k == 0 else x + step
        for i in range(48):
            b.face(
                metal,
                point(k, i, 48, False),
                point(k, i + 1, 48, False),
                shell(side, pi * (i + 1) / 48),
                shell(side, pi * i / 48),
            )
    line(
        "Continuous glazing cap",
        [point(k, 0, 48, False, 0.11) for k in range(n + 1)],
        0.146,
        frame,
    )
    for k in range(4, n, 4):
        line("Mullion", [point(k, i, 20, True, 0.061) for i in range(21)], 0.047, frame)
    for i in range(4, 48, 4):
        line(
            "Roof seam",
            [point(k, i, 48, False, 0.025) for k in range(n + 1)],
            0.035,
            seam,
        )


def burj(b, p, facades):
    """Three lobes with successive spiral retreats, on the original tower site."""
    from dxb_aerial import extrude

    x, y = -3601, -9468
    extrude(b, p, 22, facades[1])
    for i in range(27):
        z = 22 + i * 22
        for arm in range(3):
            a = 2 * pi * arm / 3 + 0.36
            tier = (i + arm) // 3
            reach = max(6, 67 - 6.6 * tier)
            r = max(3, 17 - 1.35 * tier)
            outline = []
            for j in range(13):
                u = reach - r + r * cos(pi * (j / 12 - 0.5))
                v = r * sin(pi * (j / 12 - 0.5))
                outline.append(
                    (x + u * cos(a) - v * sin(a), y + u * sin(a) + v * cos(a))
                )
            outline.extend(
                [(x - r * sin(a), y + r * cos(a)), (x + r * sin(a), y - r * cos(a))]
            )
            extrude(b, outline, z + 22, facades[arm], silver, z)
    loft(
        "Burj • crown and mast",
        [
            (h, r, r, x, y)
            for h, r in [
                (610, 10),
                (658, 7),
                (691, 5),
                (719, 3),
                (798, 1.6),
                (828, 0.36),
            ]
        ],
        steel,
        n=18,
    )


def balconies(b, p, h, m):
    a, c = max(
        pairwise(p),
        key=lambda pair: hypot(pair[0][0] - pair[1][0], pair[0][1] - pair[1][1]),
    )
    if hypot(c[0] - a[0], c[1] - a[1]) < 9:
        return
    for z in range(5, int(h), 4):
        b.strip(m, a, c, 2.2, z)


def camera():
    lens = 19.25
    data = bpy.data.cameras.new("Shifted 19.25 mm • full frame")
    data.lens = lens
    data.sensor_width = 36
    data.clip_start = 1
    data.clip_end = 17400
    # Physical off-axis lens: keep vertical framing fixed with no animated zoom.
    data.shift_y = (lens * tan(radians(35)) - 0.345 * 20.25) / 36
    cam = add("02 • wide OMDB approach", data)
    scene.camera = cam
    for f in range(-1, 241):
        t = f / 239
        a = max(0, min(1, (t - 0.24) / 0.67))
        drop = a * a * (3 - 2 * a)
        cam.location = (439 - 103 * t, 948 - 225 * t, 416 - 109 * drop)
        cam.rotation_euler = (
            radians(55),
            0,
            pi - radians(22 + 1.3 * t * t * (3 - 2 * t)),
        )
        key(cam, f, "location", "rotation_euler")
    scene.frame_set(0)
    return cam


def prepare(site, job):
    site["smooth_facade"] = True
    fleet = job["fleet"]
    targets = {}
    for p in job["placements"]:
        way = fleet["bridges"].get(p["stand"])
        if not way:
            continue
        s = fleet["types"][p["type"]]
        x, y = p["nose"]
        targets[way] = (
            x + s["width"] * 0.485,
            y + s["noseGear"] + 0.8,
            s["sill"] + 1.21,
        )
    site["profile"]["features"]["adjacent_bridges"] = list(targets)
    site["door_targets"] = targets


def equipment(job):
    from dxb_aerial import block, surface, move
    import apron
    from airport_site import Panels

    b = Panels()
    edge = mat("ddcfad")
    white = mat("ece7d7", 0.16, 0.37)
    amber = mat("e89722")
    black = mat("303639")
    blue = mat("2c93ec", glow=1.2)
    glass = mat("253748", 0.22, 0.2)
    markings = mat("bc543f")
    # Tie extents to the apron rather than leaving a sharp rectangular
    # subgrade boundary in the middle of a stand.
    mat_concrete = surface("939088", "beb9aa", 0.04)
    worn(mat_concrete, "apron")
    b.rect(mat_concrete, 0, 61, -0.004, 966, 109)
    for p in job["placements"]:
        if "track" in p or not p["stand"].startswith("F"):
            continue
        x, y = p["nose"]
        s = job["fleet"]["types"][p["type"]]
        zone = s["span"] / 2 + 1.6
        for side in [-1, 1]:
            dx = x + side * zone
            b.rect(markings, dx, 56, 0.026, 0.23, 81)
            b.rect(edge, dx + side * 0.32, 56, 0.027, 0.14, 81)
            b.rect(edge, dx - side * 4.1, 94, 0.026, 8.2, 0.2)
            for j in range(8):
                b.strip(
                    edge, (dx - side * 7, 83 + j), (dx - side * 3, 84 + j), 0.18, 0.027
                )
        if p["stand"] != "F8":
            y0 = y + s["noseGear"] + 3.4
            apron.generator(x - 7.3, y0)
            if p["stand"] in {"F10", "F7", "F5", "F13"}:
                cab = pivot(
                    "High lift service", (x - 9, y0 + 1.6, 0.02), rot=(0, 0, 0.24)
                )
                apron.lift_truck(cab, extended=True)
            if p["stand"] in {"F9", "F12", "F6"}:
                apron.loader(x - 9, y0 + 2, 0.12)
        for j in range(5):
            b.rect(amber, x, y + s["noseGear"] + 1.5 * j, 0.022, 2.5, 0.18)
    for x in range(-366, 450, 68):
        cyl("Floodlight pole", (x, 9.6, 11.5), 0.19, 23, steel, n=12)
        block(b, steel, x, 9.6, 22.75, 4, 1.1, 0.45)
        for k in range(6):
            block(b, white, x - 1.6 + 0.64 * k, 10.1, 23.2, 0.52, 0.62, 0.76)
        block(b, steel, x, 10, 12, 1.8, 1.7, 0.28)
    for x in range(-410, 503, 12):
        b.rect(black, x, 116, 0.029, 11.9, 0.27)
        for y in [117, 118, 119]:
            b.rect(steel, x, y, 0.028, 1.3, 0.6)
    for x in range(-520, 660, 42):
        for y in (150, 278):
            block(b, black, x, y, 0, 0.62, 0.62, 0.2, blue)
    for x, y in [(-168, 236), (53, 220), (305, 230), (-272, 299), (472, 305)]:
        block(b, black, x, y, 0, 3.6, 0.45, 1.15, amber)
        block(b, amber, x, y + 0.23, 0.18, 3.44, 0.035, 0.85)
    # Independent stand-side movement. Keep the bus on its own lane.
    bus = pivot("Apron transfer bus", (-159, 107.4, 0.02))
    buspan = Panels()
    block(buspan, white, 0, 0, 0.33, 12.6, 2.6, 2.75)
    for i in range(8):
        block(buspan, glass, -5.3 + 1.51 * i, 0, 1.35, 1.35, 2.63, 1.4)
    block(buspan, steel, -2.7, 0, 3.08, 4, 1.6, 0.27)
    buspan.finish("Shuttle body", bus)
    for x in (-4.5, 4.5):
        cyl("Bus wheels", (x, 0, 0.46), 0.46, 2.67, black, bus, (pi / 2, 0, 0), 16)
    move(bus, (52, 0))
    b.finish("Apron controls and service zones")


def build(site, job):
    deploy(job["fleet"], job["placements"])
    x, y = site["stand"]
    airport_site.jetway(site, (x + 1.829, y + 0.94, 4.13))
    airport_site.operations(site, 239)
    equipment(job)
    return camera()


def roof_plant(b, p, wall, glass, metal):
    """Clip service galleries and plant clusters to a mapped roof outline."""
    from dxb_aerial import block

    low = min(y for _, y in p)
    high = max(y for _, y in p)
    for i in range(int(low) + 7, int(high) - 6, 14):
        cross = sorted(
            a[0] + (i - a[1]) * (c[0] - a[0]) / (c[1] - a[1])
            for a, c in pairwise(p)
            if min(a[1], c[1]) <= i < max(a[1], c[1])
        )
        for l, r in zip(cross[::2], cross[1::2]):
            if r - l < 17:
                continue
            b.rect(wall, (r + l) * 0.5, i, 19.19, r - l - 10, 1.55)
            for j in range(int(l) + 12, int(r) - 9, 31):
                if (i + j) % 4:
                    block(b, metal, j, i + 3, 19, 11, 3.8, 1.4, glass)
                    b.rect(wall, j, i + 3, 20.51, 10, 0.53)
                else:
                    for k in range(3):
                        block(b, wall, j + 3.8 * k - 4, i, 19, 3, 4.8, 2.2, metal)
                        b.rect(glass, j + 3.8 * k - 4, i, 21.31, 2.1, 2.2)
    for a, c in pairwise(p):
        length = hypot(a[0] - c[0], a[1] - c[1])
        if length < 6:
            continue
        for z in (5.4, 12.6, 17.8):
            b.strip(metal, a, c, 2, z)
        n = round(length / 7)
        for j in range(n):
            x = a[0] + (c[0] - a[0]) * j / n
            y = a[1] + (c[1] - a[1]) * j / n
            block(b, metal, x, y, 0, 0.66, 0.66, 19.2)


def median_palms(b, pt, end, palette, index):
    """Low-cost, road-aligned palm crowns at midground distances."""
    a, b0 = pt
    x, y = end
    d = hypot(x - a, y - b0)
    if d < 48 or not -2300 < a < 1850 or not -1800 < b0 < -555:
        return
    u, v = (x - a) / d, (y - b0) / d
    for k in range(10, int(d) - 6, 16):
        cx = a + u * k - v * 11
        cy = b0 + v * k + u * 11
        h = 6.9 + 1.5 * sin(k * 4 + index)
        b.face(
            steel,
            (cx - 0.36, cy, 0),
            (cx + 0.36, cy, 0),
            (cx + 0.2, cy, h),
            (cx - 0.2, cy, h),
        )
        for j in range(11):
            t = 2 * pi * j / 11 + index
            m = palette[(k + j) % len(palette)]
            b.face(
                m,
                (cx, cy, h),
                (cx + 2 * cos(t) - sin(t), cy + 2 * sin(t) + cos(t), h + 0.94),
                (cx + 4.66 * cos(t), cy + 4.66 * sin(t), h - 0.8),
                (cx + 2 * cos(t) + sin(t), cy + 2 * sin(t) - cos(t), h + 0.94),
            )


def worn(m, kind):
    """Stable metre-space aggregate. Low contrast grid for the large paved expanses."""
    from dxb_approach import math_node

    t = m.node_tree
    bs = t.nodes["Principled BSDF"]
    col = bs.inputs["Base Color"]
    pos = t.nodes.new("ShaderNodeNewGeometry").outputs["Position"]
    n = t.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = 0.44
    n.inputs["Detail"].default_value = 5
    t.links.new(pos, n.inputs[0])
    mix = t.nodes.new("ShaderNodeMixRGB")
    mix.blend_type = "MULTIPLY"
    mix.inputs[0].default_value = 0.32
    t.links.new(col.links[0].from_socket, mix.inputs[1])
    t.links.new(n.outputs[0], mix.inputs[2])
    out = mix.outputs[0]
    if kind == "apron":
        sep = t.nodes.new("ShaderNodeSeparateXYZ")
        t.links.new(pos, sep.inputs[0])
        u, v = [
            math_node(t, "FRACT", math_node(t, "DIVIDE", sep.outputs[i], 6))
            for i in (0, 1)
        ]
        grid = math_node(t, "LESS_THAN", math_node(t, "MINIMUM", u, v), 0.023)
        stain = t.nodes.new("ShaderNodeMixRGB")
        t.links.new(math_node(t, "MULTIPLY", grid, 0.41), stain.inputs[0])
        t.links.new(out, stain.inputs[1])
        stain.inputs[2].default_value = (0.07, 0.062, 0.05, 1)
        out = stain.outputs[0]
    t.links.new(out, col)


def service_building(b, p, paint, roof):
    """Illustrative ground equipment shelters on mapped airside footprints."""
    from dxb_aerial import extrude, block

    span = max(hypot(x - p[0][0], y - p[0][1]) for x, y in p)
    height = 3.5 if span < 24 else 5.4
    extrude(b, p, height, paint, roof)
    for a, c in pairwise(p):
        b.strip(steel, a, c, 0.48, height + 0.04)
        d = hypot(c[0] - a[0], c[1] - a[1])
        if d > 12:
            for k in range(1, int(d // 5)):
                t = k * 5 / d
                block(
                    b,
                    steel,
                    a[0] + t * (c[0] - a[0]),
                    a[1] + t * (c[1] - a[1]),
                    0,
                    0.26,
                    0.26,
                    height,
                )
