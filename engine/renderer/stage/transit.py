"""Metric public interiors and baggage transport. +X is direction of travel."""

import json
from math import cos, pi, radians, sin, tau
from pathlib import Path

from kit import (
    amber,
    beam,
    box,
    cyl,
    inscription,
    ivory,
    key,
    light,
    line,
    mat,
    mesh,
    navy,
    pivot,
    rubber,
    scene,
    steel,
    zero,
)
from mathutils import Vector

trim = mat("95a0a3", 0.57, 0.31)
wall = mat("d7d2bf", rough=0.68, grain=17)
fabric = mat("164457", rough=0.91, grain=66)
lamp = mat("ffefcf", glow=3.5)
sky = mat("c0e1ff", glow=2.4)
sign = mat("102f40", rough=0.4)
ink = mat("f2ebd1", glow=0.76)


def set_lighting(env, power, preview):
    scene.world.node_tree.nodes["Background"].inputs[1].default_value = 0.19 * power
    scene.cycles.diffuse_bounces = 1
    if preview and scene.cycles.samples <= 4:
        # Keep direct shadow rays for preview. Tiny emissive fixtures should
        # not compete with matching large practical lights for light samples.
        import bpy

        for material in bpy.data.materials:
            material.cycles.emission_sampling_method = "NONE"
        scene.cycles.max_bounces = 0
        if env != "chartroom":
            # One broad directional key through the roof in the motion proxy.
            for o in scene.objects:
                if o.name.split(".")[0] in (
                    "Ceiling",
                    "Warm channel",
                    "Ventilation rail",
                    "Beam",
                    "Recess",
                    "Diffuser",
                    "Continuous bin",
                    "Lining",
                    "Glazing",
                    "Spandrel",
                    "Mullion",
                    "Headliner",
                    "Overhead",
                    "Roof",
                ):
                    o.visible_shadow = False
            scene.world.cycles.sampling_method = "NONE"
            for material in bpy.data.materials:
                if material.use_nodes:
                    bs = material.node_tree.nodes.get("Principled BSDF")
                    if bs and not bs.inputs["Emission Strength"].default_value:
                        bs.inputs["Emission Strength"].default_value = 0.13 * power
            light("Skylight", "SUN", (3, -1, 3.6), "fff9ef", 3.2 * power, 0.15)
            scene.cycles.use_fast_gi = True
            scene.cycles.ao_bounces_render = 0
            scene.world.light_settings.ao_factor = 0.55
            scene.world.light_settings.distance = 0.7
            return
    scene.cycles.sample_clamp_indirect = 3
    if env == "chartroom":
        light("Map key", "SUN", (-2, -4, 7), "fff4df", 1.9 * power, 0.24)
    elif env == "cabin":
        for i in [-4, -1, 2]:
            light(
                "Reading strip",
                "AREA",
                (i, 0, 2.12),
                "ffebce",
                42 * power,
                2.5,
                (i, 0, 0.2),
            )
            for side in (-1, 1):
                light(
                    "Window wash",
                    "AREA",
                    (i, side * 1.56, 1.31),
                    "d3e8ff",
                    28 * power,
                    1.5,
                    (i, 0, 1),
                )
    else:
        light("Roof diffuser", "SUN", (5, 5, 8), "eaf5ff", 2 * power, 0.23)
        for i in [-3, 2] if env == "sorting" else range(-14, 16, 5):
            light(
                "Window wash",
                "AREA",
                (i, 2.45, 2.8),
                "d3eaff",
                220 * power,
                3.7,
                (i, 0, 1),
            )
            light(
                "Service strip",
                "AREA",
                (i, -1.8, 3.05),
                "fff0de",
                180 * power,
                3.4,
                (i, 0, 0.96),
            )


