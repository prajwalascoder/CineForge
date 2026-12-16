"""Metric component families for static studies and versioned library builds."""

from math import cos, pi, sin, tau
from random import Random

import bpy
from kit import ball, beam, box, cyl, light, mat, mesh, pivot, scene
from mathutils import Vector
from recipes import RECIPES

DARK = mat("28343b", 0.58, 0.32)
BRASS = mat("b98242", 0.8, 0.28)


def repeated(target, count, offset):
    """Keep the member editable, then instance along a measured Geometry Nodes line."""
    group = bpy.data.node_groups.new("Linear members", "GeometryNodeTree")
    for side in ("INPUT", "OUTPUT"):
        group.interface.new_socket(
            name="Geometry", in_out=side, socket_type="NodeSocketGeometry"
        )
    source = group.nodes.new("NodeGroupInput")
    dest = group.nodes.new("NodeGroupOutput")
    rail = group.nodes.new("GeometryNodeMeshLine")
    rail.inputs["Count"].default_value = count
    rail.inputs["Offset"].default_value = offset
    copies = group.nodes.new("GeometryNodeInstanceOnPoints")
    realize = group.nodes.new("GeometryNodeRealizeInstances")
    for i, node in enumerate((source, rail, copies, realize, dest)):
        node.location = (i * 210, 0 if i != 1 else 180)
    group.links.new(rail.outputs[0], copies.inputs["Points"])
    group.links.new(source.outputs[0], copies.inputs["Instance"])
    group.links.new(copies.outputs[0], realize.inputs[0])
    group.links.new(realize.outputs[0], dest.inputs[0])
    target.modifiers.new("Repeat members", "NODES").node_group = group


def bench(root, w, d, h, surface, rng, full):
    for x in (-w * 0.39, w * 0.39):
        for y in (-d * 0.36, d * 0.36):
            box(
                "Cast foot", (x, y, 0.25 * h), (0.065, 0.09, 0.5 * h), DARK, root, 0.012
            )
        box("Foot rail", (x, 0, 0.47 * h), (0.062, d * 0.95, 0.06), DARK, root, 0.007)
        box(
            "Upright",
            (x, d * 0.4, h * 0.72),
            (0.055, 0.047, h * 0.56),
            DARK,
            root,
            0.009,
        )
        if full:
            for j in range(5):
                cyl(
                    "Plug",
                    (x, d * (-0.415 + 0.17 * j), 0.56 * h),
                    0.009,
                    0.012,
                    BRASS,
                    root,
                    n=10,
                )
    seat = box(
        "Seat slat",
        (0, -d * 0.415, h * 0.53),
        (w, d * 0.15, 0.055 * h),
        surface,
        root,
        0.009,
    )
    repeated(seat, 5, (0, d * 0.17, 0))
    back = box(
        "Back slat",
        (0, d * 0.32, h * 0.67),
        (w, 0.055, 0.096 * h),
        surface,
        root,
        0.008,
    )
    repeated(back, 3, (0, 0, h * 0.14))


def wedge(root, x, y, base, inner, outer, depth, a, b, stone):
    pts = [
        (x + r * cos(t), y + dy, base + r * sin(t))
        for dy in (-depth / 2, depth / 2)
        for r, t in ((inner, a), (outer, a), (outer, b), (inner, b))
    ]
    faces = [(0, 1, 2, 3), (7, 6, 5, 4)] + [
        (j, j + 4, (j + 1) % 4 + 4, (j + 1) % 4) for j in range(4)
    ]
    o = mesh("Voussoir", pts, faces, stone, parent=root, bevel=0.009)
    uv = o.data.uv_layers.new(name="Stone")
    for i, loop in enumerate(uv.data):
        loop.uv = [(0, 0), (1, 0), (1, 1), (0, 1)][i % 4]


