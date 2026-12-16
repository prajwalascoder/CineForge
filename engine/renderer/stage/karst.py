"""Illustrative karst environment and submerged passage. All coordinates are metres."""

from math import cos, pi, sin
from random import Random

import bpy
from karst_layout import guide, shell
from kit import (
    ball,
    beam,
    box,
    cyl,
    key,
    light,
    line,
    loft,
    mat,
    mesh,
    pivot,
    ramp,
    scene,
    zero,
)
from mathutils import Vector


def mapped(name, vertices, faces, material, cyclic=False, steps=1):
    """Make editable quads with UVs per corner, including the final wrap seam."""
    obj = mesh(name, vertices, faces, material, smooth=True)
    data = obj.data
    if data.validate():
        raise ValueError(f"Invalid faces in {name}")
    uv = data.uv_layers.new(name="Unwrapped")
    if cyclic:
        for i, face in enumerate(data.polygons):
            row, j = divmod(i, steps)
            for index, (u, v) in zip(
                face.loop_indices, ((0, 0), (0, 1), (1, 1), (1, 0)), strict=True
            ):
                uv.data[index].uv = ((row + u) / (len(faces) / steps), (j + v) / steps)
    else:
        for loop in data.loops:
            x, y, _ = vertices[loop.vertex_index]
            uv.data[loop.index].uv = (x * 0.25, y * 0.25)
    return obj


def ridge(seed, edge, rng, full, vista, maps):
    """From the portal to weathered scarps, runoff apron and sheltered understorey."""
    from biome import entrance_grade, field
    from geology import stone
    from woodland import scatter

    n = len(edge)
    steps = 64 if full else 32
    vertices, faces = [], []
    for i in range(steps + 1):
        t = i / steps
        for j, (_, y, z) in enumerate(edge):
            # Warp subsequent layers independently of the mouth. The first ring
            # coincides exactly with the swept cave interior.
            r = 1 + 5.4 * t
            v, h = y * r, 4.3 + (z - 4.3) * r
            fade = min(1, t * 11)
            outcrop = (
                1.3 * field(0.24 * v, 0.28 * h, seed)
                + 0.41 * field(0.47 * v, 1.8 * h, seed + 1)
                + 0.15 * field(3 * v, 4 * h, seed)
            )
            x = 14 * t**2 + fade * outcrop
            h += fade * 0.49 * sin(v * 0.51 + t * 1.5)
            vertices.append((x, v, h))
            if i:
                a = (i - 1) * n + j
                b = (i - 1) * n + (j + 1) % n
                faces.append((a, a + n, b + n, b))
    outer = stone("Escarpment", scene["water_level"], maps.get("rock"))
    mapped("Karst escarpment", vertices, faces, outer, True, n)
    # Trailing growth is confined to sunlit fissures. Sample from the same
    # indexed surface used for the escarpment, never a detached proxy.
    from kit import add
    from woodland import plant

    growth = Random(seed + 4734)
    variants = {}
    for i in range(264 if full else 86):
        x, y, z = growth.choice(vertices)
        if z < 3.2 or z > 22 or abs(y) > 19 or field(y * 0.51, z * 0.44, seed) < 0.08:
            continue
        kind = growth.choice(("fern", "arum", "broadleaf")) if z < 10 else "broadleaf"
        variant = (kind, i % 4)
        if variant not in variants:
            tuft = plant(kind, i % 4 + 439, False)
            variants[variant] = tuft.data
        else:
            tuft = add(kind, variants[variant])
        tuft.location = (x - 0.041, y, z)
        size = growth.uniform(0.39, 1.05) if z < 10 else growth.uniform(1.7, 3.7)
        tuft.scale = (size, size, size)
        tuft.rotation_euler.y = -1.36 if z < 10 else -0.37
        tuft.rotation_euler.z = growth.uniform(-0.75, 0.75)
    # Roots attach at exact cave lip vertices. Irregular twists replace the old
    # equally spaced dangling strands.
    for j in range(44):
        x, y, z = rng.choice([p for p in edge if abs(p[1]) > 2 and p[2] > 3.8])
        path = [(x, y, z)]
        for i in range(rng.randint(5, 17)):
            x -= rng.uniform(-0.025, 0.052)
            y += rng.uniform(-0.09, 0.09)
            z -= rng.uniform(0.047, 0.149)
            path.append((x, y, z))
        line("Tangled root", path, rng.uniform(0.005, 0.021), mat("403020", grain=18))
    ground = stone("Alluvium", scene["water_level"], maps.get("mud"))
    vertices, faces = [], []
    nx, ny = (152, 122) if full else (78, 68)
    for i in range(nx + 1):
        x = -30 + 30.28 * i / nx
        for j in range(ny + 1):
            y = 24 * j / ny - 12
            vertices.append((x, y, entrance_grade(x, y, seed)))
            if i and j:
                k = len(vertices) - 1
                faces.append((k - ny - 2, k - 1, k, k - ny - 1))
    mapped("Valley floor", vertices, faces, ground)
    scatter(seed, full, vista)
    return ground