def station(env):
    floor = mat("646e71", 0.09, 0.46, 2.4)
    sorting = env == "sorting"
    box("Terrazzo", (0, 0, -0.06), (72, 12, 0.12), floor)
    box("Ceiling", (0, 0, 3.7), (72, 12, 0.14), wall)
    box("Back wall", (-31, 0, 1.8), (0.18, 12, 3.6), wall)
    for y in (-5.5, 3):
        box("Spandrel", (0, y, 0.41), (72, 0.21, 0.82), wall)
        box(
            "Glazing",
            (0, y, 2.21),
            (72, 0.12, 2.80),
            sky if not sorting else mat("4b5b60", grain=2),
        )
        for z in (0.13, 0.85, 1.05, 2.84, 3.52):
            box("Horizontal rail", (0, y - 0.13, z), (72, 0.09, 0.045), trim)
    for i in range(-15, 16):
        x = i * 2
        box("Joint", (x, 0, 0.001), (0.009, 12, 0.001), navy)
        box("Mullion", (x, 2.9, 2.1), (0.075, 0.22, 2.88), steel)
        box("Beam", (x, 0, 3.51), (0.11, 11, 0.24), wall)
        if i % 2:
            beam("Brace", (x, 2.71, 0.83), (x + 1.88, 2.71, 3.51), 0.07, trim)
        if i % 3 == 0:
            for side in (-1, 1):
                box(
                    "Standoff", (x + side * 0.65, 1.97, 3.31), (0.014, 0.03, 0.6), steel
                )
            box("Wayfinding", (x, 1.97, 2.86), (1.9, 0.087, 0.41), sign, r=0.03)
            inscription(
                "Gate",
                "BAGGAGE   /   04" if sorting else "GATES    20 — 24    >",
                (x, 1.91, 2.86),
                (pi / 2, 0, 0),
                0.144,
                ink,
            )
        if not sorting:
            box("Threshold light", (x, 1.47, 0.006), (1.92, 0.025, 0.005), lamp)
    for y in (-1.35, 1.25):
        box("Recess", (0, y, 3.36), (61, 0.26, 0.08), navy)
        box("Diffuser", (0, y, 3.31), (61, 0.14, 0.035), lamp)
    if sorting:
        for i in range(-5, 6):
            box(
                "Loading door",
                (i * 2, 2.71, 1.41),
                (1.73, 0.13, 2.82),
                mat("6c7776", 0.17, 0.58, 6),
            )
            for j in range(12):
                box("Slat", (i * 2, 2.63, 0.2 + j * 0.21), (1.72, 0.027, 0.019), steel)
            box("Kick plate", (i * 2, 2.6, 0.15), (1.7, 0.08, 0.22), navy)
            box("Caution stripe", (i * 2, 2.6, 1.1), (1.72, 0.06, 0.078), amber)
        for y in (-5, 5):
            box("Bulkhead", (0, y, 1.78), (19, 0.1, 3.56), wall)
        box("Service wall", (-4, 0, 1.78), (0.1, 11, 3.56), wall)
        for z in (0.4, 1.65, 2.1):
            cyl("Supply duct", (-3.8, 0, z), 0.074, 10, steel, rot=(pi / 2, 0, 0))
        for i in range(-14, 15):
            box(
                "Safety marking",
                (-0.55, i * 0.36, 0.003),
                (0.13, 0.19, 0.004),
                mat("da9535"),
                rot=(0, 0, 0.35),
            )
    else:
        for i in range(-8, 8):
            for j in range(3):
                x = 4 * i + 0.56 * j
                box("Frame", (x, 2.3, 0.22), (0.07, 0.38, 0.42), trim)
                box("Bench", (x, 2.21, 0.44), (0.535, 0.52, 0.095), fabric, r=0.038)
                box(
                    "Backrest",
                    (x, 2.46, 0.67),
                    (0.535, 0.096, 0.54),
                    fabric,
                    r=0.041,
                    rot=(-0.18, 0, 0),
                )


