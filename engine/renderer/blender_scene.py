"""Run only inside a clean Blender subprocess. All distances are in metres."""

import json
import random
import sys
from math import cos, pi, sin
from pathlib import Path

import bpy
from mathutils import Vector

job = json.loads(Path(sys.argv[sys.argv.index("--") + 1]).read_text())
s = job["scene"]
cfg = job["settings"]
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.samples = cfg["samples"]
scene.cycles.use_denoising = cfg["samples"] > 2 or cfg["profile"] != "Preview"
scene.cycles.max_bounces = 3
if cfg["backend"] == "EEVEE":
    scene.render.engine = "BLENDER_EEVEE_NEXT"
elif cfg["backend"] == "GPU":
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for device in ["OPTIX", "CUDA", "METAL", "HIP", "ONEAPI"]:
        try:
            prefs.compute_device_type = device
            prefs.refresh_devices()
            if not any(d.type == device for d in prefs.devices):
                continue
            for d in prefs.devices:
                d.use = d.type == device
            scene.cycles.device = "GPU"
            break
        except TypeError:
            continue
scene.render.resolution_x, scene.render.resolution_y = job["size"]
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.fps = cfg["fps"]
scene.render.use_motion_blur = cfg["motion_blur"]
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
random.seed(s["seed"])
mats = {}


def material(hex, metal=0, rough=0.44):
    key = (hex, metal, rough)
    if key in mats:
        return mats[key]
    m = bpy.data.materials.new(hex)
    m.use_nodes = True
    bs = m.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value = [
        (int(hex[i : i + 2], 16) / 255) ** 2.2 for i in (1, 3, 5)
    ] + [1]
    bs.inputs["Metallic"].default_value = metal
    bs.inputs["Roughness"].default_value = rough
    mats[key] = m
    return m


def node(pos=(0, 0, 0), parent=None):
    o = bpy.data.objects.new("Pivot", None)
    scene.collection.objects.link(o)
    o.parent = parent
    o.location = pos
    return o


def shape(kind, p, d, col, parent=None, rot=(0, 0, 0), metal=0, rough=0.44):
    if kind == "box":
        bpy.ops.mesh.primitive_cube_add(size=2)
    elif kind == "tube":
        bpy.ops.mesh.primitive_cylinder_add(vertices=32, depth=2)
    else:
        bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16)
    o = bpy.context.object
    o.parent = parent
    o.location = p
    o.scale = d
    o.rotation_euler = rot
    o.data.materials.append(material(col, metal, rough))
    if kind == "ball":
        for poly in o.data.polygons:
            poly.use_smooth = True
    return o


def box(*args, **kw):
    return shape("box", *args, **kw)


def ball(*args, **kw):
    return shape("ball", *args, **kw)


def tube(*args, **kw):
    return shape("tube", *args, **kw)


def panel(points, thickness, color, parent):
    mesh = bpy.data.meshes.new("Airfoil")
    mesh.from_pydata(points, [], [list(range(len(points)))])
    o = bpy.data.objects.new("Airfoil", mesh)
    scene.collection.objects.link(o)
    o.parent = parent
    mesh.materials.append(material(color, 0.32))
    o.modifiers.new("Skin", "SOLIDIFY").thickness = thickness
    bevel = o.modifiers.new("Edges", "BEVEL")
    bevel.width = 0.06
    bevel.segments = 3


navy = "#122946"
glass = "#182b39"
steel = "#8b9ca9"