def cavern(seed, rng, full, vista, maps):
    from geology import deposits, stone

    sides = 156 if full else 80
    vertices, faces = shell(seed, 260 if full else 124, sides)
    rock = stone("Limestone", scene["water_level"], maps.get("rock"))
    calcite = stone("Dripstone", scene["water_level"])
    tunnel = mapped("Limestone passage", vertices, faces, rock, True, sides)
    tunnel["collision_surface"] = "concave"
    bed = ridge(seed, vertices[:sides], rng, full, vista, maps)
    # Fractured ledges above the high-water mark, with two walkable banks.
    for cx in (6.3, 22.4):
        points, quads = [], []
        for i in range(26):
            x = cx + 0.26 * (i - 12)
            y = 2.18 + 0.17 * sin(2.2 * x) + rng.uniform(-0.1, 0.1)
            for j, (dy, z) in enumerate(
                ((0, -0.35), (-0.06, 1.25), (0.21, 1.71), (0.62, 1.78), (3.6, 1.94))
            ):
                points.append((x, y + dy, z + rng.uniform(-0.055, 0.055)))
                if i and j:
                    k = len(points) - 1
                    quads.append((k - 6, k - 1, k, k - 5))
        mapped("Dry shelf", points, quads, bed)
    deposits(vertices, sides, rng, rock, calcite, full, seed)


def flood(level, fps, length, full):
    """Water, moving micro-ripples and a separate extinction volume."""
    water = mat("347f82", 0.18, 0.17, 8).copy()
    water.name = "Brackish surface"
    bs = water.node_tree.nodes["Principled BSDF"].inputs
    bs["Transmission Weight"].default_value = 0.56
    bs["IOR"].default_value = 1.333
    bs["Emission Strength"].default_value = 0.0
    # Direct practical lights still reach the bottom in a short preview light path.
    bs["Alpha"].default_value = 0.48
    n, m = (200, 88) if full else (118, 52)
    points, faces = [], []
    for i in range(n + 1):
        for j in range(m + 1):
            x, y = 27 * i / n, 12 * j / m - 6
            points.append((x, y, level + 0.007 * sin(4 * x + 11 * y)))
            if i and j:
                k = len(points) - 1
                faces.append((k - m - 2, k - 1, k, k - m - 1))
    obj = mapped("Floodline", points, faces, water)
    obj.visible_shadow = False
    obj.visible_glossy = False
    obj.shape_key_add(name="Still")
    for wave, fn in enumerate((sin, cos)):
        block = obj.shape_key_add(name=f"Ripple mode {wave}", from_mix=False)
        block.slider_min = -1
        for i, (x, y, z) in enumerate(points):
            block.data[i].co.z = (
                z + 0.014 * fn(5.6 * x + 2.2 * y) + 0.008 * fn(3.8 * x - 8 * y)
            )
        for f in range(length):
            t = scene["world_start_s"] + f / fps
            block.value = cos(t * 3.8 + wave * pi / 2)
            key(block, f, "value")
    murk = bpy.data.materials.new("Silt attenuation")
    murk.use_nodes = True
    tree = murk.node_tree
    tree.nodes.remove(tree.nodes["Principled BSDF"])
    volume = tree.nodes.new("ShaderNodeVolumeAbsorption")
    volume.inputs["Density"].default_value = 0.88
    volume.inputs["Color"].default_value = (0.15, 0.76, 0.8, 1)
    tree.links.new(volume.outputs[0], tree.nodes["Material Output"].inputs["Volume"])
    box("Flood volume", (13.5, 0, level - 1.2), (27, 12, 2.4), murk)


