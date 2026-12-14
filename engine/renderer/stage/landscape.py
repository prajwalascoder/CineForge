"""Seeded ridgelines, linked conifers, traversable lanes and transport surfaces."""

from math import cos, sin, tau
from random import Random

from kit import add, box, cyl, key, light, mat, mesh, pivot, scene, steel


def ridges(rng, extent, full):
    step = 2 if full else 4
    stone = [
        mat(c, grain=3)
        for c in ("536457", "586c69", "766e69", "8c8275", "b5b5ab", "ece4d8")
    ]
    for layer in range(3):
        verts = []
        faces = []
        ids = []
        rows = 20
        for i, x in enumerate(range(-extent - 60, extent + 61, step)):
            for j in range(rows):
                v = j / (rows - 1)
                y = 6 + layer * 36 + v * 51
                crest = (
                    13
                    + layer * 13
                    + 5 * sin(0.14 * x + 2 * layer)
                    + 4 * cos(0.24 * x + v * 4)
                    + 3 * sin(0.52 * x + 0.31 * y)
                )
                z = layer * 3 + v**1.26 * (crest + rng.uniform(-3.2, 3.2)) - 0.56
                verts.append((x, y, z))
                k = len(verts) - 1
                if i and j:
                    faces.extend(
                        [(k - rows - 1, k - 1, k), (k - rows - 1, k, k - rows)]
                    )
                    ids.extend([min(5, max(0, int((z + q) / 7.1))) for q in (1, -0.6)])
        ridge = mesh("Alpine ridge", verts, faces, stone[0])
        for color in stone[1:]:
            ridge.data.materials.append(color)
        for face, index in zip(ridge.data.polygons, ids, strict=True):
            face.material_index = index


def forest(rng, extent, full, fps, length):
    sources = []
    for shade in ("223e37", "264940", "3e5748", "40523d"):
        verts = []
        faces = []
        for j in range(4):
            k = len(verts)
            for i in range(8):
                a = tau * i / 8
                r = (0.29 - j * 0.045) * rng.uniform(0.8, 1.16)
                verts.append(
                    (r * cos(a), r * sin(a), 0.17 + 0.18 * j + rng.uniform(-0.04, 0.04))
                )
                faces.append((k + i, k + (i + 1) % 8, k + 8))
            verts.append((0, 0, 0.74 + j * 0.135))
        tree = mesh("Spruce", verts, faces, mat(shade))
        sources.append(tree)
    for i in range(min(1000, (8 if full else 4) * extent)):
        t = sources[i] if i < 4 else add("Spruce", rng.choice(sources).data)
        x = rng.uniform(-extent, extent)
        y = rng.uniform(5.5, 24)
        height = rng.uniform(2.2, 7.5)
        t.location = (x, y, -0.15)
        t.scale = (height * 0.76, height * 0.76, height)
        t.rotation_euler.z = rng.uniform(0, tau)
        if y < 7:
            for f in range(0, length + 9, 9):
                t.rotation_euler.x = 0.03 * sin(
                    (scene["world_start_s"] + f / fps) * 1.85 - x * 0.14
                )
                key(t, f, "rotation_euler")


