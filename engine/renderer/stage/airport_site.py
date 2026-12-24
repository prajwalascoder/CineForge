"""Mapped concourse, stand and illustrated activity for the cinematic stage."""

import json
import random
from itertools import pairwise
from math import asin, atan2, cos, hypot, pi, sin
from pathlib import Path

import bpy
from finishes import finish as surface_finish
from finishes import slab
from kit import (
    add,
    aim,
    beam,
    box,
    cyl,
    dark,
    inscription,
    key,
    light,
    line,
    loft,
    mat,
    mesh,
    pivot,
    rubber,
    scene,
    silver,
    steel,
    texture_image,
)
from mathutils import Vector
from narrowbody import airframe


class Panels:
    """Batch static surface detail by material instead of thousands of objects."""

    def __init__(self):
        self.groups = {}

    def face(self, m, *pts):
        verts, faces = self.groups.setdefault(m, ([], []))
        faces.append(tuple(range(len(verts), len(verts) + len(pts))))
        verts.extend(pts)

    def rect(self, m, x, y, z, w, h):
        self.face(
            m,
            (x - w / 2, y - h / 2, z),
            (x + w / 2, y - h / 2, z),
            (x + w / 2, y + h / 2, z),
            (x - w / 2, y + h / 2, z),
        )

    def strip(self, m, a, b, w, z):
        x, y = a
        X, Y = b
        d = hypot(X - x, Y - y)
        if d < 0.01:
            return
        u, v = (y - Y) * w / (2 * d), (X - x) * w / (2 * d)
        self.face(
            m,
            (x - u, y - v, z),
            (X - u, Y - v, z),
            (X + u, Y + v, z),
            (x + u, y + v, z),
        )

    def finish(self, name, parent=None):
        for m, (verts, faces) in self.groups.items():
            mesh(name, verts, faces, m, parent=parent)


def surroundings(site):
    """Cull distant features outside the swept field, retain full mapping separately."""
    rng = random.Random(site["profile"]["seed"])
    walls = Panels()
    palette = [
        mat(c)
        for c in ("ccb69c", "f0d5b4", "b5a292", "cebaa6", "a9a5a0", "d9cdba", "98999c")
    ]
    pavement = mat("646364")
    roof = mat("beb9af")
    for m in [*palette, roof, pavement]:
        m["distance_haze"] = True
    strips = mat("375461", 0.36, 0.25)
    strips["distance_haze"] = True
    counts = {}
    for wid, v in site["geometry"].items():
        kind = v["kind"]
        if kind not in {
            "building",
            "terminal",
            "hangar",
            "road",
            "taxiway",
            "runway",
            "apron",
            "parking",
            "parking_position",
            "aerodrome",
        }:
            continue
        pts = v["points"]
        if kind in {"building", "terminal", "hangar", "parking", "apron"}:
            if pts[0] != pts[-1] or len(pts) < 4:
                continue
            if wid == site["profile"]["features"]["concourse"]:
                continue
            x, y = pts[0]
            if kind in {"apron", "parking"}:
                walls.face(pavement, *[(a, b, -0.045) for a, b in pts[:-1]])
            else:
                # Mapped utility sheds have no survey height. Never extrude
                # an urban tower from a small airside footprint.
                if kind == "building" and -280 < x < 400 and -135 < y < 126:
                    continue
                if hypot(x, y) > 700 and (x < 0 or y > 500 or -y > 2 * x + 600):
                    continue
                h = v["height"] or (
                    23 if kind == "terminal" else rng.choice([6, 9, 12, 17, 23, 32, 46])
                )
                if -200 < y < 155 and -480 < x < 1600 and not v["height"]:
                    h = 10 if kind == "terminal" else 4.6
                c = rng.choice(palette)
                for (x, y), (X, Y) in pairwise(pts):
                    walls.face(c, (x, y, -0.12), (X, Y, -0.12), (X, Y, h), (x, y, h))
                    if h > 7 and hypot(x, y) < 800 and hypot(x - X, y - Y) > 6:
                        # Recessed dark glazing band on the mapped structure.
                        dx, dy = Y - y, x - X
                        length = hypot(dx, dy)
                        dx *= 0.046 / length
                        dy *= 0.046 / length
                        for level in range(4, int(h) - 1, 3):
                            for sign in (-1, 1):
                                a, b = x + sign * dx, y + sign * dy
                                e, f = X + sign * dx, Y + sign * dy
                                walls.face(
                                    strips,
                                    (a, b, level),
                                    (e, f, level),
                                    (e, f, level + 1.65),
                                    (a, b, level + 1.65),
                                )
                walls.face(roof, *[(a, b, h) for a, b in pts[:-1]])
        else:
            width = {
                "runway": 60,
                "taxiway": 24,
                "road": 6,
                "parking_position": 0.24,
                "aerodrome": 0.3,
            }[kind]
            for a, b in pairwise(pts):
                if min(hypot(*a), hypot(*b)) < 125 and kind == "road":
                    continue
                walls.strip(pavement, a, b, width, -0.025)
        counts[kind] = counts.get(kind, 0) + 1
    walls.finish("Survey · context")
    box("Regional datum", (0, 0, -0.22), (15000, 15000, 0.24), mat("bca98b"))
    return counts