def spandrel(root, x, y, z, span, top, stone):
    # The infill rises from the extrados to the supporting course.
    line = (
        [(-span / 2, z)]
        + [
            (0.49 * span * cos(pi * i / 20), z + 0.49 * span * sin(pi * i / 20))
            for i in range(20, -1, -1)
        ]
        + [(span / 2, z)]
    )
    points = [
        (x + dx, y + dy, level)
        for dx, bottom in line
        for dy in (-span * 0.1, span * 0.1)
        for level in (bottom, top)
    ]
    faces = [(0, 1, 3, 2)]
    for i in range(len(line) - 1):
        a = i * 4
        for j, k in ((0, 1), (1, 3), (3, 2), (2, 0)):
            faces.append((a + j, a + 4 + j, a + 4 + k, a + k))
    end = len(points) - 4
    faces.append((end, end + 2, end + 3, end + 1))
    obj = mesh("Arch infill", points, faces, stone, parent=root)
    uv = obj.data.uv_layers.new(name="Ashlar")
    for i, loop in enumerate(uv.data):
        loop.uv = [(0, 0), (1, 0), (1, 1), (0, 1)][i % 4]


def arcade(root, w, d, h, surface, rng, full):
    bays = max(2, min(9, round(w / (0.72 * h))))
    span = w / (bays + 0.32)
    inner = span * 0.38
    base = h * 0.81 - span * 0.5
    stone = [
        surface,
        mat("b99771", grain=6),
        mat("aa845c", grain=5),
        mat("d6b88e", grain=5),
    ]
    box("Dressed stylobate", (0, 0, 0.08), (w, d, 0.16), stone[1], root, 0.02)
    for y in (-d * 0.37, d * 0.37):
        for i in range(bays + 1):
            x = (i - bays / 2) * span
            radius = span * 0.103
            cyl(
                "Moulded shaft",
                (x, y, (0.16 + base) / 2),
                radius,
                base - 0.16,
                surface,
                root,
                n=24,
                edge=0.018,
            )
            for z, r in (
                (0.24, 1.37),
                (0.38, 1.2),
                (base - 0.24, 1.09),
                (base - 0.12, 1.29),
            ):
                cyl(
                    "Carved collar",
                    (x, y, z),
                    radius * r,
                    0.135,
                    stone[1],
                    root,
                    n=28,
                    edge=0.012,
                )
            if full:
                for j in range(14):
                    a = j * tau / 14
                    cyl(
                        "Reed",
                        (x + radius * cos(a), y + radius * sin(a), base * 0.52),
                        0.028 * span,
                        0.75 * base,
                        surface,
                        root,
                        n=8,
                    )
            box(
                "Abacus",
                (x, y, base),
                (0.3 * span, 0.31 * span, 0.14),
                stone[3],
                root,
                0.015,
            )
            if i < bays:
                spandrel(root, x + span / 2, y, base, span, h * 0.82, surface)
                segments = 21 if full else 11
                for j in range(segments):
                    wedge(
                        root,
                        x + span / 2,
                        y,
                        base,
                        inner,
                        span * 0.498,
                        span * 0.24,
                        (j + 0.01) * pi / segments,
                        (j + 0.99) * pi / segments,
                        rng.choice(stone) if rng.random() < 0.42 else surface,
                    )
            box(
                "Transverse beam",
                (x, 0, h * 0.855),
                (0.25 * span, 0.82 * d, 0.11 * h),
                stone[2],
                root,
                0.02,
            )
        box(
            "Architrave",
            (0, y, h * 0.86),
            (w * 0.99, 0.3 * span, h * 0.12),
            surface,
            root,
            0.02,
        )
        if full:
            n = bays * 14
            block = box(
                "Dentil",
                (-w * 0.49, y, h * 0.939),
                (0.67 * w / n, 0.33 * span, h * 0.04),
                stone[3],
                root,
                0.008,
            )
            repeated(block, n, (w * 0.98 / n, 0, 0))
    box("Cornice", (0, 0, h * 0.975), (w, d, h * 0.05), stone[1], root, 0.025)


