"""Opt-in physical stage. Metres, linear radiance, AgX output."""

import random
from math import pi

import bpy
from kit import (
    amber,
    beam,
    box,
    dark,
    inscription,
    key,
    light,
    line,
    mat,
    navy,
    pivot,
    ramp,
    scene,
    steel,
    texture_image,
)


def sky_layers(tree, sky, coord, cfg, bg, fps, n):
    # High stratus in direction space. Offset the field, never the film plane.
    if not cfg["clouds"]:
        return
    tex = tree.nodes.new("ShaderNodeTexNoise")
    tex.inputs["Scale"].default_value = 3
    tex.inputs["Detail"].default_value = 6
    vec = tree.nodes.new("ShaderNodeMapping")
    vec.inputs["Scale"].default_value = (1.4, 1.4, 6)
    tree.links.new(coord.outputs["Normal"], vec.inputs[0])
    tree.links.new(vec.outputs[0], tex.inputs[0])
    for f in (0, n - 1):
        vec.inputs[1].default_value.x = (
            cfg["wind"] * 0.004 * (scene["world_start_s"] + f / fps)
        )
        key(vec.inputs[1], f, "default_value")
    mask = ramp(tree, tex.outputs[0], [(0.4, (0, 0, 0)), (0.63, (cfg["clouds"],) * 3)])
    mix = tree.nodes.new("ShaderNodeMixRGB")
    tree.links.new(mask, mix.inputs[0])
    tree.links.new(sky, mix.inputs[1])
    mix.inputs[2].default_value = (1.65, 1.47, 1.38, 1)
    tree.links.new(mix.outputs[0], bg.inputs[0])


def area(label, p, target, size, color, watts):
    o = light(label, "AREA", p, color, watts, size[0], target)
    o.data.shape = "RECTANGLE"
    o.data.size_y = size[1]
    return o


def illuminate(cfg, power, env, fast):
    rig = cfg["rig"]
    scene.view_settings.exposure = cfg["exposure"]
    scene.view_settings.use_white_balance = True
    scene.view_settings.white_balance_temperature = cfg["kelvin"]
    scene.cycles.use_denoising = cfg["denoise"]
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.max_bounces = 2 if fast else 6
    scene.cycles.diffuse_bounces = 1 if fast else 3
    scene.cycles.sample_clamp_indirect = 3
    for o in list(scene.objects):
        if o.type == "LIGHT" and o.name in (
            "Last light",
            "Sun through louvers",
            "Window",
            "Practical",
            "Pool",
            "Key strip",
            "Glacial rim",
            "Edge",
        ):
            bpy.data.objects.remove(o, do_unlink=True)
    bg = scene.world.node_tree.nodes["Background"]
    if rig in ("investigation", "daylight", "corporate"):
        bg.inputs[1].default_value = 0.2 * power
        daylight = rig == "daylight"
        warm = "ffd7a1" if rig == "investigation" else "e0ebff"
        area(
            "Window return",
            (0.56, 2.61, 1.94),
            (0.05, -0.2, 1),
            (2.92, 1.82),
            "c2e2ff",
            (310 if daylight else 143) * power,
        )
        area(
            "Window key",
            (1.8, -3.4, 2.64),
            (-0.25, 0, 1),
            (3, 2.5),
            "e2ecff",
            (240 if daylight else 84) * power,
        )
        light(
            "Desk practical",
            "POINT",
            (0.945, -0.724, 1.229),
            "ffbc71",
            13 * power,
            0.085,
        )
        for i in (-9, -6, -3.77):
            area(
                "Corridor pool",
                (i, -0.15, 2.86),
                (i - 0.5, -0.72, 0),
                (1.46, 0.31),
                warm,
                53 * power,
            )
        for i in (-10.071, -7.151, -4.681):
            light("Wall sconce", "POINT", (i, 1.16, 2.04), warm, 9 * power, 0.16)
        light(
            "Blind pattern",
            "SUN",
            (-4, -7, 2.7),
            warm,
            (2.6 if daylight else 0.42 if rig == "corporate" else 1.17) * power,
            0.065,
        )
        area(
            "Screen bounce",
            (1.19, 0, 1.14),
            (0.02, 0, 1.31),
            (0.7, 0.38),
            "89dbff",
            4 * power,
        )
    elif rig in ("factory", "product", "underground"):
        bg.inputs[1].default_value = 0.11 * power
        z = 1.65 if rig == "factory" else 0
        area(
            "Inspection softbox",
            (-3, -3, z + 2.5),
            (0, 0, z),
            (3.7, 1.2),
            "ffdcbd",
            390 * power,
        )
        area(
            "Overhead strip",
            (0.1, 1.5, z + 2.6),
            (0, 0, z),
            (5, 0.62),
            "d7eaff",
            670 * power,
        )
        area(
            "Separation", (3, 2, z + 0.38), (0, 0, z), (1.2, 2.1), "74c7ff", 420 * power
        )
        if rig == "underground":
            light(
                "Tunnel aperture",
                "SPOT",
                (5, 0, 4),
                "ffce8e",
                1700 * power,
                0.19,
                (0, 0, 0.4),
            )
    else:
        pos, color, angle, energy, ambient = {
            "natural": ((4, -5, 5), "fff4df", 0.018, 4.6, 0.32),
            "airfield": ((-5, 4, 2.4), "ffca94", 0.075, 5.3, 0.68),
            "sunset": ((-6, 4, 1.3), "ffb375", 0.054, 4, 0.55),
            "overcast": ((0, -1, 5), "e6eeff", 1.12, 1.6, 0.78),
            "city": ((1, 2, 4), "a6bcff", 0.27, 0.62, 0.14),
        }[rig]
        light("Sky key", "SUN", pos, color, energy * power, angle)
        bg.inputs[1].default_value = ambient * power
    if cfg["volume"] and not fast or cfg["weather"] == "smoke":
        m = bpy.data.materials.new("Suspended air")
        m.use_nodes = True
        t = m.node_tree
        t.nodes.remove(t.nodes["Principled BSDF"])
        v = t.nodes.new("ShaderNodeVolumePrincipled")
        v.inputs["Density"].default_value = cfg["volume"] or 0.055
        v.inputs["Anisotropy"].default_value = 0.36
        t.links.new(v.outputs[0], t.nodes["Material Output"].inputs["Volume"])
        box("Air", (0, 0, 2), (22, 12, 5) if env != "airport" else (3200, 1600, 780), m)


