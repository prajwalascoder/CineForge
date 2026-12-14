"""Independent dimensional kits. All transforms are local to the resolved entity."""

from math import cos, pi, sin, tau
from random import Random

from kit import (
    ball,
    beam,
    box,
    cyl,
    ivory,
    key,
    mat,
    mesh,
    navy,
    pivot,
    ring,
    rubber,
    scene,
    steel,
    zero,
)


def detailed():
    return scene["detail"] == "full"


def spacecraft(root, sample, fps, length, params):
    gold = mat("d59538", 0.7, 0.35, 12)
    cell = mat("204784", 0.32, 0.28)
    foil = mat("dfe7e6", 0.62, 0.28)
    axis = (0, pi / 2, 0)
    cyl("Instrument bus", zero, 0.42, 0.96, gold, root, axis, n=8)
    for i in (-1, 1):
        cyl("End frame", (i * 0.48, 0, 0), 0.46, 0.07, foil, root, axis, n=8)
        boom = pivot("Solar hinge", (0, i * 0.47, 0), root)
        beam("Panel spindle", (0, -i * 0.22, 0), (0, i * 0.48, 0), 0.055, steel, boom)
        for j in range(params["panels"]):
            y = i * (0.77 + j * 0.83)
            box("Panel frame", (0, y, 0), (1.25, 0.82, 0.055), foil, boom)
            for sign in (-1, 1):
                box(
                    "Cell blanket",
                    (0, y, 0.031 * sign),
                    (1.18, 0.75, 0.012),
                    cell,
                    boom,
                )
                for n in range(-2, 3):
                    box(
                        "Busbar",
                        (n * 0.197, y, 0.04 * sign),
                        (0.011, 0.75, 0.006),
                        steel,
                        boom,
                    )
        for f in range(0, length + 5, 5):
            boom.rotation_euler.x = 0.27 + 0.24 * sin(f / fps * 0.46)
            key(boom, f, "rotation_euler")
    for j in range(8):
        a = tau * j / 8
        box(
            "Insulation seam",
            (0, 0.413 * cos(a), 0.413 * sin(a)),
            (0.9, 0.03, 0.03),
            foil,
            root,
        )
    cyl("Sensor", (0.61, 0, 0), 0.26, 0.19, navy, root, axis)
    cyl("Optic", (0.71, 0, 0), 0.18, 0.022, mat("70eaf9", glow=1.4), root, axis)
    for i in (-1, 1):
        beam("Antenna", (-0.41, 0, 0.28), (-0.99, 0.26 * i, 0.8), 0.018, steel, root)
    ball("High gain dish", (-0.12, 0, 0.52), (0.45, 0.45, 0.115), ivory, root)
    cyl("Feed", (-0.12, 0, 0.72), 0.025, 0.35, gold, root)
    return zero, 11


