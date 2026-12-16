"""Seeded procedural sets and keyed components for the existing Blender stage."""

import itertools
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
    scene,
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
            t = frame / fps + scene["world_start_s"]
            plankton.location = (
                2.8 * sin(0.112 * t),
                0.32 * sin(0.56 * t),
                0.34 * sin(0.3 * t),
            )
            key(plankton, frame, "location")
        rock = mat("133841", grain=4)
        sand = mat("38616a", grain=15)
        box("Sea bed", zero, (90, 90, 0.16), sand)
        for _ in range(120):
            x, y = uniform(-16, 25), uniform(-3, 15)
            r = uniform(0.12, 1.9) * (0.25 if y < 2 else 1)
            ball("Basalt", (x, y, 0), (r, r * 0.84, r * 0.67), rock, n=12)
        # Rooted kelp blades are placed outside the submersible lane.
        for cluster in range(28):
            x = uniform(-14, 22)
            y = uniform(2.75, 10)
            bed = pivot("Kelp holdfast", (x, y, 0.06))
            for i in range(6):
                h = uniform(0.52, 2.1)
                verts = []
                for j in range(10):
                    u = j / 9
                    dx = (i - 2.5) * 0.11 * u + 0.054 * sin(8 * u + i)
                    width = 0.047 * sin(pi * u) + 0.01
                    verts.extend(
                        [(dx - width, i * 0.049, h * u), (dx + width, i * 0.049, h * u)]
                    )
                mesh(
                    "Frond",
                    verts,
                    [(j, j + 1, j + 3, j + 2) for j in range(0, 18, 2)],
                    mat(("19453d", "376653", "285648")[i % 3]),
                    parent=bed,
                    smooth=True,
                )
            for f in range(0, length + 4, 4):
                bed.rotation_euler.y = 0.17 + 0.15 * sin(
                    (scene["world_start_s"] + f / fps) * 1.4 - x * 0.72
                )
                key(bed, f, "rotation_euler")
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