def particles(cfg, fps, length, start, scene_data, evaluate):
    """Advect deterministic precipitation around the principal path in world space."""
    weather = cfg["weather"]
    if weather not in ("rain", "snow", "dust"):
        return
    import math

    rng = random.Random(scene_data["seed"] + 557)
    speed = {"rain": 9, "snow": 1, "dust": 0.07}[weather]
    field = pivot("Air current")
    rain = weather == "rain"
    wind = cfg["wind"] * (2.6 if rain else 0.85)
    radius = 0.009 if weather == "snow" else 0.004
    anchor = next((o for o in scene_data["objects"] if o.get("follow_path")), None)
    # Wrap the sampling volume around the moving subject, never translate its contents with the vehicle.
    frames = list(range(length))
    centers = [
        evaluate(anchor["id"], "location", f / fps, anchor["position"])
        if anchor
        else (0, 0, 0)
        for f in frames
    ]
    for i in range(320):
        x, y, z = rng.uniform(-12, 12), rng.uniform(-8, 8), rng.uniform(0, 9)
        rate = speed * rng.uniform(0.85, 1.15)
        o = box(
            "Fall",
            (x, y, z),
            (radius, radius, 0.112 if rain else radius),
            mat("c8d9dd", glow=0.23),
            field,
        )
        o.rotation_euler.y = -math.atan2(wind, rate)
        for f in frames:
            t = start + f / fps
            cx, cy, cz = centers[f]
            px = x + wind * t + 0.12 * math.sin(t * 1.6 + z)
            py = y + 0.28 * math.cos(t * 0.8 + x)
            o.location = (
                cx + (px - cx + 12) % 24 - 12,
                cy + (py - cy + 8) % 16 - 8,
                cz + (z - rate * t) % 9 - 1,
            )
            key(o, f, "location")