def surface(site, files):
    pavement = Panels()
    rng = random.Random(74)
    asphalt = surface_finish("bitumen")
    box("Apron subgrade", (0, 39, -0.127), (970, 146, 0.24), asphalt)
    verts = []
    uv = []
    faces = []
    finish = []
    for i in range(-32, 49):
        for j in range(18):
            x, y = i * 6, 8 + j * 6
            k = len(verts)
            faces.append((k, k + 1, k + 2, k + 3))
            t = rng.random() * 2 * pi
            U, V = rng.random(), rng.random()
            for dx, dy in [(0, 0), (5.968, 0), (5.968, 5.968), (0, 5.968)]:
                verts.append((x + dx, y + dy, 0))
                uv.append(
                    (
                        U + (dx * cos(t) + dy * sin(t)) / 6,
                        V + (-dx * sin(t) + dy * cos(t)) / 6,
                    )
                )
            finish.append(rng.randrange(5))
    floor = mesh("Expansion joints · apron", verts, faces, None)
    layer = floor.data.uv_layers.new()
    for v, p in zip(layer.data, uv):
        v.uv = p
    joints = floor.data.uv_layers.new(name="Slab")
    for i, loop in enumerate(joints.data):
        loop.uv = ((0, 0), (1, 0), (1, 1), (0, 1))[i % 4]
    layer.active_render = True
    floor.data.uv_layers.active_index = 0
    for tone in [0.67, 0.78, 0.9, 1, 1.13]:
        m = mat(
            "b5ada0", 0.025, 0.72, texture=files["diff"], normal=files["nor_gl"]
        ).copy()
        t = m.node_tree
        bs = t.nodes["Principled BSDF"]
        src = bs.inputs["Base Color"].links[0].from_socket
        tint = t.nodes.new("ShaderNodeMixRGB")
        tint.blend_type = "MULTIPLY"
        tint.inputs[0].default_value = 1
        tint.inputs[2].default_value = (0.87 * tone, 0.82 * tone, 0.77 * tone, 1)
        t.links.new(src, tint.inputs[1])
        t.links.new(tint.outputs[0], bs.inputs["Base Color"])
        rough = t.nodes.new("ShaderNodeTexImage")
        rough.image = texture_image(files["rough"], True)
        t.links.new(rough.outputs[0], bs.inputs["Roughness"])
        t.nodes["Normal Map"].inputs["Strength"].default_value = 0.34
        slab(m, files.get("disp"))
        floor.data.materials.append(m)
    for f, i in zip(floor.data.polygons, finish):
        f.material_index = i
    yellow = mat("e5b83f", 0, 0.77, 14)
    red = mat("bb4831", 0, 0.68, 12)
    chalk = mat("e3ddd2", 0, 0.77, 14)
    tar = mat("413e3c", 0, 0.91)
    weather = mat("736d65", 0, 0.88, 6)
    for x, y in [site["stand"], *site["neighbors"]]:
        pavement.rect(tar, x, 65, 0.005, 0.39, 80)
        pavement.rect(yellow, x, 65, 0.008, 0.194, 80)
        for i in range(5):
            pavement.rect(yellow, x, y + 1.6 * i, 0.009, 2.15, 0.136)
        for s in [-1, 1]:
            pavement.rect(red, x + s * 25, 47, 0.005, 0.17, 69)
            pavement.rect(chalk, x + s * 25.24, 47, 0.006, 0.122, 69)
            for j in range(7):
                pavement.rect(chalk, x + s * 29, 15 + 8 * j, 0.006, 6, 0.145)
            pavement.strip(red, (x + s * 25, 12.5), (x + s * 12, 12.5), 0.17, 0.006)
            for a in range(12):
                pavement.rect(yellow, x + s * 30.75, 77 + a * 0.51, 0.005, 7, 0.16)
            for i in range(3):
                xx = x + s * (2.73 + i * 0.175)
                for j in range(20):
                    pavement.rect(
                        weather,
                        xx + rng.uniform(-0.015, 0.015),
                        51 + j * 1.36,
                        0.002 + i * 0.00035,
                        rng.uniform(0.07, 0.15),
                        1.35,
                    )
        for i in range(22):
            x0, y0 = rng.uniform(x - 23, x + 23), rng.uniform(14, 88)
            for j in range(7):
                p = x0 + rng.uniform(-0.44, 0.44), y0 + rng.uniform(0.14, 0.52)
                pavement.strip(weather, (x0, y0), p, 0.019, 0.004)
                x0, y0 = p
    # Rubber arcs and old stop paint on the turn-in to the tug holding area.
    for j in range(16):
        radius = 10.5 + j * 0.081
        last = None
        for i in range(36):
            a = 0.13 + i * 0.041
            point = (-13 + radius * cos(a), 11 + radius * sin(a))
            if last and rng.random() < 0.75:
                pavement.strip(weather, last, point, 0.054, 0.003)
            last = point
    for x in range(-132, 230, 4):
        pavement.rect(chalk, x, 4, 0.004, 2.26, 0.124)
        for y in [0.48, 7.56]:
            pavement.rect(chalk, x, y, 0.003, 4, 0.14)
        if x % 12 == 0:
            pavement.rect(tar, x, 9.3, 0.004, 1.16, 0.56)
            for j in range(8):
                pavement.rect(steel, x - 0.49 + j * 0.14, 9.3, 0.006, 0.057, 0.56)
    for j in range(4):
        pavement.rect(chalk, -14 + j * 2, 11, 0.009, 0.19, 4)
    for x in range(-42, 240, 17):
        pavement.rect(chalk, x, 8.88, 0.006, 2, 0.148)
    for x in range(-150, 239, 24):
        cyl("Inspection lid", (x + 1, 14, 0.003), 0.4, 0.004, steel, n=24)
    # Physical markings are batched in the same world plane as the slabs.
    for px, py in [site["stand"], *site["neighbors"]]:
        for sign in (-1, 1):
            mid = px + sign * 20.8
            for dx in (-3.5, 3.5):
                pavement.rect(chalk, mid + dx, py + 2, 0.012, 0.13, 18)
            for dy in (-7, 11):
                pavement.rect(chalk, mid, py + dy, 0.012, 7, 0.13)
            for i in range(8):
                pavement.strip(
                    red,
                    (mid - 3.48 + i * 0.83, py - 6.84),
                    (mid - 2.75 + i * 0.83, py - 5.61),
                    0.12,
                    0.011,
                )
            for i in range(7):
                pavement.rect(chalk, mid, py - 4 + i * 2, 0.013, 6.9, 0.079)
            for i in range(6):
                a = px + sign * (4.5 + i * 1.23)
                pavement.strip(
                    chalk, (a, py + 39), (a + sign * 0.77, py + 41.5), 0.11, 0.013
                )
            for i in range(4):
                edge = px + sign * (2.86 + (i - 1.5) * 0.157)
                for k in range(2):
                    # Parallel wheel paths share a turn instead of diverging.
                    radius = 32 + i * 0.15
                    start = (edge, py + 24)
                    for j in range(1, 24):
                        a = j * 0.036
                        point = (
                            edge + radius * (1 - cos(a)),
                            py + 24 + radius * sin(a),
                        )
                        if rng.random() > 0.08:
                            pavement.strip(
                                mat("796e61", 0, 0.89, 4, alpha=0.075),
                                start,
                                point,
                                0.14 + k * 0.055,
                                0.0025 + i * 0.0003 + k * 0.00012,
                            )
                        start = point
        for j in range(14):
            x0 = px + rng.uniform(-16, 16)
            y0 = py + rng.uniform(3, 36)
            r = rng.uniform(0.18, 0.96)
            pavement.face(
                mat("493e35", 0, 0.62, 5, alpha=0.22),
                *[
                    (
                        x0 + r * cos(a * pi / 13) * rng.uniform(0.63, 1),
                        y0 + r * sin(a * pi / 13) * rng.uniform(0.4, 0.76),
                        0.0033,
                    )
                    for a in range(26)
                ],
            )
        for j in range(3):
            x0 = px + rng.choice([-1, 1]) * rng.uniform(12, 19)
            y0 = py + rng.uniform(17, 32)
            pavement.rect(surface_finish("paving", "938e84"), x0, y0, 0.002, 1.58, 2.35)
            pavement.rect(tar, x0, y0, 0.006, 0.89, 0.56)
            for k in range(11):
                pavement.rect(steel, x0 - 0.4 + 0.08 * k, y0, 0.01, 0.041, 0.53)
    pavement.finish("Airside paint")