def motor(root, sample, fps, length, params):
    rotor = pivot("pin_rotor", parent=root)
    stator = pivot("pin_stator", parent=root)
    bearing = pivot("pin_bearing", parent=root)
    axis = (0, pi / 2, 0)
    cyl("Shaft", zero, 0.105, 2.8, steel, rotor, axis, edge=0.016)
    cyl("Rotor laminations", zero, 0.436, 1.21, navy, rotor, axis, edge=0.022)
    enamel = mat("d66e32", 0.75, 0.25)
    slots = params["slots"]
    for j in range(slots):
        a = j * tau / slots
        box(
            "Conductor",
            (0, 0.431 * cos(a), 0.431 * sin(a)),
            (1.21, 0.018, 0.044),
            copper,
            rotor,
            rot=(a, 0, 0),
        )
        if params["cutaway"] and 1.65 < a < 3.85:
            continue
        box(
            "Winding",
            (0, 0.592 * cos(a), 0.592 * sin(a)),
            (1.44, 0.224, min(0.17, 2.8 / slots)),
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
    if params["cutaway"]:
        for j in range(64):
            a = tau * j / 64
            if 1.65 < a < 3.85:
                continue
            box(
                "Sectioned stator",
                (0, 0.742 * cos(a), 0.742 * sin(a)),
                (1.31, 0.095, 0.075),
                copper if j in (16, 40) else navy,
                stator,
                rot=(a, 0, 0),
            )
    else:
        ring("Stator", 0, 0.79, 1.31, 0.094, navy, stator)
    ring("Race", 0, 0.49, 0.18, 0.091, steel, bearing)
    hub = pivot("Inner race", parent=bearing)
    cage = pivot("Roller cage", parent=bearing)
    ring("Hub", 0, 0.21, 0.21, 0.10, steel, hub)
    box("Shaft key", (0, 0.144, 0), (0.23, 0.056, 0.053), copper, hub, 0.007)
    for j in range(11):
        a = j * tau / 11
        ball("Roller", (0, 0.302 * cos(a), 0.302 * sin(a)), (0.09,) * 3, steel, cage)
    for f in range(length):
        d = sample("explode", f / fps)[0]
        rotor.rotation_euler.x = sample("spin", f / fps)[0]
        hub.rotation_euler.x = rotor.rotation_euler.x
        cage.rotation_euler.x = rotor.rotation_euler.x * 0.35
        key(hub, f, "rotation_euler")
        key(cage, f, "rotation_euler")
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
            prop.rotation_euler.x = 6 * (scene["world_start_s"] + f / fps)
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
    from recipes import RECIPES

    params = (
        RECIPES[asset].validate(obj.get("parameters", {})) if asset in RECIPES else {}
    )
    if asset in RECIPES:
        root["generator"] = asset
        root["recipe_version"] = RECIPES[asset].version
        for name, value in params.items():
            root[name] = value
    if asset == "cf_diver":
        from karst import diver

        return diver(root, sample, fps, length, obj)
    if asset == "cf_survey":
        return zero, 3
    from recipes import STRUCTURES

    if asset in STRUCTURES:
        import structures

        return structures.build(asset, root, sample, fps, length, obj)
    if asset in ("cf_spacecraft", "cf_train", "cf_settlement"):
        from fabrication import BUILD

        return BUILD[asset](root, sample, fps, length, params)
    if asset == "cf_bearing":
        ball("Bearing", zero, (0.24,) * 3, steel, root, n=40)
        return zero, 4.2
    if asset == "cf_motor":
        return motor(root, sample, fps, length, params)
    if asset == "cf_submarine":
        return submarine(root, fps, length, obj["color"])
    if asset == "cf_wreck":
        return wreck(root)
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
        from fabrication import bands, rocky

        if params["rings"]:
            bands(root)
        if params["rocky"]:
            return rocky(root)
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


def submarine(root, fps, length, color):
    """Small survey sub. The synchronized spots live on the moving pressure hull."""
    from kit import loft

    gold = mat(color, 0.25, 0.3, 5)
    porcelain = mat("ebefdd", 0.25, 0.35)
    glass = mat("123046", 0.68, 0.12)
    lamp = mat("dcffff", glow=7)
    axis = (0, pi / 2, 0)
    loft(
        "Survey capsule",
        [
            (-1.69, 0.11, 0.11),
            (-1.3, 0.39, 0.42),
            (-0.76, 0.57, 0.56),
            (0.67, 0.57, 0.56),
            (1.03, 0.465, 0.465),
        ],
        gold,
        root,
        56,
        "X",
    )
    for x, r in [(-1.26, 0.438), (-0.81, 0.581), (0.69, 0.588), (1.04, 0.49)]:
        ring("Gasket", x, r, 0.075, 0.046, navy, root)
    ball("Observation dome", (1.02, 0, 0), (0.48, 0.455, 0.455), glass, root, n=44)
    for angle in [0, pi / 2]:
        points = [
            (
                1.04 + 0.48 * cos(t * 0.13),
                0.456 * sin(t * 0.13) * cos(angle),
                0.456 * sin(t * 0.13) * sin(angle),
            )
            for t in range(-12, 13)
        ]
        for a, b in itertools.pairwise(points):
            beam("Dome rib", a, b, 0.016, steel, root)
    cyl("Hatch", (-0.14, 0, 0.57), 0.3, 0.25, navy, root)
    cyl("Seal", (-0.14, 0, 0.70), 0.33, 0.065, gold, root)
    beam("Telemetry", (-0.49, 0, 0.45), (-0.49, 0, 1.08), 0.027, steel, root)
    ball("Beacon", (-0.49, 0, 1.09), (0.055,) * 3, mat("ff581a", glow=4), root)
    for side in [-1, 1]:
        for x in [-0.51, 0.08]:
            cyl(
                "Viewport rim",
                (x, side * 0.557, 0.035),
                0.164,
                0.06,
                steel,
                root,
                (pi / 2, 0, 0),
            )
            cyl(
                "Viewport",
                (x, side * 0.593, 0.035),
                0.126,
                0.031,
                glass,
                root,
                (pi / 2, 0, 0),
            )
        beam(
            "Runner",
            (-1.13, side * 0.378, -0.64),
            (1.09, side * 0.378, -0.64),
            0.047,
            steel,
            root,
        )
        for x in [-0.76, 0.76]:
            beam(
                "Suspension",
                (x, side * 0.378, -0.64),
                (x, side * 0.34, -0.35),
                0.032,
                navy,
                root,
            )
        box(
            "Diving plane",
            (-1.28, side * 0.5, 0),
            (0.49, 0.76, 0.052),
            gold,
            root,
            0.022,
        )
        cyl("Lamp canister", (0.89, side * 0.51, -0.22), 0.121, 0.52, navy, root, axis)
        cyl(
            "Lamp bezel",
            (1.146, side * 0.51, -0.22),
            0.125,
            0.062,
            porcelain,
            root,
            axis,
        )
        cyl("Lamp lens", (1.18, side * 0.51, -0.22), 0.101, 0.024, lamp, root, axis)
        p = (1.21, side * 0.51, -0.22)
        spot = light(
            "Survey searchlight",
            "SPOT",
            p,
            "d7faff",
            510,
            0.055,
            (7, side * 0.87 + 1.34, -0.74),
        )
        spot.data.spot_size = 0.43
        spot.data.spot_blend = 0.68
        spot.parent = root
    ring("Propulsor shroud", -1.81, 0.357, 0.35, 0.054, navy, root)
    prop = pivot("Screw", (-1.83, 0, 0), root)
    for j in range(5):
        a = j * tau / 5
        box(
            "Blade",
            (0, 0.165 * cos(a), 0.165 * sin(a)),
            (0.075, 0.255, 0.07),
            copper,
            prop,
            0.026,
            rot=(a, 0, 0.38),
        )
    for i in range(length):
        prop.rotation_euler.x = (scene["world_start_s"] + i / fps) * 8
        key(prop, i, "rotation_euler")
    return zero, 6.6


def wreck(root):
    """Broken freighter with rolled hull, exposed frames and collapsed deck gear."""
    hull = pivot("Port list", parent=root)
    hull.rotation_euler = (0.135, 0.032, -0.07)
    rust = mat("874329", 0.54, 0.78, 5)
    oxide = mat("bd7146", 0.34, 0.79, 12)
    plate = mat("45585a", 0.36, 0.78, 7)
    holes = mat("061723", 0.12, 0.88)
    # Irregular bow and torn plating. Frames are separate from the skin.
    stations = [
        (-6.65, 0.055, 2.73),
        (-5.5, 1.04, 2.5),
        (-4, 1.62, 2.28),
        (-2.6, 1.78, 2.14),
        (-1.6, 1.81, 2.1),
        (0, 1.83, 2.1),
        (1.8, 1.83, 2.1),
        (4.3, 1.68, 2.1),
        (5.67, 1.36, 2.03),
        (6.4, 0.59, 1.97),
    ]
    for side in [-1, 1]:
        last = None
        for j, (x, w, z) in enumerate(stations):
            edge = [
                (x + 0.4, side * w * 0.59, -0.47),
                (x + 0.14, side * w * 0.89, 0.72),
                (x, side * w, z),
            ]
            if last:
                mesh(
                    "Rusted hull",
                    last + edge,
                    [(0, 1, 4, 3)] + ([] if j in (4, 5) else [(1, 2, 5, 4)]),
                    rust if j % 3 else oxide,
                    parent=hull,
                )
                beam("Sheer rail", last[2], edge[2], 0.068, plate, hull)
                beam("Rubbing strake", last[1], edge[1], 0.055, oxide, hull)
                if side == 1 and j not in (4, 5, 6):
                    mesh(
                        "Deck",
                        [
                            last[2],
                            edge[2],
                            (x, -w, z),
                            (last[2][0], -last[2][1], last[2][2]),
                        ],
                        [(0, 1, 2, 3)],
                        plate,
                        parent=hull,
                    )
            last = edge
            beam("Rib", edge[1], edge[2], 0.057, rust, hull)
        for x in [-2.4, -2, -1.3, -0.8, -0.32, 0.36, 1.03]:
            beam(
                "Exposed frame",
                (x, 0, 0.41),
                (x, side * 1.78, uniform(1.3, 2.09)),
                0.072,
                oxide,
                hull,
            )
        for x in (-4.92, -4.48, -4.04, -3.59, -3.12):
            y = 1.65 + (x + 4) * (0.38 if x < -4 else 0.09)
            cyl(
                "Porthole",
                (x, y * side, 1.66),
                0.146,
                0.125,
                holes,
                hull,
                (pi / 2, 0, 0),
            )
        for k in range(21):
            x = uniform(-5.3, 5.6)
            y = side * uniform(1.5, 2.3)
            box(
                "Fallen plate",
                (x, y, 0.11),
                (uniform(0.17, 0.79), 0.36, 0.05),
                rust,
                hull,
                rot=(0.5, uniform(-1, 1), x),
            )
    box("Bridge", (3.03, 0, 2.73), (2.6, 2.8, 1.43), plate, hull, 0.06)
    for side in [-1, 1]:
        for j in range(5):
            box(
                "Window",
                (2.09 + j * 0.46, side * 1.402, 2.99),
                (0.34, 0.053, 0.43),
                holes,
                hull,
            )
            box("Window", (1.71, -0.98 + j * 0.49, 3), (0.053, 0.35, 0.44), holes, hull)
    box("Overhang", (2.98, 0, 3.49), (2.93, 3.18, 0.14), rust, hull)
    cyl("Stack", (3.64, 0.38, 4.09), 0.44, 1.74, oxide, hull, (0, 0.29, 0))
    cyl("Stack rim", (3.88, 0.38, 4.91), 0.46, 0.17, holes, hull, (0, 0.29, 0))
    beam("Mast", (-3.36, 0, 1.76), (-1.87, 0.18, 5.62), 0.097, oxide, hull)
    beam("Cross tree", (-2.33, -1.19, 4.56), (-2.33, 1.4, 4.56), 0.055, rust, hull)
    for x, z in [(-5.98, 2.61), (2.58, 3.5)]:
        beam("Stay", (x, 0, z), (-1.87, 0.18, 5.62), 0.022, rust, hull)
    return (0, 0, 2.14), 19