def aircraft(r, c):
    tube((0, 0, 0), (1.7, 1.7, 12), c, r, (0, pi / 2, 0), 0.18)
    ball((11.9, 0, -0.04), (4, 1.7, 1.69), c, r)
    ball((-11.9, 0, 0.04), (5.4, 1.69, 1.7), c, r)
    ball((14.2, 0, 0.56), (1.45, 1.39, 0.43), glass, r)
    panel(
        [(-16, 0, 0.6), (-18.2, 0, 6.6), (-16.4, 0, 6.6), (-10, 0, 0.9)], 0.32, navy, r
    )
    for side in [-1, 1]:
        for i in range(31):
            ball((i * 0.76 - 11.4, side * 1.658, 0.32), (0.156, 0.074, 0.215), glass, r)
        panel(
            [
                (4, side, -0.4),
                (-4, side * 16, 0.84),
                (-5.7, side * 16, 0.84),
                (-3.4, side, -0.4),
            ],
            0.24,
            c,
            r,
        )
        panel(
            [
                (-11, side, 0.5),
                (-16, side * 6, 1.5),
                (-17, side * 6, 1.5),
                (-15, side, 0.5),
            ],
            0.16,
            c,
            r,
        )
        panel(
            [
                (-4, side * 16, 0.84),
                (-5, side * 16.6, 2.5),
                (-5.8, side * 16.6, 2.5),
                (-5.7, side * 16, 0.84),
            ],
            0.08,
            navy,
            r,
        )
        box((0.4, side * 6, -0.58), (1.25, 0.15, 0.8), steel, r)
        for x, rad, depth, color in [
            (1, 1.1, 1.9, navy),
            (2.9, 1.12, 0.15, steel),
            (3.06, 0.96, 0.025, glass),
            (3.16, 0.19, 0.16, steel),
        ]:
            tube(
                (x, side * 6, -1.44), (rad, rad, depth), color, r, (0, pi / 2, 0), 0.36
            )


def actor(r, ch, action):
    r.scale = [ch["height"] / 1.78] * 3
    coat = ch["coat"]
    skin = ch["skin"]
    ball((0, 0, 1.19), (0.158, 0.249, 0.38), coat, r)
    ball((0, 0, 0.91), (0.15, 0.177, 0.16), navy, r)
    tube((0, 0, 1.52), (0.072, 0.072, 0.1), skin, r)
    ball((0.015, 0, 1.645), (0.113, 0.102, 0.143), skin, r)
    if ch["hat"]:
        ball((0, 0, 1.74), (0.124, 0.117, 0.07), coat, r)
        box((0.09, 0, 1.722), (0.105, 0.099, 0.009), coat, r)
    for side in [-1, 1]:
        leg = node((0, side * 0.098, 0.92), r)
        ball((0, 0, -0.21), (0.102, 0.091, 0.263), navy, leg)
        shin = node((0, 0, -0.43), leg)
        ball((0, 0, -0.21), (0.083, 0.08, 0.245), navy, shin)
        ball((0.05, 0, -0.42), (0.15, 0.079, 0.074), glass, shin)
        arm = node((0, side * 0.235, 1.405), r)
        ball((0, 0, -0.145), (0.083, 0.078, 0.219), coat, arm)
        elbow = node((0, 0, -0.32), arm)
        ball((0.036, 0, -0.133), (0.072, 0.07, 0.18), coat, elbow, (0, -0.24, 0))
        ball((0.076, 0, -0.322), (0.061, 0.049, 0.102), skin, elbow)
        for frame in range(-3, job["length"] + 4, 3):
            phase = frame / cfg["fps"] * (10 if action == "run" else 6)
            if action in ["walk", "run"]:
                angle = sin(phase) * side * (0.65 if action == "run" else 0.39)
                for joint, a in (
                    (leg, angle - 0.1),
                    (shin, max(0, side * cos(phase)) * 0.67),
                    (arm, -angle),
                ):
                    joint.rotation_euler.y = a
                    joint.keyframe_insert(data_path="rotation_euler", frame=frame)
            if action == "wave" and side == 1:
                arm.rotation_euler.x = 1.8
                elbow.rotation_euler.x = 1.32 + sin(phase) * 0.36
                elbow.keyframe_insert(data_path="rotation_euler", frame=frame)