def cabin():
    box("Aisle carpet", (0, 0, -0.05), (18, 4, 0.10), mat("334550", grain=42))
    for side in (-1, 1):
        y = side * 1.75
        box("Lining", (0, y, 1.1), (18, 0.13, 2.2), wall)
        box("Continuous bin", (0, side * 1.12, 1.99), (18, 0.99, 0.41), wall, r=0.14)
        box("Ventilation rail", (0, side * 0.52, 2.09), (18, 0.18, 0.09), trim)
        box("Warm channel", (0, side * 0.52, 2.02), (18, 0.074, 0.05), lamp)
        for i in range(-7, 7):
            x = i * 1.04
            box(
                "Surround",
                (x - 0.43, y * 0.95, 1.24),
                (0.46, 0.11, 0.68),
                trim,
                r=0.052,
            )
            box(
                "Porthole",
                (x - 0.43, y * 0.91, 1.24),
                (0.336, 0.11, 0.54),
                sky,
                r=0.053,
            )
            box(
                "Bin door",
                (x, side * 0.635, 1.99),
                (1.025, 0.08, 0.32),
                wall,
                r=0.035,
                rot=(side * 0.14, 0, 0),
            )
            box("Latch", (x, side * 0.58, 1.94), (0.16, 0.027, 0.034), navy)
            if i > 0:
                continue  # Leave the forward vestibule clear for the aisle dolly.
            for seat in (0.69, 1.29):
                q = side * seat
                box("Pedestal", (x - 0.39, q, 0.18), (0.24, 0.11, 0.36), trim)
                box("Squab", (x - 0.36, q, 0.37), (0.52, 0.505, 0.123), fabric, r=0.057)
                box(
                    "Seat back",
                    (x - 0.606, q, 0.87),
                    (0.123, 0.505, 1.01),
                    fabric,
                    r=0.057,
                    rot=(0, -0.065, 0),
                )
                box(
                    "Head cover",
                    (x - 0.61, q, 1.29),
                    (0.139, 0.41, 0.217),
                    mat("b1c1bd", grain=50),
                    r=0.045,
                    rot=(0, -0.065, 0),
                )
                box("Table", (x - 0.68, q, 0.93), (0.045, 0.4, 0.32), trim, r=0.021)
                box(
                    "Armrest",
                    (x - 0.42, q - side * 0.26, 0.625),
                    (0.39, 0.053, 0.056),
                    navy,
                    r=0.02,
                )
    box("Headliner", (0, 0, 2.27), (18, 4, 0.17), wall)
    box("Galley", (-7.84, 0, 1.1), (0.4, 4, 2.2), wall)
    box("Door", (-7.62, 0, 1.04), (0.08, 0.96, 2.08), navy)
    inscription(
        "Wayfinding", "EXIT", (-7.56, 0, 1.92), (pi / 2, 0, pi / 2), 0.148, lamp
    )


def case(parent, color):
    shell = mat(color, 0.17, 0.42, 9)
    box("Hard shell", (0, 0, 0.32), (0.255, 0.365, 0.505), shell, parent, 0.052)
    for signum in (-1, 1):
        for j in range(-2, 3):
            box(
                "Fluting",
                (signum * 0.126, 0.059 * j, 0.32),
                (0.018, 0.029, 0.364),
                shell,
                parent,
                0.008,
            )
        for x in (-0.088, 0.088):
            box(
                "Fork",
                (x, 0.139 * signum, 0.076),
                (0.055, 0.048, 0.05),
                navy,
                parent,
                0.012,
            )
    for x in (-0.02, 0.02):
        box("Zip band", (x, 0, 0.32), (0.013, 0.369, 0.511), rubber, parent, 0.006)
    box(
        "Routing tag",
        (0.058, -0.187, 0.415),
        (0.078, 0.009, 0.178),
        ivory,
        parent,
        0.004,
    )
    for j in range(6):
        box(
            "Barcode",
            (0.058, -0.193, 0.39 + j * 0.009),
            (0.054, 0.003, 0.004),
            navy,
            parent,
        )