def silt(rng, fps, length, level):
    """A small instanced particle field. Keep the source points editable."""
    points = [
        (rng.uniform(3, 19), rng.uniform(-2.5, 2.5), rng.uniform(0.06, level - 0.14))
        for _ in range(1600)
    ]
    source = mesh("Suspended sediment", points, [], None)
    graph = bpy.data.node_groups.new("Suspension", "GeometryNodeTree")
    for direction in ("INPUT", "OUTPUT"):
        graph.interface.new_socket(
            name="Geometry", in_out=direction, socket_type="NodeSocketGeometry"
        )
    nodes = graph.nodes
    particle = nodes.new("GeometryNodeMeshIcoSphere")
    particle.inputs["Subdivisions"].default_value = 1
    particle.inputs["Radius"].default_value = 0.004
    tint = nodes.new("GeometryNodeSetMaterial")
    tint.inputs["Material"].default_value = mat("98c5b6", glow=0.45)
    instances = nodes.new("GeometryNodeInstanceOnPoints")
    graph.links.new(
        nodes.new("NodeGroupInput").outputs["Geometry"], instances.inputs["Points"]
    )
    graph.links.new(particle.outputs["Mesh"], tint.inputs["Geometry"])
    graph.links.new(tint.outputs["Geometry"], instances.inputs["Instance"])
    graph.links.new(
        instances.outputs["Instances"], nodes.new("NodeGroupOutput").inputs["Geometry"]
    )
    source.modifiers.new("Drift", "NODES").node_group = graph
    for f in range(0, length + 6, 6):
        t = scene["world_start_s"] + f / fps
        source.location = (0.24 * sin(0.72 * t), 0.15 * sin(t), 0.06 * cos(t))
        key(source, f, "location")


def lamps(power, level):
    light("Valley sun", "SUN", (-7, -4, 6), "ffebc6", 3.9 * power, 0.13)
    light("Sky bounce", "AREA", (-4, 1, 7), "c5ebff", 1050 * power, 6, (1, 1, 2))
    for x, y, z in (
        (0.72, 2.2, 2.75),
        (5.6, 2.78, 2.86),
        (8.5, 2.67, 2.89),
        (21.9, 2.7, 2.85),
    ):
        beam("Lamp pole", (x, y, -0.18), (x, y, z), 0.035, "43433a")
        box("Work lamp", (x, y, z), (0.51, 0.15, 0.34), "262c2e", r=0.036)
        box("Diffuser", (x, y - 0.08, z), (0.45, 0.01, 0.28), mat("ffe2a8", glow=2.5))
        source = light(
            "Work lamp",
            "AREA",
            (x, y - 0.1, z),
            "ffce8c",
            190 * power,
            0.49,
            (x - 0.32, 0, 1),
        )
        source.visible_glossy = False
    for x in (6.2, 10, 13.8, 17.2, 21.6):
        p = (x, 0.84, level - 0.44)
        cyl("Sealed beacon", p, 0.021, 0.094, mat("7beaff", glow=1.24))
        beam("Beacon tether", p, (x, 0.84, -0.4), 0.009, "43433a")
        light(
            "Marker light", "POINT", (x, 0.69, p[2]), "80e2ff", 27 * power, 0.19
        ).visible_glossy = False
    for x in (4, 16.6):
        p = guide(x, level)
        beam("Guide anchor", (x, -0.395, -0.42), p, 0.037, "b1a889")
    line(
        "Fixed guideline",
        [guide(4, level), guide(16.6, level)],
        0.009,
        mat("ffbb33", glow=0.42),
    )


def build(s, fps, length, power, cfg):
    world = s["world"]
    seed = world["seed"]
    level = world["water_level"]
    scene["water_level"] = level
    scene.cycles.sample_clamp_indirect = 3
    full = world["detail"] == "full" or (
        world["detail"] == "auto" and scene["detail"] == "full"
    )
    if cfg["profile"] == "Preview" and not cfg.get("viewport"):
        scene.cycles.use_denoising = True
        scene.cycles.max_bounces = 2
    rng = Random(seed)
    cavern(seed, rng, full, world.get("vista", False), cfg.get("terrain_maps", {}))
    if world.get("vista", False):
        highlands(
            seed,
            full,
            s["shots"][0]["camera"] if s["shots"] else s["camera"],
            cfg.get("terrain_maps", {}).get("rock", {}),
        )
        if (
            s.get("lighting", {}).get("preset", "Daylight") == "Daylight"
            and s.get("environment", {}).get("time_of_day") != "night"
        ):
            from uplands import daylight

            daylight(scene.world.node_tree)
    flood(level, fps, length, full)
    silt(rng, fps, length, level)
    lamps(power, level)