def tower(root, w, d, h, surface, rng, full):
    floors = max(2, min(30, round(h / 3.3)))
    step = h / (floors + 0.5)
    box(
        "Service core",
        (0, 0, 0.48 * h),
        (0.58 * w, 0.56 * d, h * 0.96),
        mat("354247", grain=2),
        root,
    )
    slab = box(
        "Post-tensioned slab",
        (0, 0, 0.11),
        (w, d, 0.22),
        mat("b9b7ad", grain=6),
        root,
        0.024,
    )
    repeated(slab, floors + 1, (0, 0, step))
    trim = mat("8d9694", 0.68, 0.28)
    blinds = mat("b59362", 0.26, 0.29)
    for axis in (0, 1):
        width, depth = (w, d) if not axis else (d, w)
        for side in (-1, 1):
            face = pivot("Curtain wall", parent=root)
            face.rotation_euler.z = axis * pi / 2
            bays = max(3, min(24, round(width / 1.7)))
            pitch = (width - 0.26) / bays
            y = side * (depth * 0.5 - 0.13)
            box(
                "Glazing",
                (0, y, step * floors / 2),
                (width - 0.24, 0.055, step * floors),
                surface,
                face,
            )
            post = box(
                "Vertical fins",
                (-bays * pitch / 2, y, 0.5 * step * floors),
                (0.085, 0.23, step * floors),
                trim,
                face,
            )
            repeated(post, bays + 1, (pitch, 0, 0))
            for j in range(floors):
                box(
                    "Spandrel",
                    (0, y + 0.06 * side, step * (j + 0.88)),
                    (width - 0.25, 0.08, 0.24 * step),
                    DARK,
                    face,
                )
                if full:
                    for k in range(bays):
                        if rng.random() < 0.23:
                            box(
                                "Solar screen",
                                (
                                    (k + 0.5 - bays / 2) * pitch,
                                    y + 0.052 * side,
                                    step * (j + 0.57),
                                ),
                                (0.86 * pitch, 0.027, 0.33 * step),
                                blinds,
                                face,
                            )
    for x in (-0.22 * w, 0, 0.22 * w):
        box(
            "Rooftop air handler",
            (x, 0, h - 0.65),
            (0.16 * w, 0.43 * d, 1.3),
            trim,
            root,
            0.052,
        )
        for y in (-0.1 * d, 0.1 * d):
            cyl("Exhaust fan", (x, y, h), min(w, d) * 0.054, 0.085, DARK, root, n=18)
    box(
        "Entrance canopy",
        (0, -0.55 * d, step * 0.83),
        (0.42 * w, d * 0.23, 0.15),
        trim,
        root,
        0.026,
    )


def bridge(root, w, d, h, surface, rng, full):
    height = h * 0.74
    asphalt = mat("323a42", grain=24)
    yellow = mat("f5ce74")
    box("Deck", (0, 0, height - 0.21), (w, d, 0.4), surface, root, 0.035)
    box("Wearing course", (0, 0, height), (w, d * 0.88, 0.085), asphalt, root, 0.008)
    length = w / round(w / 2.6)
    mark = box(
        "Lane marking",
        (-w / 2 + length / 2, 0, height + 0.044),
        (0.55 * length, 0.095, 0.005),
        yellow,
        root,
    )
    repeated(mark, round(w / length), (length, 0, 0))
    for side in (-1, 1):
        box(
            "Abutment",
            (side * w * 0.475, 0, (height - 0.4) / 2),
            (0.05 * w, d * 0.98, height - 0.4),
            surface,
            root,
            0.04,
        )
        y = d * 0.46 * side
        box("Parapet", (0, y, height + 0.15), (w, 0.32, 0.43), surface, root, 0.02)
        post = box(
            "Stanchion",
            (-0.49 * w, y, (height + h) / 2),
            (0.07, 0.08, h - height),
            DARK,
            root,
        )
        count = round(w / 1.5)
        repeated(post, count + 1, (w * 0.98 / count, 0, 0))
        for z in (0.53, 0.96):
            box(
                "Rail",
                (0, y, height + (h - height) * z),
                (w, 0.12, 0.08),
                DARK,
                root,
                0.01,
            )
        for x in (-w * 0.42, w * 0.42):
            box(
                "Bearing pedestal",
                (x, side * d * 0.29, (height - 0.4) / 2),
                (0.085 * w, 0.22 * d, height - 0.4),
                surface,
                root,
                0.07,
            )
        if full:
            for j in range(4):
                box(
                    "Longitudinal girder",
                    (0, side * d * (0.06 + j * 0.1), height - 0.69),
                    (0.96 * w, 0.24, 0.62),
                    DARK,
                    root,
                    0.025,
                )