def roller(root, obj, sample, fps, length):
    # Shared local contact anchor, independent of gait and character height.
    bag = pivot("Cabin baggage", (-0.27, -0.45, 0), root)
    case(bag, obj["color"])
    for side in (-1, 1):
        beam(
            "Extension",
            (0.055, side * 0.08, 0.566),
            (0.191, side * 0.08, 0.945),
            0.011,
            steel,
            bag,
        )
    beam("Grip", (0.191, -0.09, 0.945), (0.191, 0.09, 0.945), 0.016, rubber, bag)
    wheels = []
    for x in (-0.088, 0.088):
        for y in (-0.139, 0.139):
            hub = pivot("Caster", (x, y, 0.034), bag)
            cyl("Tread", zero, 0.034, 0.04, rubber, hub, (pi / 2, 0, 0), 16)
            cyl("Hub", zero, 0.016, 0.042, trim, hub, (pi / 2, 0, 0), 12)
            wheels.append(hub)
    curve = next(
        c
        for c in root.animation_data.action.fcurves
        if c.data_path == "location" and c.array_index == 0
    )
    for f in range(length):
        angle = (curve.evaluate(f) - obj["position"][0]) / (0.034 * root.scale.x)
        for wheel in wheels:
            wheel.rotation_euler.y = angle
            key(wheel, f, "rotation_euler")


def transport(t, duration):
    # Constant belt pitch except for the eased hand-inspection pause.
    u = t / duration
    if u < 0.4:
        return -0.31 - 4.8 * (0.4 - u) ** 2
    return -0.31 + 6.8 * max(0, u - 0.56) ** 2


def belt(root, fps, length):
    for side in (-1, 1):
        box(
            "Side channel",
            (side * 0.338, 0, -0.083),
            (0.074, 8.8, 0.155),
            trim,
            root,
            0.02,
        )
        box("Safety stripe", (side * 0.377, 0, -0.07), (0.005, 8.8, 0.032), amber, root)
        for j in range(-4, 5):
            box("Foot", (side * 0.283, j, -0.357), (0.063, 0.093, 0.546), steel, root)
    box("Belt", (0, 0, -0.037), (0.625, 8.68, 0.071), rubber, root)
    ribs = pivot("Belt splices", parent=root)
    for i in range(-13, 14):
        box("Cleat", (0, i * 0.245, 0), (0.614, 0.012, 0.004), mat("5b6467"), ribs)
    rollers = []
    for y in (-4.3, 4.3):
        rollers.append(
            cyl("Drum", (0, y, -0.11), 0.106, 0.605, steel, root, (0, pi / 2, 0))
        )
    cases = []
    for i, c in enumerate(("c05a31", "286880", "47605e", "a26c49", "526c8d")):
        item = pivot("Checked bag", parent=root)
        case(item, c)
        item.rotation_euler.y = pi / 2
        beam("Loop", (-0.216, -0.07, 0.12), (-0.216, -0.07, 0.24), 0.014, rubber, item)
        for z in (0.12, 0.24):
            beam("Anchor", (-0.117, -0.07, z), (-0.216, -0.07, z), 0.012, rubber, item)
        cases.append(item)
    for f in range(length):
        travel = transport(f / fps, length / fps)
        for i, item in enumerate(cases):
            item.location = (-0.32, travel + (i - 2) * 1.05, 0.14)
            key(item, f, "location")
        ribs.location.y = travel
        key(ribs, f, "location")
        for drum in rollers:
            drum.rotation_euler.x = -travel / 0.106
            key(drum, f, "rotation_euler")
    return (0, 0, 0.29), 3.4