def limb(root, name, radius, length, color, accent):
    body = pivot(name, parent=root)
    loft(
        name + " sleeve",
        [
            (z * length, radius * w, radius * w)
            for z, w in (
                (-0.11, 0.63),
                (0, 0.97),
                (0.24, 1.05),
                (0.66, 0.93),
                (0.95, 0.8),
                (1.09, 0.43),
            )
        ],
        color,
        body,
        n=20,
    )
    cyl(
        "Reflective cuff",
        (0, 0, 0.75 * length),
        radius * 0.925,
        length * 0.13,
        accent,
        body,
        n=24,
    )
    return body


def pose(bone, a, b, f):
    bone.location = a
    bone.rotation_mode = "QUATERNION"
    bone.rotation_quaternion = (b - a).to_track_quat("Z", "Y")
    key(bone, f, "location", "rotation_quaternion")


def equip(root, accent):
    hood = mat("17222b", 0.08, 0.48, 57)
    alloy = mat("95a6a8", 0.73, 0.35)
    axis = (0, pi / 2, 0)
    for side in (-1, 1):
        y = side * 0.107
        tank = pivot("Air cylinder", (0.092, y, 0.19), root)
        loft(
            "Pressure vessel",
            [
                (-0.33, 0.05, 0.05),
                (-0.31, 0.083, 0.083),
                (-0.28, 0.086, 0.086),
                (0.23, 0.086, 0.086),
                (0.27, 0.071, 0.071),
                (0.3, 0.03, 0.03),
            ],
            alloy,
            tank,
            32,
            "X",
        )
        for x in (-0.22, 0.14, 0.2):
            cyl(
                "Tank strap",
                (x, 0, 0),
                0.091,
                0.044,
                accent if x > 0.15 else hood,
                tank,
                axis,
            )
        cyl("Valve", (0.33, 0, 0), 0.028, 0.072, alloy, tank, axis)
        line(
            "Breathing hose",
            [
                (0.425, y, 0.19),
                (0.48, y * 1.33, 0.17),
                (0.57, y * 1.43, 0.04),
                (0.6, y * 1.37, -0.09),
                (0.584, 0, -0.115),
            ],
            0.015,
            hood,
            root,
        )
        line(
            "Shoulder webbing",
            [
                (0.18, y, 0.13),
                (0.31, y, 0.15),
                (0.39, y, 0.085),
                (0.41, y, -0.06),
                (0.28, y, -0.12),
                (-0.08, y, -0.12),
            ],
            0.019,
            hood,
            root,
        )
    ball("Neoprene hood", (0.484, 0, 0.016), (0.19, 0.136, 0.149), hood, root)
    ball("Helmet", (0.521, 0, 0.077), (0.169, 0.153, 0.143), accent, root)
    for sign in (-1, 1):
        ball(
            "Mask seal", (0.64, sign * 0.053, 0.005), (0.043, 0.076, 0.063), hood, root
        )
        ball(
            "Tempered visor",
            (0.66, sign * 0.053, 0.006),
            (0.032, 0.062, 0.049),
            mat("2c5060", 0.34, 0.089),
            root,
        )
    cyl("Regulator", (0.626, 0, -0.095), 0.055, 0.123, hood, root, axis)
    cyl("Regulator cap", (0.692, 0, -0.095), 0.041, 0.02, alloy, root, axis)
    cyl("Torch", (0.628, 0, 0.178), 0.041, 0.176, hood, root, axis)
    cyl(
        "Torch lens",
        (0.721, 0, 0.178),
        0.033,
        0.015,
        mat("e8fcff", glow=12),
        root,
        axis,
    )
    lamp = light(
        "Helmet lamp", "SPOT", (0.734, 0, 0.174), "dcfaff", 150, 0.046, (3, -0.1, -0.17)
    )
    lamp.parent = root
    lamp.data.spot_size = 0.87
    lamp.data.spot_blend = 0.64
    bounce = light("Torch spill", "POINT", (0.773, -0.154, 0.162), "d0f7ff", 7, 0.115)
    bounce.parent = root
    bounce.visible_glossy = False
    companion = light(
        "Camera light", "AREA", (-0.78, -1.12, 0.015), "b2e7ff", 50, 0.8, (0.12, 0, 0)
    )
    companion.parent = root
    companion.visible_glossy = False