def concourse(site):
    # Cross section lofted along the surveyed Concourse C longitudinal axis.
    cfg = site["profile"]
    pts = site["geometry"][cfg["features"]["concourse"]]["points"]
    x0 = min(p[0] for p in pts)
    x1 = max(p[0] for p in pts)
    y0 = min(p[1] for p in pts)
    y1 = max(p[1] for p in pts)
    mid = (y0 + y1) / 2
    depth = (y1 - y0) / 2
    peak = cfg["assumptions"]["roof_peak_m"]
    metals = [
        surface_finish("powder", c) for c in ("a8acad", "a7a9a9", "b6b9b9", "b0b4b8")
    ]
    rib_metal = surface_finish("powder", "d1d2d0")
    seam = mat("878d8e", 0.62, 0.39)
    frame = mat("879ca0", 0.7, 0.29)
    rib = rib_metal
    concrete = mat("ae9f8d", 0, 0.77, 4)
    panes = [
        surface_finish("curtain", c)
        for c in ["114252", "164655", "1e5360", "194e59", "1b5264"]
    ]
    for m in panes:
        m.node_tree.nodes["Principled BSDF"].inputs[
            "Transmission Weight"
        ].default_value = 0.29
    box(
        "Service plinth",
        ((x0 + x1) / 2, mid, 3.14),
        (x1 - x0, depth * 2 - 2, 6.36),
        concrete,
    )
    box("Undercroft sill", ((x0 + x1) / 2, mid, 6.17), (x1 - x0, depth * 2, 0.45), rib)
    box("Interior shade", ((x0 + x1) / 2, mid, 11), (x1 - x0, depth * 1.31, 13), dark)
    box(
        "Departures floor",
        ((x0 + x1) / 2, mid, 7.38),
        (x1 - x0, depth * 1.976, 0.34),
        concrete,
    )
    panels = Panels()

    def shell(x, a, d=0):
        return x, mid + (depth + d) * cos(a), 6.38 + (peak - 6.38 + d) * sin(a)

    rng = random.Random(101)
    # Vary aperture width along each barrel bay. Continuous seams on the crown.
    n = round((x1 - x0) / 26)
    step = (x1 - x0) / n
    for j in range(n):
        x = x0 + j * step
        detail = site.get("all_bays", False) or -140 < x < 245
        cols = 20 if detail else 8
        metal = metals[j % 4]
        if detail:
            for k in range(4):
                col = x + step * (k + 0.5) / 4
                cyl("Gallery column", (col, y1 - 5, 11.5), 0.23, 9.6, frame, n=12)
                for z in (10.88, 13.19):
                    box(
                        "Concourse luminaire",
                        (col, y1 - 3.78, z),
                        (4.1, 0.36, 0.095),
                        mat("ffdfad", glow=rng.uniform(1.8, 4.5)),
                    )
                if k % 2:
                    box(
                        "Departures display",
                        (col, y1 - 2.54, 9.14),
                        (2.41, 0.21, 1.29),
                        dark,
                    )
                    for aa in range(6):
                        box(
                            "Information row",
                            (col, y1 - 2.41, 8.71 + 0.147 * aa),
                            (2.32, 0.03, 0.048),
                            mat("6cb2ca", glow=1.1),
                        )
                for jj in range(6):
                    xx = col - 1.8 + 0.61 * jj
                    box("Waiting seat", (xx, y1 - 2.52, 8.01), (0.56, 0.55, 0.12), dark)
                    box(
                        "Seat back",
                        (xx, y1 - 2.77, 8.37),
                        (0.56, 0.12, 0.72),
                        dark,
                        rot=(-0.16, 0, 0),
                    )
                beam(
                    "Gallery bench",
                    (col - 1.99, y1 - 2.56, 7.88),
                    (col + 1.7, y1 - 2.56, 7.88),
                    0.09,
                    steel,
                )
                for dx in (-1.7, 1.23):
                    cyl(
                        "Bench leg",
                        (col + dx, y1 - 2.56, 7.71),
                        0.064,
                        0.44,
                        steel,
                        n=10,
                    )
            if j % 3 == 0:
                for a in (-1.72, 1.72):
                    box(
                        "Plant housing",
                        (x + step * 0.5 + a, mid, peak + 0.53),
                        (3.3, 4.15, 1.22),
                        frame,
                        r=0.09,
                    )
                    for h in range(6):
                        box(
                            "Intake fin",
                            (x + step * 0.5 + a, mid + 2.12, peak + 0.12 + h * 0.154),
                            (3.22, 0.11, 0.047),
                            dark,
                        )
        if site.get("smooth_facade"):
            import dxb_v2
            dxb_v2.glazing(panels,shell,x,step,panes,metal,frame,seam,j)
            cols=0
        for k in range(cols):
            l = x + k * step / cols
            r = l + step / cols
            a = abs(2 * (k + 0.5) / cols - 1)
            for i in range(48):
                t = i * pi / 48
                b = t + pi / 48
                glass = i < 15 and a < (0.935 - 0.68 * (i / 14) ** 2)
                color = rng.choice(panes) if glass else metal
                panels.face(color, shell(l, t), shell(l, b), shell(r, b), shell(r, t))
                if detail and glass:
                    panels.face(
                        color,
                        shell(l, t, -0.026),
                        shell(r, t, -0.026),
                        shell(r, b, -0.026),
                        shell(l, b, -0.026),
                    )
                if detail and not glass and i < 23:
                    panels.face(
                        seam,
                        shell(l, t, 0.015),
                        shell(r, t, 0.015),
                        shell(r, t + 0.0013, 0.015),
                        shell(l, t + 0.0013, 0.015),
                    )
                if detail and i < 23:
                    panels.face(
                        frame if glass else seam,
                        shell(l, t, 0.046),
                        shell(l, b, 0.046),
                        shell(l + 0.062, b, 0.046),
                        shell(l + 0.062, t, 0.046),
                    )
        if detail:
            for i in range(22):
                t = i * pi / 48
                panels.face(
                    frame,
                    shell(x, t, 0.062),
                    shell(x, t + 0.003, 0.062),
                    shell(x + step, t + 0.003, 0.062),
                    shell(x + step, t, 0.062),
                )
            line(
                "Structural arch",
                [shell(x, t * pi / 64, 0.13) for t in range(65)],
                0.131,
                rib,
            )
            for k in range(4):
                xx = x + step * (0.125 + 0.25 * k)
                box("Pilaster", (xx, y1 - 0.76, 3.04), (0.52, 1.16, 6.23), rib)
                if k in [1, 2]:
                    box(
                        "Service shutter",
                        (xx + 1.82, y1 - 0.95, 1.99),
                        (2.9, 0.23, 4),
                        steel,
                    )
                    for i in range(18):
                        panels.rect(
                            seam, xx + 1.82, y1 - 0.82, 0.34 + i * 0.2, 2.83, 0.072
                        )
                box("Louvre", (xx - 1.43, y1 - 0.864, 4.82), (2, 0.36, 0.82), dark)
                for i in range(5):
                    box(
                        "Vent fin",
                        (xx - 1.43, y1 - 0.66, 4.51 + i * 0.152),
                        (2, 0.063, 0.054),
                        steel,
                    )
                box(
                    "Underpass light",
                    (xx, y1 - 0.15, 5.51),
                    (1.41, 0.138, 0.123),
                    mat("ffe2ac", glow=2.3),
                )
        cyl("Roof access", (x + step / 2, mid, peak), 0.98, 0.16, frame)
    panels.finish("Barrel glazing")