def chart(root, s, length):
    """Flat local equirectangular chart. Real outlines, illustrative connection."""
    from kit import ramp

    (lon, lat), (lon2, lat2) = s["route"]
    c = cos(radians((lat + lat2) / 2))
    scale = min(4.8 / max(0.01, abs(lon2 - lon) * c), 2.9 / max(0.01, abs(lat2 - lat)))

    def xy(x, y):
        return ((x - (lon + lon2) / 2) * scale * c, (y - (lat + lat2) / 2) * scale)

    sea = mat("143549", rough=0.84, grain=35)
    box("Water", zero, (16, 11, 0.02), sea, root)
    earth = mat("53674d", grain=5)
    tree = earth.node_tree
    noise = tree.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 2.9
    noise.inputs["Detail"].default_value = 8
    tree.links.new(
        tree.nodes.new("ShaderNodeTexCoord").outputs["Object"], noise.inputs["Vector"]
    )
    tint = ramp(
        tree,
        noise.outputs["Fac"],
        [(0.26, "304b3c"), (0.47, "546d53"), (0.6, "8e8760"), (0.72, "d3c9ae")],
    )
    tree.links.new(tint, tree.nodes["Principled BSDF"].inputs["Base Color"])
    data = Path(__file__).resolve().parents[3] / "assets/builtin/land.geojson"
    shore = mat("68989c", rough=0.85)
    for feature in json.loads(data.read_bytes())["features"]:
        geom = feature["geometry"]
        polys = geom["coordinates"]
        for outer, *holes in [polys] if geom["type"] == "Polygon" else polys:
            vertices = [(*xy(x, y), 0.025) for x, y in outer[:-1]]
            if len(vertices) < 3 or any(
                min(v[a] for v in vertices) > 8 or max(v[a] for v in vertices) < -8
                for a in (0, 1)
            ):
                continue
            mesh(
                "Natural Earth",
                vertices,
                [tuple(range(len(vertices)))],
                earth,
                parent=root,
            )
            line("Coast", vertices, 0.008, shore, root, True)
    grid = mat("749092")
    for i in range(-7, 8):
        line("Grid", [(i, -5, 0.03), (i, 5, 0.03)], 0.003, grid, root)
        line("Grid", [(-7, i, 0.03), (7, i, 0.03)], 0.003, grid, root)
    a, b = xy(lon, lat)
    track = []
    for i in range(101):
        u = i / 100
        bow = 0.19 * sin(pi * u)
        track.append((a * (1 - 2 * u) + b * bow, b * (1 - 2 * u) - a * bow, 0.08))
    gold = mat("ffc25e", glow=1.15)
    line("Guide", track, 0.009, ink, root)
    path = line("Journey", track, 0.029, gold, root)
    marker = cyl("Progress", zero, 0.072, 0.033, ink, root)
    for f in range(length):
        u = max(0, min(1, (f / max(length - 1, 1) - 0.085) / 0.81))
        u = u * u * (3 - 2 * u)
        path.data.bevel_factor_end = u
        key(path.data, f, "bevel_factor_end")
        j = min(99, int(u * 100))
        marker.location = Vector(track[j]).lerp(Vector(track[j + 1]), 100 * u - j)
        key(marker, f, "location")
    for (x, y, z), label in zip((track[0], track[-1]), s["labels"]):
        cyl("Station", (x, y, z), 0.088, 0.04, gold, root)
        line(
            "Locator",
            [
                (x + 0.15 * cos(k * tau / 64), y + 0.15 * sin(k * tau / 64), z)
                for k in range(64)
            ],
            0.013,
            ink,
            root,
            True,
        )
        y += 0.41 if y >= 0 else -0.41
        box("Key", (x, y, 0.093), (max(1.5, 0.193 * len(label)), 0.4, 0.02), sign, root)
        inscription("Destination", label.upper(), (x, y, 0.115), zero, 0.25, ink, root)
    return zero, 12


def street(seed):
    from random import Random

    from structures import tower

    rng = Random(seed)
    light("Morning", "SUN", (-5, -9, 9), "fff3de", 3, 0.035)
    box("Asphalt", (0, 0, -0.065), (260, 16, 0.13), mat("41454a", rough=0.83, grain=6))
    glass = mat("536774", metal=0.47, rough=0.23)
    for i in range(-9, 10):
        box("Pavement", (i * 12, 6.5, 0.055), (11.98, 3, 0.11), wall)
        base = pivot("Street frontage", (i * 12, 13, 0))
        tower(base, 11.9, 10, rng.uniform(10, 32), glass, rng, False)
        cyl("Post", (i * 12, 5.4, 2.1), 0.05, 4.2, steel)
        box("Lantern", (i * 12, 5, 4.2), (0.19, 0.87, 0.14), lamp)
        for j in range(3):
            box("Lane", (i * 12 + j * 4, -1.8, 0.001), (2, 0.11, 0.002), ivory)
