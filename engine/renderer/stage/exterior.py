"""Deterministic alpine airfield and coastal terrain."""

import random
from math import pi, sin

from kit import (
    amber,
    ball,
    beam,
    box,
    cyl,
    dark,
    glass,
    ivory,
    key,
    light,
    mat,
    mesh,
    navy,
    pivot,
    steel,
    teal,
)
from mathutils import Vector, noise
from landscape import stand


def ridges(desert, lod):
    for layer in range(3):
        vs = []
        fs = []
        n = 132 if lod == "proxy" else 320
        depth = 32 if lod == "proxy" else 64
        for j in range(depth):
            for i in range(n):
                x = (i / (n - 1) - 0.5) * 6400 + 350
                y = 310 + layer * 750 + j * 1092 / (depth - 1)
                u = j / (depth - 1)
                a = noise.fractal(
                    Vector((x / 410, y / 510, layer + 0.132)), 0.69, 2.24, 5
                )
                height = (
                    (0.165 + layer * 0.25)
                    * sin(pi * u) ** 0.85
                    * (376 + 379 * a + 158 * sin(x / 137 + layer * 1.7))
                )
                vs.append((x, y, height - 21))
                if i * j:
                    k = j * n + i
                    fs.extend([(k - n - 1, k - n, k), (k - n - 1, k, k - 1)])
        col = (
            ["485c65", "687184", "a98985"][layer]
            if not desert
            else ["b67348", "cd936b", "e8b076"][layer]
        )
        o = mesh("Folded range", vs, fs, mat(col, 0, 0.9, 0.03), smooth=True)
        o.data.materials.append(
            mat("e4e8e5" if not desert else "e4b884", 0, 0.83, 0.08)
        )
        for f in o.data.polygons:
            if (
                f.center.z > 78 + layer * 95 + random.uniform(-18, 21)
                and f.normal.z > 0.43
            ):
                f.material_index = 1


def boarding_stand(x, facade, index, full):
    """Fictional apron in metres. Keep service traffic behind the taxi line."""
    white = mat("ced7d8", .21, .43, .65)
    safety = mat("e0ab38", 0, .8, 4)
    joint = mat("505358", 0, .85, 1.4)
    y = facade - 21
    box("Bridge gallery", (x, facade - 10, 5.4), (3.35, 21, 2.9), white)
    box("Bridge roof", (x, facade - 10, 6.96), (3.62, 21, .25), steel)
    for side in (-1, 1):
        box("Glazing", (x + 1.7 * side, facade - 10, 5.55), (.09, 20, 1.3), glass)
        box("Guide", (x + 14 * side, 78, .026), (.15, 18, .012), ivory)
        if full:
            for j in range(1, 11):
                box("Transom", (x + 1.78 * side, facade - j * 2, 5.55), (.1, .11, 1.4), steel)
    cyl("Rotunda", (x, y, 5.46), 2.25, 3.1, white, n=24)
    cyl("Turntable", (x, y, 3.84), 2.32, .32, navy, n=24)
    cyl("Hydraulic column", (x, y, 1.85), .63, 3.7, steel)
    box("Bridge seal", (x, y - 2.1, 5.42), (3.45, 1, 3.13), navy)
    box("Stand lead", (x, 56, .027), (.23, 25, .01), safety)
    for j in range(3):
        box("Stop mark", (x, 64 + j * 2, .033), (3.5, .19, .01), safety)
    # Low baggage dollies with a tow tractor. Kit primitives share mesh data.
    for j in range(4 if full else 2):
        px, py = x + 9 + j * 3.5, 83 + 4 * (index % 3)
        box("Dolly deck", (px, py, .51), (2.89, 1.54, .38), safety)
        if not j:
            box("Cab", (px - .55, py, 1.25), (1.21, 1.53, 1.22), white)
            box("Cab window", (px - .55, py, 1.49), (1.25, 1.56, .61), glass)
            box("Bonnet", (px + .75, py, .86), (1.14, 1.4, .41), white)
        else:
            box("Cargo bin", (px, py, 1.29), (2.44, 1.46, 1.2), steel)
            box("Bin cover", (px, py - .74, 1.31), (2.22, .04, .93), teal)
        for side in (-1, 1):
            for dx in (-.91, .91):
                cyl("Dolly wheel", (px + dx, py + .72 * side, .3), .285, .2, navy, rot=(pi / 2, 0, 0), n=12)
    for j in range(-6, 7):
        box("Expansion joint", (x + j * 8, 64, .017), (.038, 78, .003), joint)