def dress(env, fps, length):
    if env == "office":
        for x in (-8, -5.44, -2.44, 1, 3):
            box("Cable race", (x, 0.88, 3.04), (2.32, 0.084, 0.09), navy)
            for j in range(12):
                box(
                    "Return vent",
                    (x + 0.022 * j, -1.31, 3.077),
                    (0.013, 0.48, 0.066),
                    dark,
                )
        for x in (-8.51, -5.18):
            box("Brushed directory", (x, 1.212, 1.55), (0.81, 0.05, 0.48), navy, r=0.01)
            inscription(
                "Suite", "RECORDS    08", (x, 1.18, 1.58), (pi / 2, 0, 0), 0.087, steel
            )
            box("Guide", (x, 1.178, 1.479), (0.55, 0.01, 0.008), amber)
        for j in range(4):
            box(
                "Case file",
                (0.84, 0.51, 0.782 + j * 0.004),
                (0.223, 0.317, 0.003),
                mat("c8bdaa"),
                rot=(0, 0, j * 0.043),
            )
        for j in range(7):
            box(
                "Typeset", (0.838, 0.41 + j * 0.024, 0.798), (0.159, 0.002, 0.001), navy
            )
        beam("Pen", (0.74, 0.245, 0.787), (0.868, 0.198, 0.787), 0.006, steel)
        for i in range(5):
            for j in range(14):
                box(
                    "Key cap",
                    (0.819 + i * 0.03, (j - 6.5) * 0.029, 0.814),
                    (0.021, 0.026, 0.009),
                    dark,
                    r=0.002,
                )
        for i in range(3):
            box("Outlet", (-1 + i * 0.34, 2.907, 0.29), (0.164, 0.09, 0.121), steel)
        for i in range(6):
            box(
                "Shade ladder",
                (-0.6 + i * 0.52, 2.758, 1.74),
                (0.009, 0.012, 2.11),
                navy,
            )
    elif env == "industrial":
        # A split inspection cradle, with a clear travel path for the case.
        for sign in (-1, 1):
            y = sign * 0.91
            box("Rail bed", (0.35, y, 0.12), (6.2, 0.26, 0.23), navy, r=0.025)
            box("Guide rail", (0.35, y, 0.249), (6, 0.115, 0.047), steel)
            for j in range(18):
                box(
                    "Caution",
                    (-2.29 + j * 0.31, y * 1.39, 0.007),
                    (0.16, 0.119, 0.013),
                    mat("d89739"),
                    rot=(0, 0, 0.33),
                )
            box(
                "Carriage",
                (0.38, y * 0.86, 0.551),
                (5.69, 0.117, 0.127),
                steel,
                r=0.016,
            )
            for x in (-2.14, -0.03, 1.59, 3):
                beam("Cradle", (x, y, 0.19), (x, y * 0.86, 0.53), 0.068, steel)
        for x in range(-9, 12, 3):
            box(
                "Workshop bay",
                (x, 5.76, 2.7),
                (2.8, 0.12, 4.75),
                mat("344656", 0.36, 0.52, 6),
            )
            box(
                "Service light",
                (x, 5.55, 3.36),
                (2.12, 0.07, 0.085),
                mat("a7dfff", glow=5),
            )
            for i in range(6):
                box("Louver", (x, 5.63, 1.43 + i * 0.073), (1.73, 0.08, 0.035), navy)
            for z in (1, 1.45):
                beam("Safety rail", (x, 3, z), (x + 3, 3, z), 0.03, mat("bb7925"))
            beam("Riser", (x, 3, 0), (x, 3, 1.46), 0.037, steel)
        for j in range(4):
            line(
                "Service pipe",
                [(-6 + j * 0.3, 4, 0.2), (-6 + j * 0.3, 4, 4.2), (8, 4, 4.2)],
                0.097,
                steel,
            )
        box("Rear bulkhead", (9, 0, 2.69), (0.17, 15, 5.6), navy)
        for x in range(-8, 10, 2):
            box("Strip", (x, 0, 4.58), (0.094, 9, 0.081), mat("efffff", glow=4))
        for o in scene.objects:
            if o.name.startswith(("Column", "Brace")) and o.location.y < 0:
                o.visible_camera = False
            if o.name.startswith(("Ceiling", "Luminaire", "Diffuser")):
                o.location.z += 2.1


def finish_materials(cfg, job, roots):
    # Physical response in the opt-in branch. No ambient self-illumination.
    for m in list(bpy.data.materials):
        if m.get("cineforge_source_material") or not m.use_nodes:
            continue
        t = m.node_tree
        bs = t.nodes.get("Principled BSDF")
        if not bs:
            continue
        b = bs.inputs
        if abs(b["Emission Strength"].default_value - 0.13) < 0.0001:
            b["Emission Strength"].default_value = 0
        if m.name.startswith(("173340", "233242", "192c36", "#")):
            b["Sheen Weight"].default_value = 0.15
        if m.name.startswith("103444"):
            b["Coat Weight"].default_value = 0.7
            b["Metallic"].default_value = 0.19
            b["Transmission Weight"].default_value = 0.18
        if b["Metallic"].default_value > 0.45 and not b["Roughness"].is_linked:
            noise = t.nodes.new("ShaderNodeTexNoise")
            noise.inputs["Scale"].default_value = 120
            noise.inputs["Detail"].default_value = 2
            base = b["Roughness"].default_value
            rough = ramp(
                t,
                noise.outputs[0],
                [(0.1, (base * 0.72,) * 3), (0.9, (base + 0.116,) * 3)],
            )
            t.links.new(rough, b["Roughness"])
        bump = t.nodes.get("Bump")
        if bump:
            bump.inputs["Strength"].default_value = 0.115
        if cfg["haze"] and m.name[:1] in "0123456789abcdef#":
            dist = t.nodes.new("ShaderNodeCameraData")
            f = t.nodes.new("ShaderNodeMath")
            f.operation = "MULTIPLY"
            t.links.new(dist.outputs["View Distance"], f.inputs[0])
            f.inputs[1].default_value = -cfg["haze"]
            e = t.nodes.new("ShaderNodeMath")
            e.operation = "EXPONENT"
            t.links.new(f.outputs[0], e.inputs[0])
            mist = t.nodes.new("ShaderNodeEmission")
            mist.inputs[0].default_value = (0.68, 0.73, 0.81, 1)
            mix = t.nodes.new("ShaderNodeMixShader")
            t.links.new(e.outputs[0], mix.inputs[0])
            t.links.new(mist.outputs[0], mix.inputs[1])
            t.links.new(bs.outputs[0], mix.inputs[2])
            t.links.new(mix.outputs[0], t.nodes["Material Output"].inputs[0])
    for name, values in cfg["surfaces"].items():
        if name in job["settings"].get("terrain_maps", {}):
            continue
        material = surface(values, job["maps"])
        for o in roots[name].children_recursive:
            if o.type == "MESH":
                for slot in o.material_slots:
                    slot.link = "OBJECT"
                    slot.material = material
                if not o.material_slots:
                    o.data = o.data.copy()
                    o.data.materials.append(material)


