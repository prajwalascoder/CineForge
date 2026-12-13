"""Road and marine blocking assets. Forward is +X and Z=0 is the contact plane."""

from math import cos, pi, sin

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
    navy,
    pivot,
    rubber,
    steel,
)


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
            scanner.rotation_euler.z = sample("spin", f / fps, (f * 2 / fps, 0, 0))[0]
            key(scanner, f, "rotation_euler")
        return (0, 0, 1.3), 21
    truck = kind == "truck"
    x = 1.57 if truck else -0.19
    box("Chassis", (0, 0, 0.56), (5.6 if truck else 4.37, 1.78, 0.46), navy, root, 0.14)
    box("Body", (0, 0, 0.84), (5.66 if truck else 4.48, 1.83, 0.56), paint, root, 0.18)
    box(
        "Cab",
        (x, 0, 1.27),
        (1.86 if truck else 2.67, 1.64, 0.89 if truck else 0.79),
        glass,
        root,
        0.19,
    )
    box(
        "Canopy",
        (x, 0, 1.68 if truck else 1.61),
        (1.88 if truck else 2.46, 1.6, 0.149),
        paint,
        root,
        0.065,
    )
    if truck:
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
        box("Pillar", (x, side * 0.816, 1.29), (0.097, 0.04, 0.64), paint, root)
        box(
            "Light",
            (2.82 if truck else 2.22, side * 0.58, 0.84),
            (0.073, 0.43, 0.099),
            amber,
            root,
            0.025,
        )
        for axis in [-2.14, -1.16, 1.95] if truck else [-1.43, 1.45]:
            wheel = pivot("Axle", (axis, side * 0.88, 0.374), root)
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
            travel = 0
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