def helix(root, w, d, h, surface, rng, full):
    # Didactic base pairs, deliberately enlarged and without sequence claims.
    count = 22
    bases = [
        (mat("e97836", 0.2, 0.29), mat("30bb9e", 0.2, 0.25)),
        (mat("f1ba49", 0.3, 0.26), mat("9669de", 0.2, 0.34)),
    ]
    prev = {}
    for i in range(count):
        angle = i * tau / 10.5
        z = 0.12 + i * (h - 0.24) / (count - 1)
        colors = rng.choice(bases)
        for side, backbone, base in zip(
            (-1, 1), (surface, mat("db5660", 0.46, 0.22)), colors
        ):
            pos = Vector(
                (side * w * 0.43 * cos(angle), side * d * 0.43 * sin(angle), z)
            )
            ball("Phosphate", pos, (0.145,) * 3, backbone, root, n=20 if full else 12)
            if side in prev:
                beam("Sugar backbone", prev[side], pos, 0.077, backbone, root, n=16)
            prev[side] = pos
            near = Vector((0, 0, z)).lerp(pos, 0.065)
            beam("Base pair", near, pos, 0.075, base, root)
            if full:
                ball("Hydrogen bond", near, (0.079,) * 3, base, root, n=12)


BUILD = {
    "cf_bench": bench,
    "cf_bridge": bridge,
    "cf_arcade": arcade,
    "cf_tower": tower,
    "cf_helix": helix,
}


def build(asset, root, sample, fps, length, obj):
    params = RECIPES[asset].validate(obj.get("parameters", {}))
    w, d, h = (params[k + "_cm"] / 100 for k in ("width", "depth", "height"))
    metal, rough, grain = (
        (0, 0.72, 5),
        (0, 0.51, -1),
        (0, 0.8, 11),
        (0.7, 0.27, 0),
        (0.51, 0.12, 0),
    )[params["finish"]]
    surface = mat(obj["color"], metal, rough, grain)
    frame = pivot("Metric envelope", parent=root)
    if asset == "cf_suite":
        from rooms import suite

        generator = suite
    else:
        generator = BUILD[asset]
    generator(frame, w, d, h, surface, Random(params["seed"]), bool(params["detail"]))
    # Measure evaluated modifiers in local space, including nested rotated members.
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    inv = frame.matrix_world.inverted()
    points = []
    for child in frame.children_recursive:
        if child.type == "MESH":
            ev = child.evaluated_get(deps)
            basis = inv @ ev.matrix_world
            points.extend(basis @ Vector(corner) for corner in ev.bound_box)
    low, high = [
        Vector(tuple(op(p[k] for p in points) for k in range(3))) for op in (min, max)
    ]
    frame.scale = tuple(v / span for v, span in zip((w, d, h), high - low))
    frame.location = (
        -Vector(((low.x + high.x) / 2, (low.y + high.y) / 2, low.z)) * frame.scale
    )
    root["collision_half_extents_m"] = (w / 2, d / 2, h / 2)
    return (0, 0, h / 2), max(w, d, h) * 2.45


def environment(s, power):
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 3
    scene.cycles.diffuse_bounces = 1
    if s["environment"]["preset"] == "exhibit":
        scene.world.node_tree.nodes["Background"].inputs[1].default_value = 0.08
        light("Soft key", "AREA", (3, -4, 8), "fff4de", 910 * power, 4, (0, 0, 3))
        light("Specimen rim", "AREA", (-3, 4, 5), "67bcfa", 1350 * power, 3, (0, 0, 3))
        # Continuous environment beyond the full orbit, with no backdrop edge.
        tree = scene.world.node_tree
        base = tree.nodes["Background"].inputs[0]
        for connection in list(base.links):
            tree.links.remove(connection)
        base.default_value = (0.044, 0.132, 0.255, 1)
        return
    light("Afternoon", "SUN", (-4, -6, 6), "ffe4bc", 3.3 * power, 0.04)
    scene.world.node_tree.nodes["Background"].inputs[1].default_value = 0.36 * power
    streets(s, Random(s["seed"]))