def terminal(full):
    concrete = mat("879399", 0.18, 0.78, 0.8)
    for x in range(-530, 1450, 105):
        y = random.randrange(119, 170)
        h = random.randrange(8, 22)
        box("Service bay", (x, y, h / 2), (87, 36, h), concrete)
        box("Roof", (x, y, h), (89, 38, 1), ivory)
        box("Curtain wall", (x, y - 18.1, h * 0.61), (85, 0.3, h * 0.56), glass)
        box("Cornice", (x, y - 18.3, h * 0.9), (87, 0.55, 0.48), teal)
        for i in range(-42, 43, 7):
            box("Mullion", (x + i, y - 18.32, h * 0.6), (0.29, 0.53, h * 0.63), steel)
        if -360 <= x <= 640:
            boarding_stand(x, y - 18, x // 105, full)
        for i in (-22, 16):
            box("HVAC", (x + i, y, h + 1), (6, 9, 1.9), steel)
            beam("Apron post", (x + i, 86, 0), (x + i, 86, 17), 0.167, steel)
            box("Floods", (x + i, 86, 17), (2.7, 0.46, 0.7), amber)
    for x in (-170, 390, 760):
        cyl("Tower", (x, 148, 19), 4.5, 38, ivory, n=10)
        cyl("Gallery", (x, 148, 37), 10, 2, navy, n=10)
        cyl("Lookout", (x, 148, 40), 9, 5, glass, n=10)
        cyl("Eaves", (x, 148, 43), 10, 0.9, ivory, n=10)
        cyl("Mast", (x, 148, 49), 0.22, 13, dark)
        ball("Obstruction light", (x, 148, 55), (0.5, 0.5, 0.5), amber)


def strip():
    box("Apron", (400, 59, -0.04), (2750, 100, 0.11), mat("777571", 0, 0.74, 0.35))
    box("Runway", (350, 0, -0.08), (2450, 46, 0.21), mat("383f46", 0.07, 0.76, 0.54))
    paint = mat("f4efdd", 0, 0.72, 7.2)
    for y in range(27, 105, 8):
        box("Slab joint", (320, y, .017), (2150, .036, .003), mat("505358", 0, .85, 1.4))
    for side in (-1, 1):
        box("Shoulder", (350, 21 * side, 0.034), (2420, 0.34, 0.012), paint)
        for j in range(3):
            box(
                "Tyre wear",
                (350, side * (2.6 + j * 0.53), 0.034),
                (2260, 0.36, 0.01),
                mat("32383e", 0, 0.77, 0.87),
            )
        for i in range(-640, 1480, 32):
            cyl("Edge light", (i, side * 21.9, 0.17), 0.12, 0.29, steel, n=8)
            ball("Edge beacon", (i, side * 21.9, 0.42), (0.18, 0.18, 0.21), amber, n=10)
        for x in (-121, 170, 338, 578):
            for i in range(4):
                box(
                    "Touchdown zone",
                    (x, side * (8.2 + 1.93 * i), 0.04),
                    (21, 1.23, 0.016),
                    paint,
                )
    for i in range(-620, 1500, 40):
        box("Centerline", (i, 0, 0.038), (18, 0.66, 0.01), paint)
    for y in (34, 43, 66):
        box("Taxiway stripe", (320, y, 0.026), (2150, 0.347, 0.014), mat("f7ad42"))


def build(s, evaluate, fps, length, power, warm, cfg):
    env = s["environment"]["preset"]
    light(
        "Last light",
        "SUN",
        (4, -6, 5),
        "ffb475" if warm == "ffce91" else warm,
        power * 2.17,
        0.026,
    )
    if env == "ocean" and s.get("simulation"):
        from sea import surface

        surface(
            s,
            evaluate,
            fps,
            length,
            cfg["lod"] == "proxy"
            or (cfg["lod"] == "auto" and cfg["profile"] == "Preview"),
        )
        return
    if env == "ocean":
        surface = mat("19526a", 0.57, 0.26, 1.24)
        box("Horizon", (0, 0, -0.67), (7000, 7000, 1), surface)
        # A travelling wave field over connected water geometry.
        n = 140 if cfg["lod"] == "proxy" else 250
        verts = []
        quads = []
        for row in range(n):
            for col in range(n):
                x = (col / n - 0.45) * 120
                y = (row / n - 0.5) * 54
                verts.append(
                    (
                        x,
                        y,
                        0.091 * sin(x * 1.3 + y)
                        + 0.043 * sin(y * 3.34 - x * 0.5)
                        + 0.012 * sin(x * 6.3 + y * 4.1),
                    )
                )
                if col * row:
                    j = row * n + col
                    quads.append((j - n - 1, j - n, j, j - 1))
        water = mesh("Swell", verts, quads, surface, smooth=True)
        for f in range(0, length + 3, 3):
            water.location = evaluate(
                "set", "wind", f / fps, (f * 0.82 / fps, 0.031 * sin(f / fps), 0)
            )
            key(water, f, "location")
        return
    box(
        "Ground",
        (0, 0, -0.51),
        (13000, 13000, 0.98),
        mat("93825d" if env != "desert" else "c39962", 0, 0.85, 0.21),
    )
    proxy = cfg["lod"] == "proxy" or (cfg["lod"] == "auto" and cfg["profile"] == "Preview")
    ridges(env == "desert", "proxy" if proxy else "full")
    if env == "airport":
        terminal(cfg["lod"] == "full" or (cfg["lod"] == "auto" and cfg["profile"] != "Preview"))
        strip()
    if env == "road":
        weather = (s.get("film") or {}).get("weather")
        wet = weather == "rain"
        snow = weather == "snow"
        paving = (
            mat("202f3b", 0.09, 0.19, 2.13) if wet else mat("455361", 0.05, 0.74, 1.1)
        )
        box("Pavement", (0, 0, -0.03), (3000, 9, 0.092), paving)
        road_rng = random.Random(s["seed"] + 310)
        for side in (-1, 1):
            box("Gravel shoulder", (0, side * 5.16, -.01), (3000, 1.32, .04), mat("878276", 0, .91, 5.3))
        shrubs = []
        for i in range(-35, 70):
            x = i * 6.4
            box("Roadside post", (x, 5.56, .39), (.13, .12, .8), steel)
            box("Guard rail", (x + 3.2, 5.46, .64), (6.42, .13, .23), steel)
            box("Reflective stud", (x, 5.37, .64), (.11, .04, .076), ivory)
            if i % 4 == 0:
                box("Repair seam", (x, 1.89, .017), (.041, 3.67, .002), mat("303435", 0, .8, 4))
            if road_rng.random() < .77:
                cx, cy = x + road_rng.random() * 6, road_rng.uniform(9, 19)
                for _ in range(2 if proxy else 5):
                    shrubs.append((
                        cx + road_rng.uniform(-3, 3), cy + road_rng.uniform(-2, 2),
                        road_rng.uniform(.44, 1.62),
                    ))
        list(stand(road_rng, shrubs, shrub=True, full=not proxy))
        pines = (
            (road_rng.uniform(-220, 440), road_rng.uniform(20, 76), road_rng.uniform(5, 13))
            for _ in range(110 if proxy else 260)
        )
        # The low tracking lens sees the whole belt against the sky. Even at
        # 76 m the tallest trees project to more than 200 pixels at 720p.
        list(stand(road_rng, pines, full=not proxy, detail_depth=80))
        # Preserve the travel lanes. Fresh snow collects on the shoulders.
        for side in (-1, 1):
            box("Edge stripe", (0, side * 3.93, 0.02), (3000, 0.12, 0.008), ivory)
            if snow:
                box(
                    "Snow verge",
                    (0, side * 5.5, 0.035),
                    (3000, 2.7, 0.14),
                    mat("d9e4ed", rough=0.91),
                )
            for j in range(-12, 72):
                x = 12 * j
                box("Delineator", (x, side * 4.38, 0.4), (0.1, 0.12, 0.8), ivory)
                box("Reflector", (x, side * 4.38, 0.67), (0.11, 0.13, 0.11), amber)

        for j in range(-15, 85):
            box("Lane", (j * 7, 0, 0.02), (3, 0.142, 0.01), ivory)
    if env != "desert":
        line = random.Random(s["seed"] + 487)
        trees = (
            (line.uniform(-550, 1680), line.uniform(196, 340), line.uniform(5, 12))
            for _ in range(260)
        )
        list(stand(line, trees))
    if s["environment"]["weather"] == "clouds":
        bank = pivot("Wind drift")
        if any(
            o["asset_id"] == "aircraft" and o["position"][2] > 710 for o in s["objects"]
        ):
            cloud = mat("e1e8fa")
            for _ in range(76):
                x, y = random.uniform(-440, 520), random.uniform(-15, 480)
                ball(
                    "Low cloud bank",
                    (x, y, random.uniform(674, 715)),
                    (93, 81, 36),
                    cloud,
                    bank,
                    n=14,
                )
        for i in range(38):
            x = random.uniform(-2200, 1800)
            ball(
                "High cumulus",
                (x, random.uniform(1760, 2180), random.uniform(550, 655)),
                (random.uniform(80, 280), 120, random.uniform(31, 85)),
                mat("ebd7bd"),
                bank,
                n=14,
            )
        for f in range(length):
            bank.location = evaluate(
                "set",
                "wind",
                f / fps,
                (1.4 * (cfg.get("world_start", 0) + f / fps), 0, 0),
            )
            key(bank, f, "location")
