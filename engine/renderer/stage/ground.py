"""Road and marine blocking assets. Forward is +X and Z=0 is the contact plane."""

from itertools import pairwise
from math import copysign, cos, pi, sin

from kit import (
    amber,
    ball,
    beam,
    box,
    copper,
    cyl,
    ivory,
    key,
    loft,
    mat,
    mesh,
    navy,
    pivot,
    ring,
    rubber,
    scene,
    steel,
)


def touring_car(root, paint, glass):
    """A fictional five-door car. Superelliptic sections define its belt line and glasshouse."""

    def skin(name, rings, material):
        verts = []
        faces = []
        n = 48
        for z, rear, front, width, exponent in rings:
            for i in range(n):
                phase = 2 * pi * i / n

                def profile(value, exponent=exponent):
                    return copysign(abs(value) ** exponent, value)

                verts.append(
                    (
                        (front + rear + (front - rear) * profile(cos(phase))) * 0.5,
                        width * profile(sin(phase)),
                        z,
                    )
                )
        for j in range(len(rings) - 1):
            for i in range(n):
                a = j * n + i
                b = j * n + (i + 1) % n
                faces.append((a, b, b + n, a + n))
        faces.extend(
            (tuple(reversed(range(n))), tuple(range(len(verts) - n, len(verts))))
        )
        mesh(name, verts, faces, material, parent=root, smooth=True)

    skin(
        "Touring shell",
        [
            (0.245, -2.02, 2.04, 0.785, 0.36),
            (0.31, -2.20, 2.19, 0.842, 0.33),
            (0.49, -2.27, 2.25, 0.88, 0.31),
            (0.77, -2.235, 2.23, 0.89, 0.32),
            (0.855, -2.205, 2.13, 0.895, 0.38),
            (0.933, -2.16, 1.43, 0.875, 0.39),
            (1.005, -2.10, 0.91, 0.835, 0.41),
        ],
        paint,
    )
    skin(
        "Raked glazing",
        [
            (0.94, -2.06, 1.14, 0.841, 0.36),
            (1.04, -2.035, 0.924, 0.842, 0.36),
            (1.455, -1.68, 0.26, 0.728, 0.42),
            (1.502, -1.52, 0.11, 0.685, 0.42),
        ],
        glass,
    )
    skin(
        "Crown",
        [
            (1.427, -1.713, 0.31, 0.756, 0.42),
            (1.471, -1.695, 0.256, 0.744, 0.41),
            (1.514, -1.588, 0.166, 0.674, 0.46),
            (1.555, -1.332, -0.042, 0.485, 0.62),
        ],
        paint,
    )
    trim = mat("13202b", 0.34, 0.32)
    box("Air intake", (2.235, 0, 0.595), (0.05, 1.04, 0.29), trim, root, 0.026)
    for z in (0.49, 0.55, 0.61, 0.67):
        box("Intake slat", (2.267, 0, z), (0.012, 0.99, 0.011), steel, root)
    for side in (-1, 1):

        def point(x, y, z, side=side):
            return (x, side * y, z)

        for base, top, radius, material in [
            (0.838, 0.191, 0.052, paint),
            (-0.36, -0.396, 0.063, trim),
            (-1.3, -1.25, 0.04, trim),
            (-1.95, -1.61, 0.092, paint),
        ]:
            beam(
                "Window stile",
                point(base, 0.809, 1),
                point(top, 0.703, 1.455),
                radius,
                material,
                root,
            )
        beam(
            "Window sill",
            point(-1.86, 0.817, 1.01),
            point(0.791, 0.817, 1.01),
            0.018,
            steel,
            root,
        )
        beam(
            "Mirror arm",
            point(0.626, 0.802, 1.05),
            point(0.549, 1, 1.111),
            0.022,
            trim,
            root,
        )
        ball("Mirror", point(0.556, 1.005, 1.115), (0.104, 0.114, 0.063), paint, root)
        for x in (-1.115, -0.2):
            box(
                "Flush handle",
                point(x, 0.88, 0.891),
                (0.183, 0.03, 0.029),
                steel,
                root,
                0.009,
            )
        box(
            "Rocker panel", point(0, 0.86, 0.32), (2.16, 0.075, 0.117), trim, root, 0.02
        )
        box(
            "Daylight strip",
            point(2.167, 0.59, 0.753),
            (0.118, 0.433, 0.071),
            mat("f2faff", glow=1.85),
            root,
            0.024,
            rot=(0, 0, -side * 0.24),
        )
        box(
            "Tail light",
            point(-2.2, 0.593, 0.77),
            (0.124, 0.43, 0.096),
            mat("bc2731", glow=0.68),
            root,
            0.021,
            rot=(0, 0, side * 0.19),
        )
        for x in (-1.43, 1.45):
            cyl(
                "Wheel well",
                point(x, 0.882, 0.376),
                0.398,
                0.041,
                trim,
                root,
                (pi / 2, 0, 0),
                edge=0.011,
            )
            arch = [
                point(
                    x + 0.405 * cos(i * pi / 20),
                    0.903,
                    0.376 + 0.405 * sin(i * pi / 20),
                )
                for i in range(21)
            ]
            for a, b in pairwise(arch):
                beam("Wheel arch", a, b, 0.022, paint, root, 8)


