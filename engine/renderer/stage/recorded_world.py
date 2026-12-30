"""Blender-only shot overrides. The loaded master is never saved in place."""

import math
import random

import bpy
from kit import add, key, mat, mesh, scene
from mathutils import Vector


def hide(obj):
    obj["muted"] = True
    obj.hide_render = True
    for child in obj.children_recursive:
        child.hide_render = True


def activity(p, b):
    a = p["activity"]
    assigned = {x["stand"]: x for x in b["planes"]}
    rng = random.Random(164)
    scale = p["fps"] / b["original_rate"]
    for action in bpy.data.actions:
        if scale != 1:
            for fc in action.fcurves:
                for k in fc.keyframe_points:
                    k.co.x *= scale
                    k.handle_left.x *= scale
                    k.handle_right.x *= scale
                fc.update()
    if b["kind"] != "dxb":
        return
    for obj in list(scene.objects):
        if "fleet_family" in obj:
            data = assigned.get(obj["fleet_position"])
            if not data:
                hide(obj)
                continue
            if data.get("replace"):
                obj.instance_collection = scene.objects[
                    data["replace"]
                ].instance_collection
                obj["fleet_family"] = data["family"]
                obj["fleet_airline"] = data["airline"]
            if data.get("track"):
                obj.animation_data_clear()
                for f, x, y, yaw in data["track"]:
                    obj.location = (x, y, -0.05)
                    obj.rotation_euler.z = yaw
                    key(obj, f, "location", "rotation_euler")
            continue
        if obj.parent:
            continue
        if (
            obj.name.startswith("crew")
            and obj.name[4:].isdigit()
            and int(obj.name[4:]) >= a["crew"]
        ):
            hide(obj)
        if obj.name.startswith(
            (
                "Apron service",
                "Apron patrol",
                "Highway",
                "Service road",
                "Apron transfer bus",
                "Baggage convoy",
                "Catering lift",
                "High lift service",
            )
        ):
            road = obj.name.startswith("Highway")
            if rng.randrange(100) >= a["traffic" if road else "service"]:
                hide(obj)
            elif road and obj.animation_data:
                # Each vehicle traverses its own corridor at native speed once.
                # Stagger subsequent approaches within the global timeline.
                dur = b["count"] / p["fps"]
                if dur > 14 and rng.random() > 0.25:
                    action = obj.animation_data.action.copy()
                    obj.animation_data.action = action
                    start = rng.uniform(0, dur - 10) * p["fps"]
                    for fc in action.fcurves:
                        for k in fc.keyframe_points:
                            k.co_ui.x += start
                        fc.update()


def lamp(name, xyz, watts, color):
    data = bpy.data.lights.new(name, "POINT")
    data.energy = watts
    data.color = color
    data.shadow_soft_size = 1.3
    return add(name, data, xyz)


def night_lights():
    # Cool diffuse urban sky fill. Keep this separate from the astronomical sun.
    env = scene.world.node_tree
    ambient = env.nodes["Background"]
    for link in list(ambient.inputs[0].links):
        env.links.remove(link)
    ambient.inputs[0].default_value = (0.12, 0.18, 0.31, 1)
    ambient.inputs[1].default_value = 0.31
    env.nodes["Background.001"].inputs[1].default_value = 0.045
    for o in list(scene.objects):
        if (
            o.name.startswith("OMDB • airfield")
            and o.active_material
            and o.active_material.name.startswith("ebbe5a")
        ):
            # Sparse edge fixtures along mapped painted line segments.
            from kit import ball

            blue = mat("659cfd", glow=5)
            for j, v in enumerate(o.data.vertices):
                if j % 132 or abs(v.co.x) > 2100 or abs(v.co.y) > 900:
                    continue
                ball("Guidance light", (v.co.x, v.co.y, 0.42), (0.42, 0.42, 0.35), blue)
        if o.name.startswith("Floodlight pole"):
            lamp("Apron pool", (*o.location[:2], 20), 21000, (1, 0.82, 0.64))
        if "fleet_family" in o and not o.hide_render:
            lamp(
                "Stand wash",
                (o.location.x, o.location.y + 13, 18),
                4800,
                (0.78, 0.86, 1),
            )
        if o.name.startswith("Highway") and not o.hide_render:
            data = bpy.data.lights.new("Running lamps", "POINT")
            data.energy = 22
            add("Running lamps", data, (1.1, 0, 0.86), o)
        if (
            o.name.startswith(("Dubai • district", "Barrel glazing", "OMDB • airfield"))
            and o.active_material
        ):
            m = o.active_material
            if not m.use_nodes:
                continue
            t = m.node_tree
            bs = t.nodes.get("Principled BSDF")
            if not bs:
                continue
            if (
                "curtain" in m.name
                or any(n.type == "SEPXYZ" for n in t.nodes)
                and o.name.startswith("Dubai")
            ):
                color = bs.inputs["Base Color"]
                if color.links:
                    t.links.new(color.links[0].from_socket, bs.inputs["Emission Color"])
                else:
                    bs.inputs["Emission Color"].default_value = (1, 0.63, 0.32, 1)
                bs.inputs["Emission Strength"].default_value = 0.32


