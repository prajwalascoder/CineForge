"""Seeded procedural sets and keyed components for the existing Blender stage."""

from math import cos, pi, sin, tau
from random import uniform

from kit import (
    amber,
    ball,
    beam,
    box,
    copper,
    cyl,
    ivory,
    key,
    light,
    mat,
    mesh,
    navy,
    pivot,
    ring,
    rubber,
    steel,
    zero,
)


def motes(n, spread, radius, color):
    vertices = []
    faces = []
    for i in range(n):
        x, y, z = (uniform(-d, d) for d in spread)
        r = uniform(radius * 0.25, radius)
        vertices.extend(
            [(x - r, y, z - r), (x + r, y, z - r), (x, y, z + r), (x, y + r, z)]
        )
        j = i * 4
        faces.extend([(j, j + 1, j + 2), (j, j + 2, j + 3), (j + 1, j + 3, j + 2)])
    return mesh("Suspended points", vertices, faces, color)


def environment(env, bg, tree, fps, length):
    if env in ("space", "underwater"):
        space = env == "space"
        for link in list(bg.inputs[0].links):
            tree.links.remove(link)
        bg.inputs[0].default_value = (
            (0.003, 0.008, 0.04, 1) if space else (0.018, 0.24, 0.38, 1)
        )
        light(
            "Raking light",
            "SUN",
            (-5, -4, 6),
            "ffd18b" if space else "61d7f2",
            2.2,
            0.13,
        )
        if space:
            motes(2400, (39, 39, 18), 0.051, mat("cfe6ff", glow=4))
            return
        plankton = motes(850, (14, 13, 5), 0.018, mat("83d5dd", glow=0.75))
        for frame in range(0, length + 6, 6):
            t = frame / fps
            plankton.location = (0.3 * t, 0.13 * sin(t), 0.1 * t)
            key(plankton, frame, "location")
        rock = mat("133841", grain=4)
        sand = mat("38616a", grain=15)
        box("Sea bed", zero, (90, 90, 0.16), sand)
        for _ in range(120):
            x, y = uniform(-16, 25), uniform(-3, 15)
            r = uniform(0.12, 1.9) * (0.25 if y < 2 else 1)
            ball("Basalt", (x, y, 0), (r, r * 0.84, r * 0.67), rock, n=12)
        return
    frost = mat("cad3ce", 0.16, 0.54, 1.8)
    housing = mat("273e49", 0.35, 0.33, 3)
    panel = mat("0c1a20", 0.16, 0.19)
    trace = mat("60dccc", glow=1.45)
    box("Floor", (0, 0, -0.09), (16, 11, 0.18), mat("45565a", 0.23, 0.42, 2))
    for x in range(-7, 8):
        box("Wall panel", (x, 3.25, 1.72), (0.986, 0.12, 3.44), frost, r=0.018)
        if x % 2 == 0:
            box("Light rail", (x, 0, 3.18), (0.16, 5.8, 0.053), mat("dcffff", glow=2))
        for y in [-2.35, 2.95]:
            beam("Conduit", (x - 0.5, y, 2.84), (x + 0.5, y, 2.84), 0.048, steel)
    for j in range(4):
        x = 2 * j - 3
        box("Console", (x, 2.54, 0.46), (1.94, 1.04, 0.92), housing, r=0.035)
        box("Worktop", (x, 2.46, 0.94), (1.98, 1.35, 0.084), frost, r=0.015)
        box("Screen", (x, 2.96, 1.62), (1.8, 0.1, 1.04), panel, r=0.045)
        for i in range(24):
            h = 0.08 + 0.22 * (1 + sin(i * 0.37 + j) ** 3)
            box(
                "Spectrum",
                (x - 0.73 + i * 0.062, 2.903, 1.24 + h / 2),
                (0.035, 0.012, h),
                trace if i < 19 else amber,
            )
        for k in range(5):
            box(
                "Readout",
                (x - 0.62 + k * 0.29, 2.903, 1.96),
                (0.16, 0.012, 0.022),
                trace,
            )
        if env == "laboratory":
            for i in range(5):
                cyl("Sample", (x + 0.13 * i, 2, 1.12), 0.042, 0.28, ivory)
                cyl("Stopper", (x + 0.13 * i, 2, 1.27), 0.048, 0.045, copper)
    box("Inspection bench", (0, 0.8, 0.4), (1.18, 3.4, 0.80), housing, r=0.036)
    box("Bench edge", (0, 0.8, 0.82), (1.28, 3.48, 0.05), frost, r=0.016)
    for i in range(3):
        y = -0.44 + i * 1.06
        box("Report", (-0.32, y, 0.85), (0.38, 0.27, 0.007), ivory)
        for k in range(9):
            box("Text line", (-0.46 + k * 0.035, y, 0.856), (0.009, 0.19, 0.003), navy)
        box("Analyzer", (0.33, y, 1.04), (0.47, 0.66, 0.38), navy, r=0.03)
        for k in range(6):
            box(
                "Channel",
                (0.088, y - 0.21 + 0.08 * k, 1.11),
                (0.017, 0.04, 0.05),
                trace if k % 2 else amber,
            )
    light("Ceiling", "AREA", (0, 0, 3.1), "dff7ff", 310, 4, (0, 0, 0))