def build(root, obj, sample, fps, length):
    kind = obj["asset_id"]
    paint = mat(obj["color"], obj["metallic"], obj["roughness"])
    glass = mat("152d40", 0.58, 0.14)
    if kind in ("cube", "sphere"):
        if kind == "cube":
            box("Block", (0, 0, 0.5), (1, 1, 1), paint, root, 0.06)
        else:
            ball("Ball", (0, 0, 0.5), (0.5,) * 3, paint, root)
        return (0, 0, 0.5), 3
    if kind == "ship":
        loft(
            "Waterline",
            [
                (-0.76, 4.4, 0.58),
                (0.01, 5.1, 1.28),
                (0.86, 5.73, 1.46),
                (0.97, 5.72, 1.42),
            ],
            navy,
            root,
            64,
        )
        loft("Gunwale", [(0.87, 5.75, 1.48), (0.99, 5.76, 1.48)], copper, root, 64)
        for z, width, color in [
            (1.46, 3.82, ivory),
            (2.06, 3.4, glass),
            (2.37, 3.88, ivory),
        ]:
            box(
                "Wheelhouse",
                (-0.73, 0, z),
                (width, 2, 0.32 if z > 2 else 0.94),
                color,
                root,
                0.09,
            )
        for i in range(-3, 4):
            for sign in (-1, 1):
                box(
                    "Mullion",
                    (-0.73 + 0.46 * i, sign * 1.01, 2.05),
                    (0.046, 0.055, 0.41),
                    steel,
                    root,
                )
        # Life rings, rubber fenders and mooring bollards.
        for sign in (-1, 1):
            for x in (-2.32, 0.87):
                hoop = ring(
                    "Life ring",
                    0,
                    0.226,
                    0.082,
                    0.064,
                    mat("e96529", rough=0.63),
                    root,
                    n=28,
                )
                hoop.rotation_euler.z = pi / 2
                hoop.location = (x, sign * 1.053, 1.5)
                for a in range(4):
                    band = box(
                        "Reflector",
                        (
                            x + 0.196 * cos(a * pi / 2),
                            sign * 1.053,
                            1.5 + 0.196 * sin(a * pi / 2),
                        ),
                        (0.076, 0.091, 0.058),
                        ivory,
                        root,
                        0.008,
                    )
                    band.rotation_euler.y = -a * pi / 2
            for x in (-3, -1.6, 1.5, 3.4):
                y = sign * 1.48 * (1 - (x / 5.7) ** 2) ** 0.5
                beam(
                    "Fender line", (x, y * 0.9, 1.41), (x, y, 0.84), 0.012, rubber, root
                )
                cyl("Fender", (x, y, 0.69), 0.096, 0.37, rubber, root, edge=0.037)
            for x in (-4.42, 4.42):
                cyl("Post", (x, sign * 0.45, 1.11), 0.077, 0.28, steel, root)
                cyl("Cleat", (x, sign * 0.45, 1.25), 0.098, 0.05, navy, root)
        # Survey deck, cable drum and stern deployment frame.
        for side in (-1, 1):
            for z in (1.24, 1.44):
                for j in range(-4, 4):

                    def deck(x, side=side, z=z):
                        return (x, side * 1.34 * (1 - (x / 5.72) ** 2) ** 0.5, z)

                    beam("Guardrail", deck(j), deck(j + 1), 0.021, ivory, root, n=8)
                    if z == 1.44:
                        x, y, _ = deck(j)
                        beam(
                            "Stanchion",
                            (x, y, 0.96),
                            (x, y, z),
                            0.018,
                            steel,
                            root,
                            n=8,
                        )
            beam(
                "Survey gantry",
                (-3.28, 0.86 * side, 0.97),
                (-4.26, 0.74 * side, 2.84),
                0.073,
                copper,
                root,
            )
            beam(
                "Gantry brace",
                (-4.36, 0.72 * side, 0.97),
                (-4.26, 0.74 * side, 2.84),
                0.052,
                steel,
                root,
            )
            box(
                "Bridge light",
                (-1.33, 0.9 * side, 2.61),
                (0.33, 0.16, 0.14),
                amber,
                root,
                0.025,
            )
            for i in range(4):
                cyl(
                    "Porthole",
                    (-1.78 + 0.62 * i, side * 1.01, 1.46),
                    0.133,
                    0.065,
                    glass,
                    root,
                    (pi / 2, 0, 0),
                    edge=0.019,
                )
        beam("Crosshead", (-4.26, -0.78, 2.84), (-4.26, 0.78, 2.84), 0.08, copper, root)
        beam("Cable", (-4.26, 0, 2.84), (-4.26, 0, 1.6), 0.018, rubber, root)
        cyl("Sampling bottle", (-4.26, 0, 1.45), 0.17, 0.56, ivory, root)
        cyl("Cable drum", (2.44, 0, 1.34), 0.37, 1.31, navy, root, (pi / 2, 0, 0))
        for j in range(16):
            cyl(
                "Cable wrap",
                (2.44, (j - 7.5) * 0.069, 1.34),
                0.38,
                0.052,
                steel,
                root,
                (pi / 2, 0, 0),
            )
        for side in (-1, 1):
            cyl(
                "Winch flange",
                (2.44, 0.62 * side, 1.34),
                0.43,
                0.06,
                copper,
                root,
                (pi / 2, 0, 0),
            )
        ball("Radome", (-0.8, 0, 2.82), (0.33, 0.33, 0.37), ivory, root)
        beam("Aerial", (-0.22, 0, 2.44), (-0.22, 0, 3.63), 0.017, steel, root)
        beam("Mast", (-1.93, 0, 2.4), (-1.93, 0, 4), 0.046, steel, root)
        scanner = pivot("Scanner", (-1.93, 0, 3.9), root)
        box("Radar", (0, 0, 0), (0.14, 1.1, 0.19), ivory, scanner, 0.035)
        for f in range(length):
            scanner.rotation_euler.z = sample(
                "spin", f / fps, (2 * (scene["world_start_s"] + f / fps), 0, 0)
            )[0]
            key(scanner, f, "rotation_euler")
        return (0, 0, 1.3), 21
    truck = kind == "truck"
    if not truck:
        touring_car(root, paint, glass)
    else:
        x = 1.57
        box("Chassis", (0, 0, 0.56), (5.6, 1.78, 0.46), navy, root, 0.14)
        box("Body", (0, 0, 0.84), (5.66, 1.83, 0.56), paint, root, 0.18)
        box("Cab", (x, 0, 1.27), (1.86, 1.64, 0.89), glass, root, 0.19)
        box("Canopy", (x, 0, 1.68), (1.88, 1.6, 0.149), paint, root, 0.065)
        box("Container", (-1.15, 0, 1.77), (3.44, 2, 2.23), paint, root, 0.08)
        for i in range(18):
            box(
                "Pleat",
                (-2.76 + i * 0.19, 0, 1.82),
                (0.06, 2.06, 2),
                steel,
                root,
                0.018,
            )
    for side in [-1, 1]:
        if truck:
            box("Pillar", (x, side * 0.816, 1.29), (0.097, 0.04, 0.64), paint, root)
            box(
                "Light",
                (2.82, side * 0.58, 0.84),
                (0.073, 0.43, 0.099),
                amber,
                root,
                0.025,
            )
        for axis in [-2.14, -1.16, 1.95] if truck else [-1.43, 1.45]:
            wheel = pivot("Axle", (axis, side * 0.88, 0.376), root)
            for radius, offset, m in [
                (0.36, 0, rubber),
                (0.242, 0.052, steel),
                (0.17, 0.066, navy),
            ]:
                cyl(
                    "Hub",
                    (0, offset * side, 0),
                    radius,
                    0.214,
                    m,
                    wheel,
                    (pi / 2, 0, 0),
                    edge=0.023,
                )
            for i in range(6):
                a = i * pi / 3
                box(
                    "Spoke",
                    (0.13 * cos(a), 0.184 * side, 0.13 * sin(a)),
                    (0.18, 0.026, 0.038),
                    steel,
                    wheel,
                    rot=(0, -a, 0),
                )
            last = None
            travel = obj.get("travel_m", 0)
            for f in range(length):
                p = sample("location", f / fps, obj["position"])
                if last is not None:
                    travel += (p - last).length
                last = p
                wheel.rotation_euler.y = sample(
                    "power", f / fps, (travel / (0.36 * obj["scale"]), 0, 0)
                )[0]
                key(wheel, f, "rotation_euler")
    return (0, 0, 1), 12 if truck else 8.7