def canopy(centre, material):
    """Custom flexible seal. Sample the actual pressure shell at each rib."""
    bpy.context.view_layer.update()
    hull = scene.objects["Pressure shell"]
    world = hull.matrix_world
    inv = world.inverted()
    vertices = []
    faces = []
    for i in range(80):
        angle = 2 * pi * i / 80
        shape = Vector(
            (
                0,
                1.115 * abs(cos(angle)) ** 0.5 * (1 if cos(angle) > 0 else -1),
                1.032 * abs(sin(angle)) ** 0.5 * (1 if sin(angle) > 0 else -1),
            )
        )
        p = centre + shape
        hit, loc, _, _ = hull.ray_cast(inv @ p, inv.to_3x3() @ Vector((-1, 0, 0)))
        if not hit:
            raise ValueError("Jetway seal falls outside the fuselage")
        vertices.extend([world @ loc + Vector((0.002, 0, 0)), p - Vector((0.99, 0, 0))])
        a, b = 2 * i, 2 * ((i + 1) % 80)
        faces.append((a, a + 1, b + 1, b))
    mesh("Flexible seal", vertices, faces, material, smooth=True)


def jetway(site, door):
    white = mat("e4e2db", 0.19, 0.394, 4)
    glass = mat("164856", 0.61, 0.186)
    graphite = mat("343c3b", 0.38, 0.38)
    signal = mat("fabf29", 0.08, 0.34)

    def span(a, b, w, windows):
        p = Vector(a)
        v = Vector(b) - p
        obj = pivot(
            "Passenger bridge",
            p,
            rot=(0, -atan2(v.z, hypot(v.x, v.y)), atan2(v.y, v.x)),
        )
        length = v.length
        box("Torsion frame", (length / 2, 0, 0), (length, w, 2.65), white, obj, 0.052)
        for side in [-1, 1]:
            box(
                "Sill",
                (length / 2, w * side * 0.51, -1.04),
                (length, 0.1, 0.18),
                silver,
                obj,
            )
            if not windows:
                for i in (0, 1):
                    box(
                        "Slide runner",
                        (length / 2, w * side * 0.512, 0.77 - i * 1.43),
                        (length, 0.1, 0.13),
                        graphite,
                        obj,
                    )
                for k in range(3):
                    box(
                        "Sliding sleeve",
                        (0.09 + k * 0.09, w * side * 0.514, 0),
                        (0.065, 0.12, 2.62),
                        steel,
                        obj,
                    )
                line(
                    "Service cable",
                    [
                        (length * u, w * side * 0.523, -1.12 - 0.92 * sin(pi * u))
                        for u in (0, 0.125, 0.25, 0.375, 0.5, 0.625, 0.75, 0.875, 1)
                    ],
                    0.047,
                    rubber,
                    obj,
                )
                box(
                    "Hatch",
                    (length * 0.56, w * side * 0.522, 0.13),
                    (0.84, 0.041, 0.91),
                    steel,
                    obj,
                )
            if windows:
                box(
                    "Smoke glazing",
                    (length / 2, w * side * 0.504, 0.1),
                    (length - 0.21, 0.11, 1.42),
                    glass,
                    obj,
                )
            for j in range(max(1, int(length / 1.38))):
                box(
                    "Bay",
                    (j * 1.38 + 0.38, w * side * 0.526, 0.1),
                    (0.083, 0.104, 2.3),
                    white if windows else steel,
                    obj,
                )
        for j in range(int(length / 0.73)):
            box("Ridge", (j * 0.73, 0, 1.34), (0.047, w, 0.04), steel, obj)
        return obj

    hub_y = site["profile"]["assumptions"]["pivot_height_m"] + 1.25
    for way in [
        site["profile"]["features"]["bridge"],
        *site["profile"]["features"]["adjacent_bridges"],
    ]:
        if way not in site["geometry"]:
            continue
        pts = site["geometry"][way]["points"]
        main = way == site["profile"]["features"]["bridge"]
        if main or pts[-1][1] < 0:
            pts = pts[::-1]
        pts = pts[:3] if not main else pts
        for a, b in pairwise(pts):
            span((*a, hub_y), (*b, hub_y), 3.52, True)
        x, y = pts[-1]
        cyl("Rotunda", (x, y, hub_y), 2.6, 3.11, white)
        cyl("Turntable", (x, y, hub_y), 2.64, 1.45, glass)
        cyl("Pier", (x, y, 2.8), 0.68, 5.6, concrete_color())
        box("Gate enamel", (x, y + 2.61, hub_y), (3.4, 0.2, 1.85), signal)
        if main:
            inscription(
                "Gate number",
                site["profile"]["reference"]["gate"],
                (x, y + 2.73, hub_y),
                (pi / 2, 0, pi),
                1.21,
                dark,
            )
        target = Vector(door if main else site.get('door_targets', {}).get(way, (x - 12, y + 8, 4.4)))
        a = Vector((x, y, hub_y))
        b = target + Vector((1.18, 0, 0.02))
        for j in range(3):
            span(a.lerp(b, j / 3), a.lerp(b, (j + 1) / 3), 3.03 - 0.14 * j, False)
        v = a.lerp(b, 0.78)
        mast = pivot("Lift bogie", (v.x, v.y, 0), rot=(0, 0, atan2(b.y - y, b.x - x)))
        for side in [-1, 1]:
            cyl("Hydraulic jack", (0, side * 1.29, 1.55), 0.158, 2.19, signal, mast)
            cyl("Piston", (0, side * 1.29, 2.95), 0.102, 1.56, silver, mast)
            for k in [-1, 1]:
                cyl(
                    "Tyre",
                    (0.43 * k, side * 1.24, 0.411),
                    0.41,
                    0.36,
                    rubber,
                    mast,
                    (pi / 2, 0, 0),
                    24,
                    0.04,
                )
        box("Yoke", (0, 0, 0.64), (1.92, 3.02, 0.39), graphite, mast, 0.053)
        box("Cabin hood", b, (2.25, 3.02, 2.75), white, r=0.21)
        for k in range(8):
            box(
                "Bellows",
                (b.x - 1.04 + k * 0.104, b.y, b.z),
                (0.132, 2.91 + 0.11 * (k % 2), 2.69 + 0.09 * (k % 2)),
                graphite,
                r=0.062,
            )
        if main:
            canopy(b, graphite)
            for side in (-1, 1):
                cyl("Pivot flange", (0, side * 1.29, 2.59), 0.21, 0.173, steel, mast)
                line(
                    "Hydraulic hose",
                    [
                        (0, side * 1.47, 3.13),
                        (0.3, side * 1.6, 1.76),
                        (0.2, side * 1.57, 0.84),
                        (0, side * 1.2, 0.76),
                    ],
                    0.044,
                    rubber,
                    mast,
                )
            line(
                "Air duct",
                [
                    a.lerp(b, u)
                    - Vector((0, 0, 1.56 + 0.54 * sin((u - 0.51) * pi / 0.33)))
                    for u in [0.51 + 0.33 * j / 24 for j in range(25)]
                ],
                0.17,
                signal,
            )
            for j in range(20):
                box(
                    "Tread",
                    (v.x + 0.28 * j, v.y - 2.44, 0.13 + 0.18 * j),
                    (0.32, 1.05, 0.091),
                    steel,
                )
            for dy in (-2.94, -1.92):
                beam(
                    "Guard",
                    (v.x, v.y + dy, 1.07),
                    (v.x + 5.6, v.y + dy, 4.64),
                    0.051,
                    signal,
                )
                beam(
                    "Stringer",
                    (v.x, v.y + dy, 0.03),
                    (v.x + 5.6, v.y + dy, 3.61),
                    0.091,
                    steel,
                )
                for j in (0, 5, 10, 15, 19):
                    beam(
                        "Upright",
                        (v.x + 0.28 * j, v.y + dy, 0.18 * j),
                        (v.x + 0.28 * j, v.y + dy, 1.05 + 0.18 * j),
                        0.042,
                        steel,
                    )
            box("Landing", (v.x + 5.56, v.y - 1.63, 3.61), (1.1, 2.72, 0.14), steel)
            for k in range(2):
                mount = a.lerp(b, 0.53 + k * 0.085)
                box(
                    "Conditioner",
                    mount + Vector((0, 0, 1.61)),
                    (1.75, 1.49, 0.66),
                    white,
                )
                cyl(
                    "Impeller grille",
                    mount + Vector((0, 0, 1.951)),
                    0.57,
                    0.045,
                    graphite,
                )
    return list(Vector(door))


