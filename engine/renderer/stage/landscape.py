"""Seeded ridgelines, linked conifers, traversable lanes and transport surfaces."""

from math import cos, sin, tau
from random import Random

from kit import add, box, cyl, key, light, mat, mesh, pivot, scene, steel


def ridges(rng, extent, full):
    step = 1 if full else 3
    stone = [
        mat(c, grain=3)
        for c in ("536457", "586c69", "766e69", "8c8275", "b5b5ab", "ece4d8")
    ]
    for layer in range(3):
        verts = []
        faces = []
        ids = []
        rows = 40 if full else 20
        for i, x in enumerate(range(-extent - 60, extent + 61, step)):
            for j in range(rows):
                v = j / (rows - 1)
                y = 6 + layer * 36 + v * 51
                crest = (
                    13
                    + layer * 13
                    + 5 * sin(0.14 * x + 2 * layer)
                    + 4 * cos(0.24 * x + v * 4)
                    + 1.4 * sin(0.39 * x + 0.31 * y)
                )
                z = layer * 3 + v**1.26 * (crest + rng.uniform(-.36, .36)) - 0.56
                verts.append((x, y, z))
                k = len(verts) - 1
                if i and j:
                    faces.extend(
                        [(k - rows - 1, k - 1, k), (k - rows - 1, k, k - rows)]
                    )
                    ids.extend([min(5, max(0, int((z + q) / 7.1))) for q in (1, -0.6)])
        ridge = mesh("Alpine ridge", verts, faces, stone[0], smooth=True)
        for color in stone[1:]:
            ridge.data.materials.append(color)
        for face, index in zip(ridge.data.polygons, ids, strict=True):
            face.material_index = index


def evergreen(seed, shrub, full):
    """Linked branch fans, with drooping tips on spruce and ascending scrub."""
    rng = Random(seed)
    verts, faces, colors = [], [], []
    palette = ("3e4c24", "616936", "86844a") if shrub else ("182f23", "294833", "436448")
    bark = mat("504332", rough=.89)

    def face(indices, color):
        faces.append(indices)
        colors.append(color)

    # Tapered trunk. Each lateral spray joins the stem or a parent bough.
    for i in range(7):
        a = tau * i / 7
        for z, r in ((-.08, .021), (.99, .002)):
            verts.append((r * cos(a), r * sin(a), z))
        j = (i + 1) % 7
        face((2 * i, 2 * j, 2 * j + 1, 2 * i + 1), 0)

    def spray(base, a, radius, rise, width, shade):
        x, y, z = base
        c, s = cos(a), sin(a)
        k = len(verts)
        for u, side, lift in (
            (0, 0, 0), (.46, -1, 0), (.55, 0, .71), (.46, 1, -.13),
            (.87, -.52, .1), (1, 0, .28), (.89, .51, .1),
        ):
            verts.append((
                x + u * radius * c - side * width * s,
                y + u * radius * s + side * width * c,
                z + rise * u + lift * width,
            ))
        for triangle in ((0, 1, 2), (0, 2, 3), (1, 4, 2), (4, 5, 2), (2, 5, 6), (2, 6, 3)):
            face(tuple(k + i for i in triangle), shade)

    count = (56 if shrub else 94) if full else (24 if shrub else 34)
    for i in range(count):
        u = i / count
        a = i * 2.399963 + rng.uniform(-.28, .28)
        z = (.04 + .83 * u) if shrub else (.12 + .87 * u)
        size = (.81 if shrub else .271) * (1 - u) ** (.43 if shrub else .72)
        radius = size * rng.uniform(.65, 1.2)
        rise = (.43 - .24 * u if shrub else -.074 + .09 * u) * rng.uniform(.6, 1.3)
        tone = 1 + int(rng.random() < .62) + int(u > .4 and rng.random() < .38)
        spray((0, 0, z), a, radius, rise, .21 * size, tone)
        if full:
            for side in (-1, 1):
                f = rng.uniform(.3, .64)
                base = (radius * f * cos(a), radius * f * sin(a), z + f * rise + .07 * size)
                spray(base, a + side * .69, .46 * radius, .44 * rise + .12 * size,
                      .11 * size, rng.choice((tone, 2, 3)))
    plant = mesh("Heath" if shrub else "Spruce", verts, faces, bark)
    for shade in palette:
        plant.data.materials.append(mat(shade, rough=.84))
    for poly, index in zip(plant.data.polygons, colors, strict=True):
        poly.material_index = index
    return plant


def stand(rng, positions, shrub=False, full=False, detail_depth=16):
    variants = {}
    for x, y, height in positions:
        close = full and y < detail_depth
        key = close, rng.randrange(5)
        if key in variants:
            tree = add("Heath" if shrub else "Spruce", variants[key])
        else:
            tree = evergreen(331 + key[1], shrub, close)
            variants[key] = tree.data
        tree.location = (x, y, -.055)
        width = height * rng.uniform(.73, 1.18)
        tree.scale = (width, width, height)
        tree.rotation_euler.z = rng.uniform(0, tau)
        yield tree


def forest(rng, extent, full, fps, length):
    positions = (
        (rng.uniform(-extent, extent), rng.uniform(5.5, 26), rng.uniform(3.6, 10.2))
        for _ in range(min(650, (4 if full else 2) * extent))
    )
    for t in stand(rng, positions, full=full):
        if t.location.y < 7:
            for f in range(0, length + 9, 9):
                t.rotation_euler.x = .012 * sin(
                    (scene["world_start_s"] + f / fps) * 1.85 - t.location.x * .14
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
    elif (s.get("film") or {}).get("rig") != "natural":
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