def weather(p, b):
    w = b["weather"]["render"]
    sun = b["sun"]
    v = Vector(sun["vector"])
    night = v.z < -0.08
    day = max(0.015, min(1, (v.z + 0.08) * 4))
    clouds = w["clouds"] / 100
    s = next(
        (o for o in scene.objects if o.type == "LIGHT" and o.data.type == "SUN"), None
    )
    if s is None:
        s = add("Solar", bpy.data.lights.new("Solar", "SUN"))
    s.animation_data_clear()
    s.rotation_euler = (-v).to_track_quat("-Z", "Y").to_euler()
    s.data.energy = 0 if v.z <= 0 else 7 * min(1, v.z * 7) * (1 - 0.88 * clouds)
    s.data.color = (
        1,
        0.72 + 0.25 * min(1, max(0, v.z)),
        0.51 + 0.46 * min(1, max(0, v.z)),
    )
    scene.view_settings.exposure = w["exposure"] + (0.9 if night else 0)
    if b["kind"] != "dxb":
        return
    world = scene.world
    t = world.node_tree
    sky = t.nodes["Sky Texture"]
    sky.sun_elevation = math.asin(max(-0.1, v.z))
    sky.sun_rotation = math.atan2(v.x, v.y)
    sky.dust_density = 1 + w["dust"] * 0.075
    # Keep geometry below 1.0 on the mist pass. Only sky maps to 1.0
    # and returns to zero haze. Otherwise the far ground breaks through.
    world.mist_settings.depth = 40000
    for node in scene.node_tree.nodes:
        if node.type == "VALTORGB":
            ramp = node.color_ramp
            while len(ramp.elements) > 2:
                ramp.elements.remove(ramp.elements[1])
            ramp.elements[0].color = (0, 0, 0, 1)
            ramp.elements[-1].color = (0, 0, 0, 1)
            for depth in (0.05, 0.18, 0.48, 1, 2):
                position = min(0.38, w["visibility"] * depth / 40000)
                if position >= 0.38:
                    break
                mix = 1 - math.exp(-1.62 * depth)
                ramp.elements.new(position).color = (mix, mix, mix, 1)
            ramp.elements.new(0.42).color = (0.99, 0.99, 0.99, 1)
            ramp.elements.new(0.96).color = (0.99, 0.99, 0.99, 1)
    world.mist_settings.start = min(310, w["visibility"] * 0.04)
    t.nodes["Background"].inputs[1].default_value = 0.18 * day
    t.nodes["Background.001"].inputs[1].default_value = day * (1 - 0.46 * clouds)
    ramp = t.nodes["Color Ramp.001"].color_ramp
    ramp.elements[0].position = 0.69 - clouds * 0.43
    ramp.elements[1].position = 0.79 - clouds * 0.43
    t.nodes["Math.005"].inputs[1].default_value = 0.1 + 0.9 * clouds
    noise = t.nodes["Noise Texture"]
    drift = t.nodes.new("ShaderNodeVectorMath")
    drift.operation = "ADD"
    t.links.new(noise.inputs[0].links[0].from_socket, drift.inputs[0])
    t.links.new(drift.outputs[0], noise.inputs[0])
    angle = math.radians(w["direction"] + p["axis"])
    for f in (0, b["count"]):
        dist = -w["wind"] * f / p["fps"] / max(300, w["base"])
        drift.inputs[1].default_value = (
            math.sin(angle) * dist,
            math.cos(angle) * dist,
            0,
        )
        drift.inputs[1].keyframe_insert("default_value", frame=f)
    for n in scene.node_tree.nodes:
        if n.type == "MIX_RGB":
            n.inputs[2].default_value = tuple(
                day * c
                for c in (
                    0.72,
                    0.82 - 0.22 * w["dust"] / 100,
                    0.94 - 0.47 * w["dust"] / 100,
                )
            ) + (1,)
    if night:
        night_lights()
    if w["rain"]:
        for o in scene.objects:
            if not o.name.startswith(
                (
                    "OMDB • airfield",
                    "Expansion joints",
                    "Apron controls",
                    "Airside paint",
                )
            ):
                continue
            for material in o.data.materials:
                if not material or not material.use_nodes:
                    continue
                tree = material.node_tree
                bs = tree.nodes.get("Principled BSDF")
                if bs:
                    bs.inputs["Coat Weight"].default_value = w["rain"] * 0.009
                    bs.inputs["Coat Roughness"].default_value = 0.09
        # World-space droplet mesh with independent deterministic tumbling volumes.
        rng = random.Random(935)
        drops = mat("aab9c6", rough=0.16)
        for i in range(4):
            points = []
            faces = []
            for _ in range(int(18 * w["rain"])):
                x, y, z = (
                    rng.uniform(-700, 700),
                    rng.uniform(-300, 1300),
                    rng.uniform(-50, 620),
                )
                n = len(points)
                points.extend(
                    [
                        (x, y, z),
                        (x + 0.016, y, z),
                        (
                            x - 0.03 * math.sin(angle) * w["wind"],
                            y - 0.03 * math.cos(angle) * w["wind"],
                            z - 0.41,
                        ),
                    ]
                )
                faces.append((n, n + 1, n + 2))
            obj = mesh("Rain in air", points, faces, drops)
            f0 = -i * 2 * p["fps"]
            obj.location.z = 48
            key(obj, f0, "location")
            obj.location.z = -48
            key(obj, f0 + round((11 + i * 0.33) * p["fps"]), "location")
            for curve in obj.animation_data.action.fcurves:
                for pt in curve.keyframe_points:
                    pt.interpolation = "LINEAR"
                curve.modifiers.new("CYCLES")