def concrete_color():
    return mat("a8a093", 0.08, 0.62, 3)


def operations(site, end):
    import apron
    import ground

    white = mat("ecebe2", 0.17, 0.37)
    orange = mat("ed6c12", 0.04, 0.47)
    yellow = mat("f9ba24")
    black = mat("2c3030")
    windows = mat("253843", 0.45, 0.13)
    x, y = site["stand"]
    for a, b in [
        (-7, -5),
        (7, -5),
        (19, 20),
        (-19, 20),
        (-5, 37),
        (5, 37),
        (-16, -8),
        (16, -8),
    ]:
        p = pivot("Safety cone", (x + a, y + b, 0))
        box("Base", (0, 0, 0.041), (0.5, 0.5, 0.081), black, p, 0.015)
        loft("Cone", [(0.071, 0.196, 0.196), (0.773, 0.031, 0.031)], orange, p, 18)
        loft("Reflector", [(0.39, 0.128, 0.128), (0.539, 0.096, 0.096)], white, p, 18)

    def truck(name, position, heading, travel):
        body = pivot(name, position, rot=(0, 0, heading))
        apron.lift_truck(body, extended=name == "Catering lift")
        if travel:
            wheels = [(o, 0.425) for o in body.children if o.name.startswith("Axle")]
            apron.roll(body, wheels, travel, end, ramp=0.145)
        return body

    truck("Service road", (-4, 5.47, -0.007), 0, 26)
    truck("Catering lift", (x - 9.5, y + 30, 0), 0.62, 0)
    apron.generator(x - 6.2, y - 5.8)
    apron.loader(x - 8.8, y + 6.1, 0.21)
    apron.loader(x + 15, y + 30, 2.9)
    for px, py in site["neighbors"]:
        apron.generator(px - 7, py - 4.8)
        apron.loader(px - 10.1, py + 8.2, 0.42)

    def train(label, p, travel, carts):
        root = pivot(label, p)
        wheels = []
        apron.fittings(root, 0.64, 0.795, 2.034, -1.68, 1.68)
        box(
            "Electric tug chassis", (0, 0, 0.55), (3.35, 1.83, 0.61), white, root, 0.126
        )
        box("Tow deck", (-0.85, 0, 0.94), (1.54, 1.71, 0.43), yellow, root, 0.1)
        box("Cab", (0.671, 0, 1.255), (1.34, 1.57, 1.22), windows, root, 0.137)
        box("Sun visor", (0.66, 0, 1.951), (1.5, 1.76, 0.154), white, root, 0.036)
        for s in (-1, 1):
            for a in [0.056, 1.268]:
                box("Stile", (a, s * 0.781, 1.42), (0.081, 0.095, 1), white, root)
            box(
                "Lamp",
                (1.68, s * 0.638, 0.532),
                (0.041, 0.321, 0.182),
                mat("ffedc2", glow=2),
                root,
            )
        for j in range(carts + 1):
            xx = -j * 3.44
            if j:
                box("Tow bar", (xx + 1.67, 0, 0.33), (1.32, 0.08, 0.08), steel, root)
                box("Dolly", (xx, 0, 0.518), (2.6, 1.69, 0.18), steel, root, 0.05)
                box(
                    "Cart curtain",
                    (xx, 0, 1.141),
                    (2.43, 1.57, 1.09),
                    mat(["384446", "64707a", "374350"][j - 1], 0, 0.78, 14),
                    root,
                    0.065,
                )
                box(
                    "Luggage cover",
                    (xx, 0, 1.79),
                    (2.61, 1.67, 0.13),
                    white,
                    root,
                    0.046,
                )
                for a in (-1.23, 0, 1.23):
                    for s in [-1, 1]:
                        box(
                            "Frame",
                            (xx + a, s * 0.81, 1.169),
                            (0.062, 0.076, 1.25),
                            silver,
                            root,
                        )
            r = 0.264 if j else 0.39
            for a in [-0.92, 0.92]:
                for s in [-1, 1]:
                    wheel = pivot("Hub", (xx + a, s * 0.826, r), root)
                    cyl(
                        "Pneumatic",
                        (0, 0, 0),
                        r,
                        0.229,
                        rubber,
                        wheel,
                        (pi / 2, 0, 0),
                        24,
                        0.031,
                    )
                    cyl(
                        "Brake",
                        (0, s * 0.12, 0),
                        r * 0.58,
                        0.04,
                        steel,
                        wheel,
                        (pi / 2, 0, 0),
                        24,
                    )
                    box(
                        "Wheel stud",
                        (r * 0.26, s * 0.146, 0),
                        (0.061, 0.025, 0.066),
                        dark,
                        wheel,
                    )
                    wheels.append((wheel, r))
        if travel:
            root.rotation_euler.z = pi if travel < 0 else 0
            apron.roll(root, wheels, abs(travel), end)
        return root

    train("Baggage convoy", (-3, 1.69, -0.007), -20, 3)
    # Cars stay on the remote return lane.
    for j in range(3):
        car = pivot("Apron patrol", (61 + j * 45, 110, -0.025))
        travel = 22 + j * 2.73
        ground.build(
            car,
            {
                "asset_id": "vehicle",
                "color": ["e4dccb", "c8c0ad", "d3dad6"][j],
                "metallic": 0.29,
                "roughness": 0.27,
                "scale": 1,
                "position": list(car.location),
            },
            lambda channel, t, default, j=j, travel=travel: (
                Vector((61 + j * 45 + travel * t * 24 / end, 110, -0.025))
                if channel == "location"
                else default
            ),
            24,
            end + 1,
        )
        apron.roll(
            car,
            [(o, 0.36) for o in car.children if o.name.startswith("Axle")],
            travel,
            end,
            yaw=0.042 * (j - 1),
            ramp=0.15,
        )
    train("Tow tractor", (x - 11, y - 7, 0), 0, 0)
    from human import build as person

    for i, (a, b, angle) in enumerate([(-14.5, 3, pi / 2), (17, 2, pi), (-21, 31, 0)]):
        identity = {
            "id": f"crew{i}",
            "height": 1.73 + i * 0.05,
            "build": 1 + i * 0.04,
            "wardrobe": "workwear",
            "coat": ("f6b12d", "ea6526", "d3e753")[i],
            "skin": "995f45",
            "hat": False,
            "helmet": True,
            "badge": True,
            "persona": {
                "skeleton": "Atlas-1",
                "body": "neutral",
                "version": 1,
                "collection": "industrial",
                "trousers": "233542",
                "hair": "none",
                "accessories": ["helmet", "badge"],
            },
        }
        path = {
            "position": [x + a, y + b, 0],
            "rotation": [0, 0, angle],
            "id": identity["id"],
            "airside": True,
            "asset_id": identity["id"],
            "animation": "walk",
        }
        job = {
            "scene": {
                "film": {"type": "study"},
                "actions": [
                    {
                        "start": i * 0.42,
                        "end": 5,
                        "kind": "walk",
                        "distance": 5.7 - i * 0.53,
                        "blend": 0.34,
                        "target": identity["id"],
                    }
                ],
                "tracks": [],
            },
            "characters": {identity["id"]: identity},
        }
        person(
            pivot(identity["id"]),
            path,
            job,
            lambda channel, t, default: Vector(default),
            24,
            end + 1,
        )
    # Cabins and service equipment for the adjacent stands stay clear of lead-ins.
    for px, py in site["neighbors"]:
        truck("Catering", (px - 10, py + 29, 0), -0.4, 0)
        train("Tug", (px - 12, py - 8, 0), 0, 2)
    for j in range(3):
        xx = x - 22 + j * 1.93
        for yy in [16, 19]:
            box("Roll cage", (xx, yy, 1.018), (1.694, 2.28, 1.744), silver, r=0.119)
            box("Container tarp", (xx, yy + 1.133, 1.05), (1.506, 0.025, 1.52), windows)
            box("Dolly", (xx, yy, 0.182), (1.78, 2.38, 0.112), steel)
            for side in (-1, 1):
                for delta in (-0.85, 0.85):
                    cyl(
                        "Caster",
                        (xx + side * 0.77, yy + delta, 0.111),
                        0.111,
                        0.122,
                        rubber,
                        rot=(0, pi / 2, 0),
                        n=14,
                    )
                box(
                    "Container edge",
                    (xx + side * 0.801, yy + 1.135, 1.078),
                    (0.076, 0.068, 1.584),
                    steel,
                )
                beam(
                    "Webbing",
                    (xx + 0.66 * side, yy + 1.171, 0.337),
                    (xx - 0.66 * side, yy + 1.171, 1.796),
                    0.021,
                    orange,
                    n=6,
                )
            box(
                "Manifest pouch",
                (xx - 0.514, yy + 1.17, 1.286),
                (0.27, 0.041, 0.31),
                white,
            )
    # Temporary illumination masts outside the stand envelope.
    for xx in (52, 136, 225, 307):
        cyl("Apron light pole", (xx, 10, 10.7), 0.164, 21.4, steel, n=14)
        cyl("Pole base", (xx, 10, 1), 0.41, 2, concrete_color(), n=16)
        for h in (20.6, 21.29):
            box("Gantry", (xx, 10, h), (5.7, 0.36, 0.169), steel)
            for j in range(8):
                box(
                    "Flood housing",
                    (xx - 2.32 + j * 0.66, 10.2, h),
                    (0.587, 0.472, 0.501),
                    dark,
                    rot=(0.43, 0, 0),
                )
                box(
                    "Flood glass",
                    (xx - 2.32 + j * 0.66, 10.432, h + 0.086),
                    (0.544, 0.038, 0.428),
                    silver,
                    rot=(0.43, 0, 0),
                )