def diver(root, sample, fps, length, obj):
    """Wet-suited adult with articulated hips, knees, elbows and tactile line contact."""
    level = scene["water_level"]
    disturbance = scene.objects["Floodline"].modifiers.new("Diver wake", "WAVE")
    disturbance.start_position_object = root
    disturbance.height = 0.036
    disturbance.width = 0.32
    disturbance.speed = 0.65 / fps
    disturbance.narrowness = 7
    disturbance.falloff_radius = 1.84
    suit = mat("27343e", 0.08, 0.32, 56)
    rubber = mat("11191f", 0.05, 0.55)
    accent = mat(obj["color"], 0.18, 0.25)
    loft(
        "Drysuit",
        [
            (-0.23, 0.109, 0.069),
            (-0.15, 0.168, 0.123),
            (-0.013, 0.152, 0.125),
            (0.187, 0.186, 0.153),
            (0.31, 0.212, 0.144),
            (0.386, 0.164, 0.12),
            (0.441, 0.084, 0.084),
        ],
        suit,
        root,
        32,
        "X",
    )
    loft(
        "Harness",
        [(-0.084, 0.165, 0.141), (-0.016, 0.17, 0.142)],
        rubber,
        root,
        32,
        "X",
    )
    equip(root, accent)
    for side in (-1, 1):
        thigh = limb(root, "Thigh", 0.083, 0.427, suit, rubber)
        shin = limb(root, "Shin", 0.069, 0.416, suit, accent)
        boot = pivot("Heel", parent=root)
        ball("Boot", (-0.056, 0, 0), (0.147, 0.062, 0.065), rubber, boot)
        loft(
            "Fin blade",
            [
                (-0.482, 0.089, 0.011),
                (-0.451, 0.102, 0.012),
                (-0.276, 0.086, 0.016),
                (-0.085, 0.063, 0.025),
            ],
            rubber,
            boot,
            16,
            "X",
        )
        for edge in (-1, 1):
            beam(
                "Fin rib",
                (-0.41, edge * 0.076, 0),
                (-0.128, edge * 0.046, 0),
                0.009,
                accent,
                boot,
            )
        shoulder = Vector((0.295, 0.17 * side, -0.011))
        upper = limb(root, "Upper arm", 0.068, 0.30, accent, suit)
        forearm = limb(root, "Forearm", 0.056, 0.28, suit, accent)
        palm = pivot("Glove", parent=root)
        ball(
            "Metacarpals", (0, 0.017 * side, 0.022), (0.068, 0.044, 0.034), rubber, palm
        )
        for i in range(4):
            x = 0.021 * (i - 1.5)
            line(
                "Glove finger",
                [
                    (x, 0.013 * side, 0.042),
                    (x, -0.027 * side, 0.024),
                    (x, -0.031 * side, -0.021),
                    (x, 0.007 * side, -0.028),
                ],
                0.012,
                rubber,
                palm,
            )
        ball(
            "Thumb", (-0.023, 0.036 * side, -0.006), (0.049, 0.017, 0.017), rubber, palm
        )
        for f in range(length):
            t = f / fps + scene["world_start_s"]
            phase = t * 4.86 + (pi if side > 0 else 0)
            hip = Vector((-0.124, 0.087 * side, 0))
            a = 0.19 * sin(phase) - 0.051
            b = 0.25 * sin(phase - 0.58) + 0.134
            knee = hip + Vector((-0.427 * cos(a), 0.014 * side, 0.427 * sin(a)))
            ankle = knee + Vector((-0.416 * cos(b), 0.016 * side, 0.416 * sin(b)))
            pose(thigh, hip, knee, f)
            pose(shin, knee, ankle, f)
            boot.location = ankle
            boot.rotation_euler.y = b + 0.082 * cos(phase)
            key(boot, f, "location", "rotation_euler")
            # Slide a gloved hand on the stationary line. The elbow follows a
            # two-link solve, so the arm cannot stretch to reach the line.
            origin = Vector(sample("location", f / fps, obj["position"]))
            hand = (
                Vector(guide(origin.x + 0.657 + 0.078 * sin(phase * 0.5), level))
                - origin
                if side < 0
                else Vector(
                    (0.72 + 0.048 * cos(phase), 0.295, -0.159 + 0.061 * sin(phase))
                )
            )
            d = hand - shoulder
            if d.length >= 0.58 or d.length <= 0.02:
                raise ValueError("Guide outside the swimmer's arm span")
            u = d.normalized()
            axis = Vector((0, 0.4 * side, -1))
            bend = (axis - axis.dot(u) * u).normalized()
            reach = (d.length**2 + 0.30**2 - 0.28**2) / (2 * d.length)
            elbow = shoulder + u * reach + bend * (0.30**2 - reach**2) ** 0.5
            pose(upper, shoulder, elbow, f)
            pose(forearm, elbow, hand, f)
            palm.location = hand
            key(palm, f, "location")
    # Release from a moving regulator, then drift in world space until surfacing.
    rng = Random(72)
    for i in range(26):
        r = rng.uniform(0.004, 0.018)
        bubble = ball(
            "Exhaled air",
            zero,
            (r, r, 0.8 * r),
            mat("85d2da", 0.42, 0.08, glow=0.51),
            n=8,
        )
        for f in range(length):
            t = f / fps
            elapsed = (t + i * 0.059) % 1.55
            source = Vector(sample("location", max(0, t - elapsed), obj["position"]))
            bubble.location = source + Vector(
                (
                    0.69 + 0.051 * sin(9 * elapsed + i),
                    0.042 * cos(i) + 0.045 * sin(15 * elapsed),
                    -0.1 + 0.64 * elapsed,
                )
            )
            size = float(bubble.location.z < level - 0.015 and t >= elapsed)
            bubble.scale = (size,) * 3
            key(bubble, f, "location", "scale")
    return zero, 3