def vehicle(r, c):
    box((0, 0, 0.75), (2, 1, 0.4), c, r)
    box((-0.18, 0, 1.37), (1.1, 0.92, 0.33), glass, r)
    box((-0.18, 0, 1.71), (1.14, 0.945, 0.055), c, r)
    for side in [-1, 1]:
        for x in [-1.3, 1.3]:
            tube((x, side, 0.43), (0.43, 0.43, 0.16), "#171a22", r, (pi / 2, 0, 0))
            tube((x, side * 1.17, 0.43), (0.23, 0.23, 0.025), steel, r, (pi / 2, 0, 0))
        box((2, side * 0.72, 0.92), (0.01, 0.22, 0.11), "#fff7c9", r)


def model(path, r):
    before = set(bpy.data.objects)
    ext = Path(path).suffix.lower()
    if ext in [".glb", ".gltf"]:
        bpy.ops.import_scene.gltf(filepath=path)
    elif ext == ".obj":
        bpy.ops.wm.obj_import(filepath=path)
    elif ext == ".fbx":
        bpy.ops.import_scene.fbx(filepath=path)
    elif ext == ".blend":
        with bpy.data.libraries.load(path, link=False) as (src, dst):
            dst.objects = src.objects
        for item in dst.objects:
            if item:
                scene.collection.objects.link(item)
    else:
        raise ValueError("Unknown model format")
    imported = set(bpy.data.objects) - before
    bpy.context.view_layer.update()
    points = [
        o.matrix_world @ Vector(v)
        for o in imported
        if o.type == "MESH"
        for v in o.bound_box
    ]
    low, high = [
        Vector([op(v[i] for v in points) for i in range(3)]) for op in (min, max)
    ]
    g = node(parent=r)
    g.scale = [3 / max(0.01, max(high - low))] * 3
    g.location = (
        -Vector(((low.x + high.x) / 2, (low.y + high.y) / 2, low.z)) * g.scale.x
    )
    for o in imported:
        if o.parent is None:
            o.parent = g


env = s["environment"]
preset = env["preset"]
if preset == "mountains":
    for i in range(62):
        x, y = random.uniform(-115, 115), random.uniform(-90, 90)
        h = random.uniform(8, 25)
        z = -37
        for frac, col in [(1, "#617585"), (0.32, "#ecf4ff")]:
            bpy.ops.mesh.primitive_cone_add(
                vertices=8,
                radius1=frac * 20 + 0.05,
                depth=h * frac,
                location=(x, y, z + h * (1 - frac / 2)),
            )
            bpy.context.object.data.materials.append(material(col))
ground = -34 if preset == "mountains" else 0
box(
    (0, 0, ground - 0.2), (500, 500, 0.2), "#193e57" if preset == "ocean" else "#424e5a"
)
if preset in ["airport", "road"]:
    for i in range(-20, 20):
        box((i * 8, 0, 0.01), (2, 0.13, 0.01), "#faf1cd")
    for i in range(-4, 5):
        box((i * 19, 22, 5), (8, 5, 5), steel)
if preset == "office":
    box((0, 3, 1.5), (6, 0.1, 1.5), steel)
    for i in [-2, 2]:
        box((i, 1, 0.8), (1, 0.55, 0.04), "#976b46")
        for x in [-0.8, 0.8]:
            for y in [-0.4, 0.4]:
                box((x + i, 1 + y, 0.4), (0.04, 0.04, 0.4), glass)
if env["weather"] == "clouds":
    for i in range(24):
        ball(
            (random.uniform(-70, 70), random.uniform(12, 80), random.uniform(-10, 0)),
            (10, 6, 3),
            "#e2ecff",
        )
light = s["lighting"]
world = scene.world = bpy.data.worlds.new("Sky")
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs[0].default_value = (0.36, 0.52, 0.79, 1)
strength = light["intensity"] / 100
bg.inputs[1].default_value = (
    strength * ({"day": 0.7, "sunset": 0.38, "night": 0.08}[env["time_of_day"]])
)
if env["weather"] == "fog":
    fog = world.node_tree.nodes.new("ShaderNodeVolumeScatter")
    fog.inputs["Density"].default_value = 0.009
    world.node_tree.links.new(
        fog.outputs[0], world.node_tree.nodes["World Output"].inputs["Volume"]
    )