def animate_tracks(p, b):
    for name, tr in p["tracks"].items():
        if not tr["enabled"]:
            continue
        for time, value in sorted(tr["keys"]):
            frame = round(time * p["fps"])
            if name == "Exposure":
                scene.view_settings.exposure = value
                scene.view_settings.keyframe_insert(data_path="exposure", frame=frame)
                owner = scene
            elif name == "Clouds" and b["kind"] == "dxb":
                owner = scene.world.node_tree
                fac = owner.nodes["Math.005"].inputs[1]
                fac.default_value = 0.1 + 0.009 * value
                fac.keyframe_insert(data_path="default_value", frame=frame)
            else:
                for o in scene.objects:
                    match = (
                        name == "Aircraft"
                        and "fleet_family" in o
                        or name == "Vehicles"
                        and o.name.startswith(
                            (
                                "Apron service",
                                "Highway",
                                "Baggage convoy",
                                "Apron transfer bus",
                            )
                        )
                        or name == "Crew"
                        and o.name.startswith("crew")
                    )
                    if not match or o.get("muted", False):
                        continue
                    for item in (o, *o.children_recursive):
                        item.hide_render = value < 0.5
                        item.keyframe_insert(data_path="hide_render", frame=frame)
                continue
            if owner.animation_data:
                for curve in owner.animation_data.action.fcurves:
                    if (
                        name == "Exposure"
                        and curve.data_path != "view_settings.exposure"
                    ):
                        continue
                    if name == "Clouds" and "Math.005" not in curve.data_path:
                        continue
                    for pt in curve.keyframe_points:
                        pt.interpolation = tr["interpolation"]