def motor(root, sample, fps, length):
    rotor = pivot("pin_rotor", parent=root)
    stator = pivot("pin_stator", parent=root)
    bearing = pivot("pin_bearing", parent=root)
    axis = (0, pi / 2, 0)
    cyl("Shaft", zero, 0.105, 2.8, steel, rotor, axis, edge=0.016)
    cyl("Rotor laminations", zero, 0.436, 1.21, navy, rotor, axis, edge=0.022)
    enamel = mat("d66e32", 0.75, 0.25)
    for j in range(18):
        a = j * tau / 18
        box(
            "Conductor",
            (0, 0.431 * cos(a), 0.431 * sin(a)),
            (1.21, 0.018, 0.044),
            copper,
            rotor,
            rot=(a, 0, 0),
        )
        box(
            "Winding",
            (0, 0.592 * cos(a), 0.592 * sin(a)),
            (1.44, 0.224, 0.15),
            enamel,
            stator,
            0.045,
            rot=(a, 0, 0),
        )
        box(
            "Cooling vane",
            (0, 0.822 * cos(a), 0.822 * sin(a)),
            (1.3, 0.14, 0.04),
            steel,
            stator,
            0.009,
            rot=(a, 0, 0),
        )
    ring("Stator", 0, 0.79, 1.31, 0.094, navy, stator)
    ring("Race", 0, 0.49, 0.18, 0.091, steel, bearing)
    ring("Hub", 0, 0.21, 0.21, 0.10, steel, bearing)
    for j in range(11):
        a = j * tau / 11
        ball("Roller", (0, 0.302 * cos(a), 0.302 * sin(a)), (0.09,) * 3, steel, bearing)
    for f in range(length):
        d = sample("explode", f / fps)[0]
        rotor.rotation_euler.x = sample("spin", f / fps)[0]
        rotor.location.x = -1.83 * d
        stator.location.x = 0.62 * d
        bearing.location.x = 0.85 + 1.63 * d
        key(rotor, f, "location", "rotation_euler")
        for part in [bearing, stator]:
            key(part, f, "location")
    return zero, 10


def rov(root, sample, fps, length):
    for side in [-1, 1]:
        for z in [-0.43, 0.39]:
            beam(
                "Skid",
                (-0.87, side * 0.54, z),
                (0.89, side * 0.54, z),
                0.047,
                steel,
                root,
            )
        for x in [-0.74, 0.74]:
            beam(
                "Frame",
                (x, side * 0.54, -0.43),
                (x, side * 0.54, 0.39),
                0.053,
                amber,
                root,
            )
        housing = pivot("Thruster", (-0.75, side * 0.35, -0.08), root)
        ring("Shroud", 0, 0.254, 0.35, 0.038, navy, housing)
        prop = pivot("Impeller", parent=housing)
        for a in (0, pi / 3, 2 * pi / 3):
            box("Fin", zero, (0.045, 0.4, 0.055), steel, prop, rot=(a, 0, 0))
        for f in range(length):
            prop.rotation_euler.x = 6 * f / fps
            key(prop, f, "rotation_euler")
        cyl(
            "Survey lamp",
            (0.87, side * 0.38, 0.11),
            0.098,
            0.21,
            mat("d6faff", glow=2.6),
            root,
            (0, pi / 2, 0),
        )
    box("Flotation", (0, 0, 0.34), (1.58, 1.06, 0.29), amber, root, 0.09)
    cyl("Pressure hull", zero, 0.24, 1.31, steel, root, (0, pi / 2, 0))
    ball("Lens dome", (0.74, 0, -0.013), (0.26,) * 3, rubber, root)
    return zero, 4.8


def build(asset, root, sample, fps, length, obj):
    if asset == "cf_bearing":
        ball("Bearing", zero, (0.24,) * 3, steel, root, n=40)
        return zero, 4.2
    if asset == "cf_motor":
        return motor(root, sample, fps, length)
    if asset == "cf_rov":
        return rov(root, sample, fps, length)
    if asset == "cf_sculpture":
        for i in range(8):
            hoop = ring(
                "Ribbon",
                0,
                1.32 - 0.11 * i,
                0.046,
                0.025,
                copper if i % 2 else steel,
                root,
            )
            hoop.rotation_euler.y = i * 0.31
        return zero, 5.4
    if asset == "cf_star":
        ball(
            "Photosphere",
            zero,
            (1.17,) * 3,
            mat("ffb856", grain=6, glow=3.5),
            root,
            n=64,
        )
        return zero, 14
    if asset == "cf_planet":
        ball("Cloud deck", zero, (0.793,) * 3, mat("43769a", grain=4), root, n=72)
        colors = [
            mat(c, grain=8) for c in ("accdd0", "65939e", "254664", "d3ac85", "376688")
        ]
        for i in range(-21, 22):
            lat = i * 0.066
            r = 0.799 * cos(lat)
            strip = ring(
                "Latitude",
                0,
                r,
                0.054 * cos(lat),
                0.044,
                colors[(i // 2) % 5],
                root,
                n=72,
            )
            strip.location.z = 0.799 * sin(lat)
            strip.rotation_euler.y = pi / 2
        return zero, 6.5
    if asset not in ("cf_moon", "cf_asteroid"):
        raise ValueError("Unknown procedural geometry " + asset)
    satellite = asset == "cf_moon"
    lunar = mat("c2b7a6", grain=12)
    stone = ball(
        "Satellite" if satellite else "Planetesimal",
        zero,
        (0.24,) * 3,
        lunar,
        root,
        n=32,
    )
    if not satellite:
        stone.data = stone.data.copy()
        for v in stone.data.vertices:
            v.co *= uniform(0.89, 1.24)
    else:
        for i in range(16):
            a = i * 2.4
            z = uniform(-0.18, 0.18)
            r = (0.23**2 - z * z) ** 0.5
            ball(
                "Crater",
                (r * cos(a), r * sin(a), z),
                (0.039,) * 3,
                mat("847c76"),
                root,
                n=10,
            )
    return zero, 3.2