bpy.ops.object.light_add(type="SUN", rotation=(0.65, -0.89, 0.58))
sun = bpy.context.object.data
sun.energy = strength * {"Low key": 1, "Moonlight": 0.58, "Overcast": 1.6}.get(
    light["preset"], 4
)
sun.color = {
    "Golden hour": (1, 0.56, 0.25),
    "Cool dusk": (0.47, 0.64, 1),
    "Moonlight": (0.3, 0.45, 1),
}.get(light["preset"], (1, 0.97, 0.91))
sun.angle = 0.2
roots = {}
for o in s["objects"]:
    r = roots[o["id"]] = node(o["position"])
    key = o["asset_id"]
    action = o["animation"]
    if key == "aircraft":
        aircraft(r, o["color"])
    elif key == "vehicle":
        vehicle(r, o["color"])
    elif key in job["characters"]:
        actor(r, job["characters"][key], action)
    elif key == "character":
        actor(
            r, {"height": 1.78, "coat": navy, "skin": "#ad8268", "hat": False}, action
        )
    elif key in ("sphere", "cube"):
        shape(
            "ball" if key == "sphere" else "box",
            (0, 0, 1),
            (1, 1, 1),
            o["color"],
            r,
            metal=o["metallic"],
            rough=o["roughness"],
        )
    else:
        model(job["models"][key], r)
    r.scale *= o["scale"]
    for frame in [0, job["length"] // 2, job["length"]]:
        u = frame / job["length"]
        r.rotation_euler = o["rotation"]
        r.location.x = o["position"][0] + frame / cfg["fps"] * {
            "cruise": 6,
            "bank": 5,
            "walk": 1.12,
            "run": 2.7,
            "drive": 4,
            "taxi": 2,
        }.get(action, 0)
        if action == "bank":
            r.rotation_euler.x += sin(pi * u) * 0.55
        if action == "orbit":
            r.rotation_euler.z += u * pi * 2
        r.keyframe_insert(data_path="rotation_euler", frame=frame)
        r.keyframe_insert(data_path="location", frame=frame)
bpy.ops.object.camera_add()
cam = scene.camera = bpy.context.object
out = Path(job["out"])
for i in job["frames"]:
    scene.frame_set(i)
    t = i / cfg["fps"]
    c = s["camera"]
    for shot in s["shots"]:
        if t >= shot["start"]:
            c = shot["camera"]
    track = roots[c["target"]] if c["target"] else next(iter(roots.values()))
    target = track.location.copy()
    dist = {"aircraft": 62, "vehicle": 9, "character": 4.6}.get(s["template"], 7)
    if s["template"] != "aircraft":
        target.z += 1 if s["template"] != "model" else 1.2
    u = i / max(1, job["length"] - 1)
    u = u * u * (3 - 2 * u)
    mode = c["preset"]
    a = {
        "Orbit": 2 * pi * u,
        "Pan left": 0.8 - u,
        "Pan right": u - 0.8,
        "Tracking shot": -0.58 + 0.46 * u,
    }.get(mode, -0.42)
    dist *= {
        "Dolly in": 1.25 - 0.42 * u,
        "Dolly out": 0.84 + 0.43 * u,
        "Close-up": 0.55,
    }.get(mode, 1)
    cam.location = (
        Vector(c["position"])
        if c["position"]
        else target
        + Vector((sin(a), -cos(a), 1.7 if mode == "Aerial" else 0.24)) * dist
    )
    cam.location.z += c["shake"] * 0.02 * dist * sin(35 * t)
    cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = c["focal_length_mm"]
    cam.data.dof.use_dof = c["aperture"] > 0
    if c["aperture"]:
        cam.data.dof.focus_distance = (cam.location - target).length
        cam.data.dof.aperture_fstop = c["aperture"]
    scene.render.filepath = str(out / f"{i}.png")
    bpy.ops.render.render(write_still=True)
    (out / f"{i}.ready").touch()