def rocky(root):
    rng = Random(scene["seed"])
    n = 246 if detailed() else 156
    palette = [
        mat(v, grain=11.21)
        for v in ("513a39", "704742", "895748", "a46144", "bd7651", "d79665", "dae2df")
    ]
    verts = []
    faces = []
    depth = []
    for j in range(n // 2 + 1):
        b = pi * (j / n - 0.25) * 2
        for i in range(n):
            a = tau * (i + rng.uniform(-0.33, 0.33)) / n
            x, y, z = cos(a) * cos(b), sin(a) * cos(b), sin(b)
            h = (
                0.32 * sin(7 * x + 4 * z)
                + 0.21 * cos(11 * y - 2 * z)
                + 0.14 * cos(23 * x - 17 * z + 5 * y)
                + rng.uniform(-0.07, 0.07)
                + 0.07 * cos(47 * x - 40 * y + sin(18 * z))
            )
            d = 0.81 + 0.014 * h
            verts.append((x * d, y * d, z * d))
            if j < n // 2:
                k = j * n + i
                l = j * n + (i + 1) % n
                faces.append((k, l, l + n, k + n))
                depth.append(
                    6 if abs(z) > 0.945 + 0.08 * h else max(0, min(5, int(3.1 + h * 4)))
                )
    body = mesh("Continental crust", verts, faces, palette[0], parent=root, smooth=True)
    for material in palette[1:]:
        body.data.materials.append(material)
    for face, index in zip(body.data.polygons, depth, strict=True):
        face.material_index = index
    # A grazing-angle atmospheric rim for the Cycles path.
    for material in palette:
        t = material.node_tree
        facing = t.nodes.new("ShaderNodeLayerWeight")
        gain = t.nodes.new("ShaderNodeMath")
        gain.operation = "POWER"
        gain.inputs[1].default_value = 4
        t.links.new(facing.outputs["Facing"], gain.inputs[0])
        bs = t.nodes["Principled BSDF"]
        bs.inputs["Emission Color"].default_value = (0.2, 0.49, 1.0, 1.0)
        t.links.new(gain.outputs[0], bs.inputs["Emission Strength"])
    return zero, 6.2


def bands(root):
    holder = pivot("Ring inclination", parent=root)
    holder.rotation_euler = (0.27, 0.17, 0)
    for i in range(14):
        if i == 9:
            continue
        o = ring(
            "Ice band",
            0,
            1.11 + 0.046 * i,
            0.008,
            0.034,
            mat(("987555", "debf97", "af896f")[i % 3]),
            holder,
            n=100,
        )
        o.rotation_euler.y = pi / 2


def train(root, sample, fps, length, params):
    red = mat("c64029", 0.28, 0.32)
    white = mat("f4e9ce", 0.3, 0.38)
    glass = mat("142f40", 0.43, 0.16)
    lamp = mat("ffe0a9", glow=3)
    cars = params["cars"]
    start_x = sample("location", 0)[0] - root["travel_m"]
    for k in range(cars):
        body = pivot("Railcar", ((0.5 * (cars - 1) - k) * 11.8, 0, 0), root)
        box("Coach shell", (0, 0, 2.06), (11.38, 2.85, 2.66), white, body, 0.21)
        box("Roof", (0, 0, 3.4), (11.1, 2.8, 0.36), steel, body, 0.14)
        box("Sill", (0, 0, 1.11), (11.42, 2.88, 0.54), red, body, 0.075)
        box("Chassis", (0, 0, 0.72), (10.92, 2.46, 0.31), rubber, body)
        for x in (-2.4, 2.4):
            box("Roof vent", (x, 0, 3.67), (2.1, 1.7, 0.29), navy, body, 0.055)
            if detailed():
                for j in range(8):
                    box(
                        "Grille",
                        (x - 0.8 + j * 0.23, 0, 3.83),
                        (0.08, 1.55, 0.026),
                        steel,
                        body,
                    )
        if k:
            box("Gangway", (5.86, 0, 1.98), (0.56, 2, 2.25), rubber, body)
        else:
            box("Cab mask", (5.64, 0, 2.3), (0.27, 2.63, 1.58), red, body, 0.1)
            box("Windshield", (5.79, 0, 2.47), (0.06, 2.34, 1.01), glass, body, 0.026)
            for side in [-1, 1]:
                cyl(
                    "Headlamp",
                    (5.735, side * 0.96, 1.16),
                    0.145,
                    0.12,
                    lamp,
                    body,
                    (0, pi / 2, 0),
                )
        for side in [-1, 1]:
            box(
                "Window band", (0, side * 1.424, 2.34), (11.16, 0.055, 1.21), navy, body
            )
            for i in range(params["windows"]):
                w = 8.1 / params["windows"]
                x = (i + 0.5) * w - 4.05
                box(
                    "Window",
                    (x, side * 1.458, 2.35),
                    (w - 0.08, 0.04, 1),
                    glass,
                    body,
                    0.018,
                )
                box(
                    "Transom",
                    (x, side * 1.481, 2.59),
                    (w - 0.08, 0.02, 0.026),
                    steel,
                    body,
                )
            for x in (-4.82, 4.82):
                box(
                    "Sliding door",
                    (x, side * 1.46, 1.95),
                    (1.1, 0.083, 2.4),
                    red,
                    body,
                    0.04,
                )
                box(
                    "Door glass",
                    (x, side * 1.512, 2.39),
                    (0.66, 0.035, 0.84),
                    glass,
                    body,
                )
        for x in (-3.82, 3.82):
            box("Bogie", (x, 0, 0.57), (2.42, 1.96, 0.39), navy, body)
            for offset in (-0.79, 0.79):
                axle = pivot("Axle", (x + offset, 0, 0.46), body)
                for side in (-1, 1):
                    cyl(
                        "Tread",
                        (0, side * 0.75, 0),
                        0.46,
                        0.18,
                        rubber,
                        axle,
                        (pi / 2, 0, 0),
                        n=24,
                    )
                    cyl(
                        "Hub",
                        (0, side * 0.868, 0),
                        0.29,
                        0.072,
                        steel,
                        axle,
                        (pi / 2, 0, 0),
                        n=20,
                    )
                    box(
                        "Index",
                        (0, side * 0.91, 0.14),
                        (0.04, 0.016, 0.17),
                        ivory,
                        axle,
                    )
                for f in range(length):
                    axle.rotation_euler.y = (
                        sample("location", f / fps)[0] - start_x
                    ) / 0.46
                    key(axle, f, "rotation_euler")
    return (0, 0, 1.7), cars * 17


def house(root, width, floors, age, rng):
    stone = mat(
        rng.choice(("baa78c", "b49c7e", "aa988a", "c4b298")), grain=2 + age * 0.075
    )
    slate = mat(rng.choice(("603d34", "7b4632", "484b50", "884333")), grain=12)
    beamwood = mat("513326", grain=7)
    h = 2.58 * floors
    box("Masonry", (0, 0, h * 0.5), (width, 4, h), stone, root)
    box(
        "Foundation",
        (0, 0, 0.23),
        (width + 0.22, 4.22, 0.46),
        mat("75685c", grain=12),
        root,
    )
    for x in (-width * 0.48, 0, width * 0.48):
        if x:
            box("Corner post", (x, -2.02, h * 0.5), (0.16, 0.19, h), beamwood, root)
    for floor in range(floors):
        z = floor * 2.58
        box(
            "Bressummer",
            (0, -2.04, z + 2.48),
            (width + 0.08, 0.19, 0.2),
            beamwood,
            root,
        )
        for x in (-width * 0.31, 0, width * 0.31):
            door = not floor and not x
            box(
                "Door" if door else "Window recess",
                (x, -2.075, z + (1 if door else 1.51)),
                (1.08 if door else 0.9, 0.12, 2 if door else 1.19),
                beamwood,
                root,
            )
            if door:
                for j in (-1, 1):
                    box(
                        "Strap hinge",
                        (x, -2.148, 1 + j * 0.57),
                        (0.92, 0.03, 0.066),
                        rubber,
                        root,
                    )
                continue
            box(
                "Amber panes",
                (x, -2.146, z + 1.51),
                (0.73, 0.054, 1.02),
                mat("ffc57a", glow=0.85) if rng.random() > 0.48 else navy,
                root,
            )
            box("Mullion", (x, -2.18, z + 1.51), (0.065, 0.055, 1.12), beamwood, root)
            box("Crossbar", (x, -2.18, z + 1.56), (0.78, 0.055, 0.079), beamwood, root)
            box("Sill", (x, -2.17, z + 0.89), (1.06, 0.27, 0.12), stone, root)
            if floor and x:
                beam(
                    "Brace",
                    (x * 0.49, -2.07, z + 0.08),
                    (x * 0.1, -2.07, z + 2.4),
                    0.07,
                    beamwood,
                    root,
                    n=6,
                )
    for side in (-1, 1):
        x = side * width / 2
        mesh(
            "Gable",
            [(x, -2, h), (x, 2, h), (x, 0, h + 2)],
            [(0, 1, 2)],
            stone,
            parent=root,
        )
        box(
            "Pitched roof",
            (0, side * 1.16, h + 0.95),
            (width + 0.65, 3.39, 0.24),
            slate,
            root,
            rot=(-side * pi / 4, 0, 0),
        )
        box(
            "Eaves",
            (0, side * 2.31, h - 0.23),
            (width + 0.74, 0.16, 0.22),
            beamwood,
            root,
        )
    box("Ridge", (0, 0, h + 2.14), (width + 0.7, 0.25, 0.24), slate, root)
    box("Chimney", (width * 0.27, 0.6, h + 1.4), (0.59, 0.66, 2.82), stone, root)
    box("Chimney cap", (width * 0.27, 0.6, h + 2.85), (0.81, 0.86, 0.2), slate, root)
    for _ in range(round(age * (1 if detailed() else 0.32))):
        x = rng.uniform(-width * 0.46, width * 0.46)
        z = rng.randrange(floors * 10) * 0.242
        box(
            "Exposed stone",
            (x, -2.006, z + 0.12),
            (rng.uniform(0.22, 0.49), 0.025, 0.19),
            mat(rng.choice(("9a8974", "907b64", "ae9479"))),
            root,
        )


def settlement(root, sample, fps, length, params):
    rng = Random(scene["seed"])
    width = params["width"]
    for j in range(params["houses"]):
        i = ((j + 1) // 2) * (-1 if j % 2 else 1)
        p = pivot("Stone dwelling", (i * (width + 1.1), 5.4 + rng.random(), 0), root)
        p.rotation_euler.z = rng.uniform(-0.074, 0.074)
        house(
            p,
            width,
            params["floors"] if not j else rng.randint(1, params["floors"]),
            params["age"],
            rng,
        )
    return (0, 2, 2.1), 19


BUILD = {"cf_train": train, "cf_settlement": settlement, "cf_spacecraft": spacecraft}