def highlands(seed, full, camera, maps):
    """A kilometre-wide field with shared boundaries, canopy instances and distance haze."""
    from karst_layout import terrain_tiles
    from uplands import escarpments, uplift

    hills = bpy.data.materials.new("Upland karst")
    hills.use_nodes = True
    tree = hills.node_tree
    nodes = tree.nodes
    nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.88
    slope = nodes.new("ShaderNodeSeparateXYZ")
    tree.links.new(
        nodes.new("ShaderNodeNewGeometry").outputs["Normal"], slope.inputs[0]
    )
    cliff = ramp(tree, slope.outputs["Z"], [(0.31, "ffffff"), (0.68, "000000")])
    distance = nodes.new("ShaderNodeMath")
    distance.operation = "MULTIPLY"
    distance.inputs[1].default_value = -0.0028
    beyond = nodes.new("ShaderNodeMath")
    beyond.operation = "MAXIMUM"
    fade = nodes.new("ShaderNodeMath")
    fade.operation = "SUBTRACT"
    tree.links.new(
        nodes.new("ShaderNodeCameraData").outputs["View Distance"], fade.inputs[0]
    )
    fade.inputs[1].default_value = 85
    tree.links.new(fade.outputs[0], beyond.inputs[0])
    beyond.inputs[1].default_value = 0
    tree.links.new(beyond.outputs[0], distance.inputs[0])
    transmission = nodes.new("ShaderNodeMath")
    transmission.operation = "EXPONENT"
    tree.links.new(distance.outputs[0], transmission.inputs[0])
    blend = nodes.new("ShaderNodeMixShader")
    tree.links.new(transmission.outputs[0], blend.inputs[0])
    haze = nodes.new("ShaderNodeEmission")
    escarpments(tree, maps, cliff, haze)
    relief = uplift(full)
    tree.links.new(haze.outputs[0], blend.inputs[1])
    tree.links.new(nodes["Principled BSDF"].outputs[0], blend.inputs[2])
    tree.links.new(blend.outputs[0], nodes["Material Output"].inputs["Surface"])
    # The nearest tiles have 1/6 the sample spacing of the outermost tiles.
    # Bound scene-wide density by the opening camera's ground sampling distance.
    width = (
        max(1, abs((camera.get("position") or (71, 0, 0))[0]))
        * camera.get("sensor_mm", 36)
        / camera["focal_length_mm"]
    )
    resolution = 56 if full else 36 if width < 55 else 24
    for (i, j), points, quads in terrain_tiles(seed, resolution):
        tile = mapped(f"Ridge {i}.{j}", points, quads, hills)
        tile["grid_spacing_m"] = points[1][1] - points[0][1]
        relief(tile, points)