def build(s, fps, length, warm):
    rng = Random(s["seed"])
    valley = s["environment"]["preset"] == "valley"
    full = scene["detail"] == "full"
    extent = 42
    if valley:
        extent = (
            int(
                max(
                    [
                        abs(k["value"][0])
                        for t in s["tracks"]
                        if t["channel"] == "location"
                        for k in t["keys"]
                    ]
                    + [0]
                )
            )
            + 68
        )
        if extent > 600:
            raise ValueError("Split rail journeys into shots shorter than 1 km")
    if s["environment"]["time_of_day"] == "sunrise":
        light("Morning sun", "SUN", (-4.6, 10, 2.4), "ffb16a", 5.5, 0.05)
    else:
        light("Low sun", "SUN", (-9, -5, 4), warm, 3.2, 0.17)
    box(
        "Meadow",
        (0, 0, -0.24),
        (extent * 2 + 140, 200, 0.39),
        mat("777546" if not valley else "727e51", grain=9),
    )
    ridges(rng, extent, full)
    forest(rng, extent, full, fps, length)
    if valley:
        box("Ballast", (0, 0, -0.06), (extent * 2, 4.3, 0.24), mat("706760", grain=10))
        for y in (-0.75, 0.75):
            box("Rail", (0, y, 0.185), (extent * 2, 0.095, 0.13), steel)
        for i in range(-extent, extent):
            box("Sleeper", (i, 0, 0.083), (0.23, 2.49, 0.09), mat("524237", grain=5))
        return
    box("Cart path", (0, 0, -0.052), (extent * 2, 6, 0.10), mat("b19971", grain=12))
    for i in range(200 if full else 100):
        x = rng.uniform(-18, 18)
        y = rng.choice((-1, 1)) * rng.uniform(1.75, 3.15)
        o = box(
            "Paving",
            (x, y, 0),
            (rng.uniform(0.14, 0.69), rng.uniform(0.15, 0.39), 0.032),
            mat(rng.choice(("807465", "96806b", "ae9170"))),
        )
        o.rotation_euler.z = rng.uniform(-0.3, 0.3)
    # Trading stalls sit outside the walkable strip on either side of the lane.
    timber = mat("73503a", grain=7)
    for x in (-12, -5.7, 5.4, 12.7):
        for side in (-1, 1):
            box(
                "Market trestle",
                (x + side * 0.84, 2.56, 0.43),
                (0.13, 0.79, 0.86),
                timber,
            )
            box(
                "Awning upright",
                (x + side * 0.97, 2.86, 1.15),
                (0.07, 0.07, 2.3),
                timber,
            )
        box("Counter", (x, 2.55, 0.87), (2.1, 0.87, 0.1), timber)
        for i in range(9):
            box(
                "Striped linen",
                (x + 0.247 * (i - 4), 2.53, 2.21),
                (0.246, 1.34, 0.04),
                mat("a6492e" if i % 2 else "d5b787", grain=10),
                rot=(0.19, 0, 0),
            )
        for i in range(3):
            cx = x - 0.6 + i * 0.6
            cyl(
                "Wicker basket",
                (cx, 2.46, 1.04),
                0.25,
                0.25,
                mat("aa733d", grain=11),
                n=14,
            )
            cyl(
                "Produce",
                (cx, 2.46, 1.17),
                0.21,
                0.05,
                mat(("863727", "b68730", "708644")[i]),
                n=12,
            )
        for j in range(2):
            cx = x + 1.52 + 0.72 * j
            cyl("Cask", (cx, 2.52, 0.43), 0.32, 0.86, timber, n=14)
            for z in (0.18, 0.65):
                cyl(
                    "Iron band",
                    (cx, 2.52, z),
                    0.334,
                    0.064,
                    mat("443838", 0.53, 0.42),
                    n=14,
                )
    for x in (-9, -3, 3, 9):
        box("Sign post", (x, 2.66, 1.55), (0.11, 0.12, 3.1), mat("5c3928"))
        box("Banner arm", (x + 0.52, 2.66, 3.08), (1.19, 0.11, 0.11), mat("5c3928"))
        staff = pivot("Wind", (x + 0.52, 2.66, 3.02))
        box(
            "Linen banner",
            (0, 0, -0.67),
            (0.81, 0.04, 1.34),
            mat("883924" if x > 0 else "27545c", grain=7),
            staff,
        )
        box("Trim", (0, -0.03, -1.2), (0.8, 0.03, 0.056), mat("c7974d"), staff)
        for frame in range(0, length + 5, 5):
            staff.rotation_euler.x = 0.12 + 0.14 * sin(
                (scene["world_start_s"] + frame / fps) * 2.6 + x
            )
            key(staff, frame, "rotation_euler")