def volume_layer(w, p, b):
    # Cloud mass on an advected 3D noise field. The cloud base is in local metres.
    layers = b["weather"]["fields"].get("layers") or [{"base": w["base"]}]
    for j, layer in enumerate(layers[:3]):
        base = max(50, layer["base"])
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, base + 130))
        obj = bpy.context.object
        obj.name = f"Cloud bank {j + 1}"
        obj.dimensions = (18000, 18000, 260)
        m = bpy.data.materials.new("Cloud droplets")
        m.use_nodes = True
        obj.data.materials.append(m)
        t = m.node_tree
        t.nodes.clear()
        volume = t.nodes.new("ShaderNodeVolumeScatter")
        volume.inputs["Anisotropy"].default_value = 0.45
        noise = t.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 0.0018
        coord = t.nodes.new("ShaderNodeNewGeometry")
        drift = t.nodes.new("ShaderNodeVectorMath")
        drift.operation = "ADD"
        t.links.new(coord.outputs["Position"], drift.inputs[0])
        angle = math.radians(w["direction"] + p["axis"])
        for f in (0, b["count"]):
            delta = f / p["fps"] * w["wind"]
            drift.inputs[1].default_value = (
                delta * math.sin(angle),
                delta * math.cos(angle),
                j * 1150,
            )
            drift.inputs[1].keyframe_insert(data_path="default_value", frame=f)
        t.links.new(drift.outputs[0], noise.inputs[0])
        density = t.nodes.new("ShaderNodeMapRange")
        density.inputs[1].default_value = 0.73 - w["clouds"] * 0.004
        density.inputs[2].default_value = 0.84 - w["clouds"] * 0.004
        density.inputs[4].default_value = 0.014
        t.links.new(noise.outputs[0], density.inputs[0])
        t.links.new(density.outputs[0], volume.inputs["Density"])
        t.links.new(
            volume.outputs[0], t.nodes.new("ShaderNodeOutputMaterial").inputs["Volume"]
        )


def apply(job):
    p, b = job["world_plan"], job["compiled"]
    scene.timeline_markers.clear()
    scene.render.use_sequencer = False
    scene.render.use_compositing = b["kind"] == "dxb"
    scene.render.image_settings.file_format = job["image_format"]
    scene.render.use_border = False
    if p["height"] == 216 and p["quality"] == "draft":
        scene.cycles.max_bounces = 2
        scene.cycles.diffuse_bounces = 1
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_min_samples = min(32, scene.cycles.samples)
    scene.cycles.adaptive_threshold = 0.01
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    scene.cycles.use_denoising = True
    scene.cycles.use_animated_seed = False
    scene.render.motion_blur_shutter = 0.44
    scene["world_digest"] = p["digest"]
    scene["weather_source"] = b["weather"].get("raw", b["weather"]["classification"])
    activity(p, b)
    weather(p, b)
    if b["weather"]["render"]["volumetric"]:
        volume_layer(b["weather"]["render"], p, b)
    animate_tracks(p, b)
    cameras = {}
    for shot in b["shots"]:
        q = p["shots"][shot["index"]]
        c = q["camera"]
        data = bpy.data.cameras.new(q["title"])
        obj = add(q["title"], data)
        data.clip_start = 0.1
        data.clip_end = (
            17500 if b["kind"] == "dxb" and c["position"][2] < 7000 else 100000
        )
        data.lens = c["lens"]
        data.sensor_width = c["sensor"]
        data.sensor_fit = "HORIZONTAL"
        data.shift_y = c["shift"]
        data.dof.use_dof = c["dof"]
        data.dof.aperture_fstop = c["aperture"]
        data.dof.focus_distance = c["focus"]
        for f, x, y, z, yaw, pitch, roll in shot["points"]:
            obj.location = (x, y, z)
            obj.rotation_euler = (math.radians(90 - pitch), 0, -math.radians(yaw))
            if roll:
                obj.rotation_euler.rotate_axis("Z", math.radians(roll))
            key(obj, f, "location", "rotation_euler")
            if c["tracking"] and c["dof"]:
                data.dof.focus_distance = (
                    (z - 4) / math.sin(math.radians(pitch))
                    if c["follow"] and abs(pitch) > 0.001
                    else (Vector(c["target"]) - obj.location).length
                )
                key(data.dof, f, "focus_distance")
        for fc in obj.animation_data.action.fcurves:
            for pt in fc.keyframe_points:
                pt.interpolation = "LINEAR"
        cameras[shot["first"]] = obj
        scene.timeline_markers.new(q["title"], frame=shot["first"]).camera = obj
    scene.frame_set(0)
    scene.camera = cameras[0]
    return cameras