def streets(s, rng):
    """Ground modules share an absolute grid. Reserve footprints before scattering."""
    from math import radians

    from landscape import ridges, stand

    subjects = s["world"]["objects"]
    paved = mat("b3aaa0", grain=5)
    grade = mat("6a7055", grain=6)
    trim = mat("b6b2a6", rough=0.63, grain=12)
    blocks = any(item["subject"] == "tower" for item in subjects)
    bounds = []
    for item in subjects:
        x, y, _ = item["position"]
        w, d, _ = item["dimensions"]
        a = radians(item["yaw"])
        dx, dy = (
            (abs(w * cos(a)) + abs(d * sin(a))) / 2,
            (abs(d * cos(a)) + abs(w * sin(a))) / 2,
        )
        bounds.append((x - dx, y - dy, x + dx, y + dy))
    crossings = [o for o in subjects if o["subject"] == "bridge"]
    shore = s["world"].get("shore") if not crossings else None

    def channel(x, y, r):
        for item in crossings:
            center_x, center_y, _ = item["position"]
            angle = radians(item["yaw"])
            if (
                abs((x - center_x) * cos(angle) + (y - center_y) * sin(angle))
                < item["dimensions"][0] * 0.4 + r
            ):
                return True
        return False

    left = min(b[0] for b in bounds)
    right = max(b[2] for b in bounds)
    back = max(b[3] for b in bounds)
    front = min(b[1] for b in bounds)
    cx = (left + right) / 2
    box(
        "District ground",
        (cx, back, -0.39),
        (max(900, right - left + 300), max(900, back - front + 300), 0.5),
        grade,
    )
    if shore:
        from banks import bank, banks

        v, f = banks(shore, cx, back, s["seed"], scene["detail"] == "full")
        water = mesh(
            shore.title() + " surface",
            v,
            f,
            mat("376177", 0.21, 0.19, 2.4),
            smooth=True,
        )
        uv = water.data.uv_layers.new(name="World")
        for loop in water.data.loops:
            uv.data[loop.index].uv = tuple(
                value / 6 for value in v[loop.vertex_index][:2]
            )
        for _ in range(200):
            x = rng.uniform(-32, 32)
            y = (
                back + bank(shore, x - cx, s["seed"])[0]
                if shore != "lake"
                else back + bank(shore, x, s["seed"])[0]
            )
            radius = rng.uniform(0.045, 0.25)
            ball(
                "River stone",
                (cx + x if shore == "lake" else x, y - 0.09, -0.05),
                (radius, 0.84 * radius, 0.59 * radius),
                mat("787261", grain=8),
                n=8,
            )

    def clear(x, y, r):
        if shore and (shore != "lake" or abs(x - cx) < 34 + r):
            lo, hi = bank(shore, x - cx, s["seed"])
            if back + lo - r < y < back + hi + r:
                return False
        return not channel(x, y, r) and all(
            x + r < a or y + r < b or x - r > c or y - r > d for a, b, c, d in bounds
        )

    for item in subjects:
        x, y, _ = item["position"]
        w, d, _ = item["dimensions"]
        root = pivot("Site " + item["id"], (x, y, 0))
        root.rotation_euler.z = radians(item["yaw"])
        if item["subject"] == "bridge":
            # Extend the crossing to the two embankments along the local road axis.
            level = item["dimensions"][2] * 0.74 + item["position"][2]
            water = mat("2b5261", 0.45, 0.19, 1.8)
            box("River", (0, 0, -0.085), (w * 0.77, 460, 0.1), water, root)
            for sign in (-1, 1):
                box(
                    "Revetment",
                    (sign * w * 0.39, 0, 0),
                    (0.32, 460, 0.36),
                    trim,
                    root,
                    0.022,
                )
                # A sloping approach is allowed only on an unoccupied strip.
                angle = root.rotation_euler.z

                def available(t, sign=sign, w=w, x=x, y=y, angle=angle, item=item, d=d):
                    along = sign * (w / 2 + t)
                    test_x, test_y = x + along * cos(angle), y + along * sin(angle)
                    return all(
                        other is item
                        or test_x + d / 2 < xl
                        or test_y + d / 2 < yl
                        or test_x - d / 2 > xr
                        or test_y - d / 2 > yr
                        for other, (xl, yl, xr, yr) in zip(subjects, bounds)
                    )

                if all(available(t) for t in range(0, 62, 2)):
                    start = sign * w / 2
                    end = sign * (w / 2 + 60)
                    # Sloped retaining walls follow the deck continuously.
                    vertices = [
                        (a, y, z)
                        for y in (-d / 2, d / 2)
                        for a, z in (
                            (start, -0.16),
                            (end, -0.16),
                            (end, -0.005),
                            (start, level - 0.005),
                        )
                    ]
                    faces = [(0, 1, 2, 3), (7, 6, 5, 4)] + [
                        (j, j + 4, (j + 1) % 4 + 4, (j + 1) % 4) for j in range(4)
                    ]
                    abutment = mesh(
                        "Approach foundation",
                        vertices,
                        faces if sign > 0 else [f[::-1] for f in faces],
                        paved,
                        parent=root,
                    )
                    uv = abutment.data.uv_layers.new(name="Revetment")
                    for index, coord in enumerate(uv.data):
                        coord.uv = ((0, 0), (1, 0), (1, 1), (0, 1))[index % 4]
                    for idx in range(20):
                        dist = 1.5 + 3 * idx
                        pos = sign * (w / 2 + dist)
                        height = 0.045 + level * (1 - dist / 60)
                        tilt = (0, sign * level / 60, 0)
                        box(
                            "Ramp",
                            (pos, 0, height),
                            (3.04, d * 0.88, 0.085),
                            mat("323a42", grain=24),
                            root,
                            rot=tilt,
                        )
                        box(
                            "Lane dash",
                            (pos, 0, height + 0.045),
                            (1.5, 0.1, 0.006),
                            mat("f5ce74"),
                            root,
                            rot=tilt,
                        )
                        for side in (-1, 1):
                            box(
                                "Crash wall",
                                (pos, side * d * 0.467, height + 0.24),
                                (3.04, d * 0.064, 0.57),
                                trim,
                                root,
                                rot=tilt,
                            )
                        if idx % 4 == 0:
                            pole_y = sign * d * 0.46
                            cyl(
                                "Approach lighting",
                                (pos, pole_y, height + 2.5),
                                0.066,
                                5,
                                DARK,
                                root,
                                n=12,
                            )
                            beam(
                                "Lamp outreach",
                                (pos, pole_y, height + 4.9),
                                (pos, pole_y - sign, height + 5.15),
                                0.055,
                                DARK,
                                root,
                            )
                            box(
                                "Road lantern",
                                (pos, pole_y - sign, height + 5.15),
                                (0.32, 0.83, 0.16),
                                trim,
                                root,
                                0.03,
                            )
                for k in range(26):
                    box(
                        "Quay stone",
                        (sign * w * 0.392, (k - 13) * 3, 0.25),
                        (0.48, 2.94, 0.16),
                        paved,
                        root,
                        0.012,
                    )
            continue
        box("Plaza", (0, 0, -0.09), (w + 1.4, d + 1.4, 0.17), paved, root)
        for side in (-1, 1):
            box(
                "Plaza trim",
                (0, side * (d + 0.95) / 2, -0.04),
                (w + 1.4, 0.23, 0.08),
                trim,
                root,
                0.01,
            )
        if item["subject"] == "connected rooms":
            for v in (-0.3, 0, 0.3):
                point = root.location + root.rotation_euler.to_matrix() @ Vector(
                    (0, d * v, item["dimensions"][2] - 0.48)
                )
                light(
                    "Ceiling practical",
                    "AREA",
                    point,
                    "ffe2b5",
                    155,
                    1.2,
                    point - Vector((0, 0, 2)),
                )
        if item["subject"] == "arcade":
            n = min(85, max(10, round(w / 0.8)))
            for i in range(n):
                for j in range(5):
                    box(
                        "Cut limestone paving",
                        (-w / 2 + (i + 0.5) * w / n, -d / 2 - 0.3 - j * 0.56, -0.051),
                        (w / n - 0.018, 0.54, 0.1),
                        mat(rng.choice(("bca477", "bea57d", "aa936e")), grain=6),
                        root,
                        0.009,
                    )
    if blocks and not crossings:
        road = front - 5
        box(
            "Surface street",
            (cx, road, -0.092),
            (220, 7, 0.14),
            mat("414449", grain=22),
        )
        for side in (-1, 1):
            box("Curb", (cx, road + side * 3.45, 0.005), (220, 0.16, 0.25), trim)
            box("Walkway", (cx, road + side * 4.2, -0.012), (220, 1.4, 0.22), paved)
            for x in range(-60, 61, 12):
                y = road + side * 3.78
                cyl("Light standard", (cx + x, y, 2.35), 0.058, 4.7, DARK, n=10)
                beam(
                    "Light arm",
                    (cx + x, y, 4.62),
                    (cx + x, y - side, 4.88),
                    0.052,
                    DARK,
                )
                box(
                    "Road lantern",
                    (cx + x, y - side, 4.88),
                    (0.36, 0.72, 0.13),
                    trim,
                    r=0.04,
                )
        for i in range(-25, 26):
            box("Paint stripe", (cx + 4 * i, road, 0), (1.9, 0.085, 0.009), trim)
    if blocks:
        for row in range(3):
            for col in range(-7, 8):
                x, y = cx + col * 14 + rng.uniform(-1, 1), back + 15 + row * 19
                if not clear(x, y, 9):
                    continue
                w, d, h = (
                    rng.uniform(8, 12),
                    rng.uniform(9, 14),
                    rng.uniform(8, 19) + row * 6,
                )
                wall = mat(
                    rng.choice(("606e74", "6d797f", "859397", "617481")), 0.37, 0.28
                )
                box("Neighbouring offices", (x, y, h / 2), (w, d, h), wall)
                floors = round(h / 3)
                mullion = mat(
                    rng.choice(("a48366", "71736e", "9f9e92", "ded8c8", "53473f")),
                    0.25,
                    0.42,
                )
                band = rng.uniform(0.32, 1.3)
                for j in range(1, floors + 1):
                    box(
                        "Ribbon facade",
                        (x, y, j * h / floors - band / 2),
                        (w + 0.2, d + 0.2, band),
                        mullion,
                    )
                pitch = rng.randint(4, 9)
                for j in range(pitch + 1):
                    box(
                        "Glazing bar",
                        (x + w * (j / pitch - 0.5), y - d * 0.5, h * 0.5),
                        (0.14, 0.24, h),
                        mullion,
                    )
                    box(
                        "Side fin",
                        (x, y + d * (j / pitch - 0.5), h * 0.5),
                        (w + 0.36, 0.12, h),
                        mullion,
                    )
                if rng.random() < 0.5:
                    box("Entrance", (x, y - d * 0.5, 1.55), (w * 0.55, 1.3, 3.1), DARK)
                box(
                    "Plant room",
                    (x + 0.6, y, h + 0.63),
                    (w * 0.44, d * 0.46, 1.3),
                    DARK,
                )
    elif shore != "coast":
        previous = set(scene.objects)
        ridges(rng, 190, False)
        for ob in set(scene.objects) - previous:
            ob.location.x += cx
            ob.location.y += back + (28 if shore else 9)
    # Nearest lens determines detail for an entire shot sequence to avoid popping.
    eyes = [
        Vector(pos)
        for shot in s["shots"]
        for pos in (shot["camera"]["position"], shot["camera"]["end_position"])
        if pos
    ]
    forest = {True: [], False: []}
    for _ in range(170):
        x, y = (
            rng.uniform(left - 50, right + 50),
            rng.uniform(back + 2, back + (12 if blocks else 43)),
        )
        if not clear(x, y, 2):
            continue
        near = any((eye - Vector((x, y, 0))).length < 48 for eye in eyes)
        forest[near].append((x, y, rng.uniform(2, 6 if blocks else 11)))
    for near, trees in forest.items():
        list(
            stand(rng, trees, full=near and scene["detail"] == "full", detail_depth=1e6)
        )
