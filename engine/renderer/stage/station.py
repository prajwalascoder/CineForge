"""Northwell hydro station, a shared industrial exterior in metres."""

import random
from math import pi, sin

from exterior import ridges
from kit import (
    ball,
    beam,
    box,
    cyl,
    dark,
    glass,
    inscription,
    ivory,
    key,
    loft,
    mat,
    mesh,
    navy,
    pivot,
    silver,
    steel,
    teal,
)
from northwell import (
    alert,
    concrete,
    front,
    lit,
    ochre,
    orange,
    pin,
    saffron,
    slate,
)


def exterior(root, sample, fps, length):
    ridges(False, "proxy")
    sea = mat("114055", 0.29, 0.34, 0.8)
    box("Lake", (0, 0, -1.23), (3800, 2400, 2), sea, root)
    # Layered banks framing the approach.
    for sign in (-1, 1):
        for j in range(29):
            x = sign * random.uniform(67, 240)
            y = random.uniform(18, 172)
            h = 10 + abs(x) * 0.21
            ball(
                "Shore",
                (x, y, 0),
                (random.uniform(28, 48), 32, h),
                mat("364850", 0.04, 0.89, 0.19),
                root,
                n=9,
            )
        for j in range(95):
            x = sign * random.uniform(58, 190)
            y = random.uniform(9, 65)
            x = sign * random.uniform(51, 120)
            y = random.uniform(-7, 13)
            h = random.uniform(5, 14)
            loft(
                "Fir",
                [
                    (x0 - 0.4, h * 0.22 * (1 - t), h * 0.22 * (1 - t), x, y)
                    for t, x0 in [(0, 0), (0.72, h * 0.72), (1, h)]
                ],
                mat("163c40"),
                root,
                7,
            )
    for j in range(12):
        # Buttresses support the elevated operating deck.
        x = j * 7 - 38.5
        box("Dam block", (x, 12, 10), (6.96, 19, 23.1), concrete, root)
        box("Expansion joint", (x - 3.49, 2.38, 11), (0.14, 0.37, 21), slate, root)
        box("Intake recess", (x, 2.11, 4.27), (5.16, 1, 9.52), dark, root)
        for k in range(6):
            box(
                "Screen",
                (x - 2.23 + k * 0.89, 1.52, 4.15),
                (0.17, 0.24, 8.85),
                steel,
                root,
            )
        box("Toe", (x - 3.4, 0.51, 10.43), (0.91, 4, 22.58), concrete, root)
        if j < 6:
            beam("Penstock", (x, 1.04, 18.3), (x, -7, -1), 1.46, teal, root, n=24)
            for k in range(6):
                d = k * 0.15 + 0.034
                beam(
                    "Coupler",
                    (x, 1.04 - 8.04 * d, 18.3 - 19.3 * d),
                    (x, 0.91 - 8.04 * d, 18 - 19.3 * d),
                    1.58,
                    steel,
                    root,
                    n=24,
                )
    box("Crest", (0.0, 7.44, 21.44), (91, 17, 0.83), slate, root)
    box("Plant", (0, 8, 26.26), (69, 13, 9.13), navy, root)
    for x in range(-34, 35, 3):
        box("Fins", (x, 1.39, 26.2), (0.35, 0.61, 9.05), silver, root)
        for k in range(2):
            box(
                "Lantern",
                (x + 1.43, 1.41, 24.56 + 3.26 * k),
                (2.55, 0.18, 2.74),
                mat("f4b474", glow=0.96) if (x + k) % 5 else glass,
                root,
            )
        box("Lintel", (x + 1.48, 1.151, 26.13), (2.6, 0.33, 0.32), steel, root)
        for k in range(2):
            box(
                "Mullion",
                (x + 0.98 + k * 0.95, 1.19, 26.22),
                (0.074, 0.21, 6.32),
                dark,
                root,
            )
    box("Coping", (0, 8, 30.99), (73, 15, 0.62), ivory, root)
    for x in range(-34, 35, 7):
        box("Roof vent", (x, 6, 32.14), (4, 5, 1.88), slate, root)
        for k in range(4):
            box(
                "Flashing", (x, 3.36, 31.61 + k * 0.3), (4.15, 0.42, 0.099), steel, root
            )
    # Lift shaft, high visibility vertical band and service beacon.
    box("Lift core", (13, 2.4, 19.5), (10.55, 9.2, 40), ochre, root)
    box("Lift cover", (13, 2.5, 39.6), (11.09, 10, 0.63), steel, root)
    box("Panel", (13, -2.36, 21.36), (7.7, 0.58, 30.17), orange, root)
    inscription("Lift station", "04", (13, -2.78, 30.52), front, 4.61, ivory, root)
    inscription("Word mark", "NORTHWELL", (13, -2.81, 27.09), front, 0.85, navy, root)
    for k in range(6):
        box("Shaft light", (13, -2.715, 9 + k * 2.83), (5.8, 0.31, 0.52), lit, root)
    for x in (8.22, 17.78):
        box("Trim", (x, -2.29, 19.25), (0.32, 0.44, 38.44), steel, root)
    for x in (8.95, 16.98):
        beam("Mast", (x, 1, 39.4), (x, 1, 45.21), 0.106, steel, root)
        ball("Red light", (x, 1, 45.31), (0.26,) * 3, alert, root)
    pin("tower", (13, -2.84, 33.91), root)
    for x in range(-44, 45, 2):
        for z in (22.52, 23.15):
            beam("Rail", (x, -0.74, z), (x + 2, -0.74, z), 0.054, saffron, root)
        beam("Post", (x, -0.74, 21.85), (x, -0.74, 23.15), 0.066, saffron, root)
    for x in (-34, 28):
        y = 24
        beam("Wind tower", (x, y, 21), (x, y, 54), 0.53, ivory, root)
        hub = pivot("Wind rotor", (x, y - 0.71, 54), root)
        cyl("Boss", (0, 0, 0), 0.75, 1.84, ivory, hub, front)
        for i in range(3):
            blade = pivot("Blade", parent=hub)
            blade.rotation_euler.y = i * 2 * pi / 3
            loft(
                "Airfoil",
                [
                    (0.49, 0.18, 0.16),
                    (2.24, 0.49, 0.108),
                    (6.2, 0.37, 0.11, 0.21, 0),
                    (11.1, 0.101, 0.06, 0.65, 0),
                ],
                ivory,
                blade,
                12,
            )
        for f in range(length):
            hub.rotation_euler.y = sample("spin", f / fps)[0] + x * 0.03
            key(hub, f, "rotation_euler")
    # Animated transverse ripple crests, subdivided into a continuous surface.
    v = []
    faces = []
    for j in range(133):
        for i in range(154):
            x = i * 1.52 - 115
            y = j * 0.83 - 99
            v.append(
                (
                    x,
                    y,
                    0.043 * sin(y * 1.32 + x * 0.43 + sin(x * 0.94))
                    + 0.022 * sin(x * 0.69 - y * 2.18)
                    + 0.015 * sin(x + y * 1.14),
                )
            )
            if i * j:
                k = len(v) - 1
                faces.append((k - 155, k - 154, k, k - 1))
    water = mesh("Reservoir", v, faces, sea, parent=root, smooth=True)
    for f in range(length):
        water.location.y = sample("spin", f / fps)[0] * 0.63
        key(water, f, "location")
    return (0, 0, 0), 110