def surface(spec, files):
    m = mat(
        spec["albedo"] or "888888",
        spec["metallic"] or 0,
        spec["roughness"] if spec["roughness"] is not None else 0.45,
    ).copy()
    t = m.node_tree
    b = t.nodes["Principled BSDF"].inputs
    b["Emission Strength"].default_value = 0
    b["Transmission Weight"].default_value = spec["transmission"]
    for k, label, default in (
        ("ior", "IOR", 1.5),
        ("opacity", "Alpha", 1),
        ("anisotropy", "Anisotropic IOR Level", 0),
        ("coat", "Coat Weight", 0),
        ("subsurface", "Subsurface Weight", 0),
        ("emission", "Emission Strength", 0),
    ):
        b[label].default_value = spec.get(k, default)
    if spec.get("emission"):
        m.cycles.emission_sampling = "AUTO"
    uv = t.nodes.new("ShaderNodeTexCoord")
    scale = t.nodes.new("ShaderNodeVectorMath")
    scale.operation = "SCALE"
    scale.inputs["Scale"].default_value = spec["tiling"]
    t.links.new(uv.outputs["UV"], scale.inputs[0])
    maps = {}
    for k, asset in spec["maps"].items():
        tex = t.nodes.new("ShaderNodeTexImage")
        tex.image = texture_image(files[asset], k not in ("albedo", "emission"))
        t.links.new(scale.outputs[0], tex.inputs[0])
        maps[k] = tex.outputs[0]
    for k, label in [
        ("metallic", "Metallic"),
        ("roughness", "Roughness"),
        ("albedo", "Base Color"),
        ("opacity", "Alpha"),
        ("emission", "Emission Color"),
        ("coat", "Coat Weight"),
        ("transmission", "Transmission Weight"),
    ]:
        if k in maps:
            t.links.new(maps[k], b[label])
    if "ao" in maps:
        mix = t.nodes.new("ShaderNodeMixRGB")
        mix.blend_type = "MULTIPLY"
        mix.inputs[0].default_value = 1
        mix.inputs[1].default_value = b["Base Color"].default_value
        if "albedo" in maps:
            t.links.new(maps["albedo"], mix.inputs[1])
        t.links.new(maps["ao"], mix.inputs[2])
        t.links.new(mix.outputs[0], b["Base Color"])
    normal = None
    if "normal" in maps:
        nm = t.nodes.new("ShaderNodeNormalMap")
        t.links.new(maps["normal"], nm.inputs["Color"])
        normal = nm.outputs[0]
    if spec.get("displacement_m"):
        displacement = t.nodes.new("ShaderNodeDisplacement")
        displacement.inputs["Scale"].default_value = spec["displacement_m"]
        t.links.new(maps["height"], displacement.inputs["Height"])
        t.links.new(displacement.outputs[0], t.nodes["Material Output"].inputs["Displacement"])
        m.displacement_method = "BOTH"
    elif "height" in maps:
        bump = t.nodes.new("ShaderNodeBump")
        bump.inputs["Distance"].default_value = 0.005
        t.links.new(maps["height"], bump.inputs["Height"])
        if normal:
            t.links.new(normal, bump.inputs["Normal"])
        normal = bump.outputs[0]
    if normal:
        t.links.new(normal, b["Normal"])
    return m