def daylight(site):
    cfg = site["profile"]["light"]
    v = Vector(site["sun"]["vector"])
    world = bpy.data.worlds.new("Daylight")
    scene.world = world
    world.use_nodes = True
    world.cycles.sampling_method = "AUTOMATIC"
    tree = world.node_tree
    sky = tree.nodes.new("ShaderNodeTexSky")
    sky.sky_type = "NISHITA"
    sky.sun_elevation = asin(v.z)
    sky.sun_rotation = atan2(v.x, v.y)
    sky.sun_disc = False
    sky.dust_density = 1.23
    bg = tree.nodes.get("Background")
    bg.inputs[1].default_value = cfg.get("sky_strength", 0.24)
    tree.links.new(sky.outputs[0], bg.inputs[0])
    light("Local solar direction", "SUN", v * 100, "ffdbad", cfg["strength"], 0.012)
    scene.view_settings.exposure = cfg["exposure"]
    scene.view_settings.look = "AgX - Medium High Contrast"
    for m in bpy.data.materials:
        if not m.use_nodes:
            continue
        t = m.node_tree
        bs = t.nodes.get("Principled BSDF")
        if not bs:
            continue
        if bs.inputs["Emission Strength"].default_value < 0.15:
            bs.inputs["Emission Strength"].default_value = 0
        if not cfg["haze"] or not m.get("distance_haze"):
            continue
        d = t.nodes.new("ShaderNodeCameraData")
        scale = t.nodes.new("ShaderNodeMath")
        scale.operation = "MULTIPLY"
        scale.inputs[1].default_value = -cfg["haze"]
        t.links.new(d.outputs["View Distance"], scale.inputs[0])
        e = t.nodes.new("ShaderNodeMath")
        e.operation = "EXPONENT"
        t.links.new(scale.outputs[0], e.inputs[0])
        haze = t.nodes.new("ShaderNodeEmission")
        haze.inputs[0].default_value = (0.65, 0.647, 0.63, 1)
        mix = t.nodes.new("ShaderNodeMixShader")
        t.links.new(e.outputs[0], mix.inputs[0])
        t.links.new(haze.outputs[0], mix.inputs[1])
        t.links.new(bs.outputs[0], mix.inputs[2])
        t.links.new(mix.outputs[0], t.nodes["Material Output"].inputs[0])


def camera(cfg, end):
    data = bpy.data.cameras.new("Apron approach")
    data.lens = cfg["lens"]
    data.clip_end = 15000
    data.dof.use_dof = True
    data.dof.aperture_fstop = cfg["aperture"]
    cam = add("Descent", data)
    scene.camera = cam
    eye = []
    for f in range(end + 1):
        t = f / end
        u = t * 0.64 + 0.36 * t * t * (3 - 2 * t)
        cam.location = (
            (1 - u) ** 2 * Vector(cfg["start"])
            + 2 * (1 - u) * u * Vector(cfg["control"])
            + u * u * Vector(cfg["end"])
        )
        aim(cam, cfg["aim"])
        data.dof.focus_distance = (cam.location - Vector(cfg["aim"])).length
        eye.append(list(cam.location))
        key(cam, f, "location", "rotation_euler")
        key(data.dof, f, "focus_distance")
    return cam, eye


def build(job):
    site = job["site"]
    profile = site["profile"]
    end = job["length"] - 1
    scene.cycles.use_denoising = True
    scene.cycles.denoising_prefilter = "ACCURATE"
    scene.cycles.use_light_tree = True
    scene.cycles.use_adaptive_sampling = job["settings"]["samples"] >= 12
    scene.cycles.adaptive_threshold = job["settings"].get("threshold", 0.035)
    scene.cycles.adaptive_min_samples = 4
    scene.cycles.max_bounces = 1 if scene["detail"] == "proxy" else 5
    scene.cycles.diffuse_bounces = 2
    scene.cycles.sample_clamp_indirect = 3
    scene.cycles.use_animated_seed = False
    scene.render.motion_blur_shutter = 0.39
    counts = surroundings(site)
    surface(site, job["maps"])
    concourse(site)
    x, y = site["stand"]
    p = (x, y - 4.09, 0)
    airframe("737-8 · study", p, profile["reference"]["registration"])
    socket = profile["assumptions"]["door_socket_m"]
    door = (
        x + socket[0],
        p[1] + socket[1],
        profile["assumptions"]["door_sill_m"] + socket[2],
    )
    other = airframe("Adjacent apron · illustrative", (0, 0, 0), "")
    group = bpy.data.collections.new("Illustrative fleet variant")
    for part in [other, *other.children_recursive]:
        group.objects.link(part)
        scene.collection.objects.unlink(part)
    distant = [
        min(v["points"], key=lambda p: p[1])
        for v in site["geometry"].values()
        if v["kind"] == "parking_position"
        and v.get("ref") in profile["assumptions"]["background_stands"]
    ]
    for px, py in [*site["neighbors"], *distant]:
        inst = pivot("Adjacent stand", (px, py - 4.09, 0))
        inst.instance_type = "COLLECTION"
        inst.instance_collection = group
        inst["classification"] = "Illustrative background aircraft"
    jetway(site, door)
    operations(site, end)
    cam, eye = camera(profile["camera"], end)
    daylight(site)
    scene.frame_set(0)
    scene["source"] = "OpenStreetMap contributors · ODbL 1.0. See provenance.json"
    scene["reconstruction"] = json.dumps(profile, ensure_ascii=False)
    # Record evaluated Blender settings, independently of the caller's intent.
    scene["generator"] = "airport_site/7.8B"
    scene["build_id"] = job["build_id"]
    scene["inputs_sha256"] = job["inputs_sha256"]
    audit = {
        "generator": scene["generator"],
        "build_id": scene["build_id"],
        "inputs_sha256": scene["inputs_sha256"],
        "blender": bpy.app.version_string,
        "render": {
            "size": [scene.render.resolution_x, scene.render.resolution_y],
            "percent": scene.render.resolution_percentage,
            "fps": scene.render.fps / scene.render.fps_base,
            "engine": scene.render.engine,
            "samples": scene.cycles.samples,
            "device": scene.cycles.device,
            "denoise": scene.cycles.use_denoising,
            "threshold": scene.cycles.adaptive_threshold,
            "motion_blur": scene.render.use_motion_blur,
            "detail": scene["detail"],
            "view_transform": scene.view_settings.view_transform,
        },
        "components": {
            label: sum(o.name.startswith(label) for o in scene.objects)
            for label in (
                "Window reveal",
                "Scissor jack",
                "Belt loader",
                "Fan axis",
                "Ear defender",
                "Hydraulic jack",
            )
        },
        "materials": sum(m.users > 0 for m in bpy.data.materials),
        "images": {
            im.name: list(im.size) for im in bpy.data.images if im.source == "FILE"
        },
        "lights": {
            obj.name: [obj.data.type, obj.data.energy, *obj.rotation_euler]
            for obj in scene.objects
            if obj.type == "LIGHT"
        },
        "camera": eye,
        "counts": counts,
        "objects": len(scene.objects),
        "door": door,
        "geometry": sum(len(m.polygons) for m in bpy.data.meshes),
        "textures": [
            im.name
            for im in bpy.data.images
            if im.source == "FILE" and (not im.size[0] or not im.size[1])
        ],
    }
    (Path(job["cache"]) / "stage.json").write_text(json.dumps(audit, indent=2))
    return cam
