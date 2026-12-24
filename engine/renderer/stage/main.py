"""Blender-only stage compiler. Bake independent motion and shot cameras once."""

import itertools
import json
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy
from mathutils import Vector

job = json.loads(Path(sys.argv[sys.argv.index("--") + 1]).read_text())


def stage(name):
    with (Path(job["out"]) / "stages.log").open("a", encoding="utf8") as f:
        print(name, file=f)


s = job["scene"]
film = s.get("film")
cfg = job["settings"]
cfg["film"] = film
cfg["world_start"] = (s.get("simulation") or {}).get("start", 0)
if job.get("world_master"):
    stage("Opening pinned world")
    bpy.ops.wm.open_mainfile(filepath=job["world_master"],load_ui=False,use_scripts=False)
else:
    bpy.ops.wm.read_factory_settings(use_empty=True)
from kit import (
    add,
    aim,
    box,
    channels,
    key,
    light,
    mat,
    pivot,
    ramp,
    scene,
    smooth,
    zero,
)

fps = cfg["fps"]
length = job["length"]
end = max(1, length - 1)
random.seed(s["seed"])
scene.render.engine = "CYCLES"
scene.cycles.samples = cfg["samples"]
fast = cfg["profile"] == "Preview"
scene.cycles.use_denoising = not fast and cfg["samples"] > 2
scene.cycles.max_bounces = 1 if fast else 5
scene.cycles.diffuse_bounces = 0 if fast else 2
scene.cycles.use_adaptive_sampling = False
scene.cycles.use_light_tree = True
scene.render.use_persistent_data = True
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
scene.render.image_settings.compression = 12
scene.render.use_motion_blur = cfg["motion_blur"]
scene.render.fps = fps
if job.get("world_master"):
    scene.render.fps_base = 1
    scene.render.pixel_aspect_x = scene.render.pixel_aspect_y = 1
    if cfg["backend"] == "CPU":
        scene.cycles.device = "CPU"
    scene.render.threads_mode = "FIXED"
    scene.render.threads = job["threads"]
scene.render.resolution_x, scene.render.resolution_y = job["size"]
scene.render.resolution_percentage = 100
scene.frame_start = 0
scene.frame_end = end
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.render.film_transparent = False
scene["continuity"] = s["continuity"]
scene["seed"] = s["seed"]
scene["world_start_s"] = cfg["world_start"]
if s.get("simulation"):
    scene["simulation"] = json.dumps(s["simulation"])
scene["detail"] = (
    "proxy" if cfg["lod"] == "proxy" or (fast and cfg["lod"] != "full") else "full"
)
if cfg["backend"] == "GPU":
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for backend in ["OPTIX", "CUDA", "HIP", "METAL", "ONEAPI"]:
        try:
            prefs.compute_device_type = backend
            prefs.refresh_devices()
            if not any(d.type == backend for d in prefs.devices):
                continue
            for d in prefs.devices:
                d.use = d.type == backend
            scene.cycles.device = "GPU"
            break
        except TypeError:
            continue
    else:
        raise RuntimeError("No Cycles GPU available. Select CPU explicitly.")
elif cfg["backend"] == "EEVEE":
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.eevee.taa_render_samples = cfg["samples"]

with (Path(job["cache"]) / "blender.log").open("a") as output:
    print(
        "Stage render device",
        scene.render.engine,
        scene.cycles.device if scene.render.engine == "CYCLES" else "",
        file=output,
    )

def save_and_render(cameras, env):
    cache = Path(job["cache"])
    out = Path(job["out"])
    scene.render.filepath = "//frames/"
    bpy.context.preferences.filepaths.save_version = 0
    if job["models"] or job["hdri"] or job.get("planes") or job.get("maps"):
        bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(cache / "scene.blend"), compress=True)
    viewport = None
    if cfg.get("viewport"):
        from raster import Viewport

        viewport = Viewport(
            scene,
            film,
            job["size"],
            environment=env,
            motion_blur=cfg["motion_blur"],
            time_of_day=s["environment"]["time_of_day"],
        )
    stage("Rendering frames")
    for f in job["frames"]:
        scene.frame_set(f)
        scene.camera = cameras[max(j for j in cameras if j <= f)]
        suffix = "exr" if scene.render.image_settings.file_format == "OPEN_EXR" else "png"
        scene.render.filepath = str(out / f"{f}.{suffix}")
        if viewport:
            viewport.draw(out / f"{f}.png")
        else:
            bpy.ops.render.render(write_still=True)
        (out / f"{f}.ready").touch()


if job.get("world_master"):
    import recorded_world
    stage("Directing shot from master")
    scene.frame_end = length - 1
    save_and_render(recorded_world.apply(job), s["environment"]["preset"])
    sys.exit(0)

if job.get("aerial"):
    import dxb_aerial

    stage("Building DXB aerial survey")
    camera = dxb_aerial.build(job)
    save_and_render({0: camera}, s["environment"]["preset"])
    sys.exit(0)


if job.get("site"):
    import airport_site

    stage("Building mapped site")
    camera = airport_site.build(job)
    save_and_render({0: camera}, s["environment"]["preset"])
    sys.exit(0)


tracks = {(tr["target"], tr["channel"]): tr["keys"] for tr in s["tracks"]}


def evaluate(target, channel, t, default):
    keys = tracks.get((target, channel))
    if not keys:
        return Vector(default)
    if t <= keys[0]["time"]:
        return Vector(keys[0]["value"])
    for idx, (a, b) in enumerate(itertools.pairwise(keys)):
        if t < b["time"]:
            u = (t - a["time"]) / (b["time"] - a["time"])
            mode = a["interpolation"]
            if mode == "ease":
                u = u**3 * (10 + u * (-15 + 6 * u))
            if mode == "spline":
                # Cubic Hermite, using shared derivatives in seconds at interior keys.
                p, q = keys[max(0, idx - 1)], keys[min(len(keys) - 1, idx + 2)]
                span = b["time"] - a["time"]
                v0 = (
                    (Vector(b["value"]) - Vector(p["value"]))
                    * span
                    / (b["time"] - p["time"])
                )
                v1 = (
                    (Vector(q["value"]) - Vector(a["value"]))
                    * span
                    / (q["time"] - a["time"])
                )
                return Vector(a["value"]).lerp(Vector(b["value"]), smooth(u)) + u * (
                    1 - u
                ) * ((1 - u) * v0 - u * v1)
            return Vector(a["value"]).lerp(
                Vector(b["value"]),
                smooth(u) if mode == "smooth" else 0 if mode == "hold" else u,
            )
    return Vector(keys[-1]["value"])


stage("Constructing environments")
env = s["environment"]["preset"]
preset = s["lighting"]["preset"]
power = s["lighting"]["intensity"] / 100
inside = env in ("office", "corridor", "residential", "hangar", "industrial", "tunnel")
world = scene.world = bpy.data.worlds.new("Meridian")
world.use_nodes = True
world.cycles.sampling_method = "NONE" if fast else "AUTOMATIC"
tree = world.node_tree
bg = tree.nodes["Background"]
coord = tree.nodes.new("ShaderNodeTexCoord")
if job["hdri"]:
    envmap = tree.nodes.new("ShaderNodeTexEnvironment")
    envmap.image = bpy.data.images.load(job["hdri"], check_existing=True)
    sky = envmap.outputs[0]
elif (
    preset in ("Moonlight", "Night exterior")
    or s["environment"]["time_of_day"] == "night"
):
    sky = ramp(
        tree,
        channels(tree, coord.outputs["Normal"]),
        [(0, "060c22"), (0.43, "253967"), (0.51, "466282"), (1, "151e32")],
    )
elif film and film["rig"] == "natural" and cfg["backend"] != "EEVEE":
    # Nishita supplies sky radiance. A separate sun controls direct shadows.
    dome = tree.nodes.new("ShaderNodeTexSky")
    dome.sky_type = "NISHITA"
    dome.sun_disc = False
    dome.sun_elevation = math.atan2(5, math.hypot(4, 5))
    dome.sun_rotation = math.atan2(4, -5)
    dome.altitude = 120
    dome.dust_density = 1.3
    sky = dome.outputs["Color"]
elif preset in ("Daylight", "Overcast"):
    sky = ramp(
        tree,
        channels(tree, coord.outputs["Normal"]),
        [
            (0, "7395c1" if preset == "Daylight" else "787f90"),
            (0.46, "f1f4ff"),
            (0.58, "b5d2db"),
            (1, "495161"),
        ],
    )
elif env in ("studio", "section", "hoist") and fast:
    sky = ramp(
        tree,
        channels(tree, coord.outputs["Generated"]),
        [
            (0, "08121b"),
            (0.43, "041120"),
            (0.64, "19374b"),
            (0.85, "061523"),
            (1, "102033"),
        ],
    )
elif env in ("studio", "section", "hoist"):
    sky = ramp(
        tree,
        channels(tree, coord.outputs["Generated"]),
        [
            (0, "12253b"),
            (0.16, "315876"),
            (0.27, (1.5, 2.4, 3)),
            (0.34, "1a344a"),
            (0.49, "0b1826"),
            (0.55, "20374a"),
            (0.69, (1.2, 1.5, 1.8)),
            (0.83, "102035"),
            (1, "050810"),
        ],
    )
else:
    sky = ramp(
        tree,
        channels(tree, coord.outputs["Normal"]),
        [
            (0, "17304b"),
            (0.27, "316a97"),
            (0.36, "739bd3"),
            (0.417, "f0aaa0"),
            (0.475, (4, 1.47, 0.55)),
            (0.5, (3, 2.1, 1.16)),
            (0.56, "b28983"),
            (1, "35374e"),
        ],
    )
tree.links.new(sky, bg.inputs[0])
bg.inputs[1].default_value = power
if film:
    world.cycles.sample_map_resolution = 256
    import film as optics

    if not job["hdri"]:
        optics.sky_layers(tree, sky, coord, film, bg, fps, length)
warm = {
    "Golden hour": "ffce91",
    "Low key": "fbb777",
    "Industrial": "ffdbb4",
    "Hangar": "ffe1ad",
    "Moonlight": "95bded",
    "Night exterior": "698ebc",
    "Cool dusk": "8fa5dd",
    "Volumetric": "d3e3ff",
}.get(preset, "eff8ff")
stage("Preparing materials")
if env in ("concourse", "sorting", "cabin", "chartroom", "boulevard"):
    import transit

    if env == "cabin":
        transit.cabin()
    elif env == "boulevard":
        transit.street(s["seed"])
    elif env != "chartroom":
        transit.station(env)
    if env != "boulevard":
        transit.set_lighting(env, power, cfg["profile"] == "Preview")
        scene.cycles.use_denoising = film["denoise"] if film else not fast
elif env == "cave":
    import karst

    if fast and cfg["samples"] >= 3:
        scene.cycles.use_denoising = True
    if film:
        cfg["terrain_maps"] = {
            k: {channel: job["maps"][asset] for channel, asset in value["maps"].items()}
            for k, value in film["surfaces"].items()
            if k in ("rock", "mud") and not any(o["id"] == k for o in s["objects"])
        }
    karst.build(s, fps, length, power, cfg)
elif env in ("district", "exhibit"):
    import structures

    structures.environment(s, power)
elif env == "estuary":
    light("Winter daylight", "SUN", (7, -6, 2.65), "ffe3bf", 3.8, 0.014)
elif env in ("settlement", "valley"):
    import landscape

    landscape.build(s, fps, length, warm)
elif env in ("space", "underwater", "laboratory", "control_room"):
    import worlds

    worlds.environment(env, bg, tree, fps, length)
elif env == "service_lift":
    from service_lift import cabin

    cabin(evaluate, fps, length, power)
elif env in ("powerhouse", "gallery", "section", "hoist", "relief"):
    import northwell

    northwell.set_lights(env, power, warm, s, evaluate, fps, length)
elif env == "studio":
    if any(c.get("persona") for c in job["characters"].values()):
        box("Portrait floor", (0, 0, -0.042), (26, 26, 0.084), mat("374350", 0, 0.82))
    if any(o.get("performance") for o in s["objects"]):
        box("Contact floor",(0,0,-.04),(60,60,.08),mat("56616a",0,.82))
        for i in range(-7,8):
            box("Metric floor marking", (i*.5,0,.0001),(.005,4,.0002),mat("899399",0,.76))
        light("Full length softbox","AREA",(2.3,-3.2,3.5),"fff4eb",160,3.2,(0,0,1.1))
    elif fast and job["models"]:
        light("Broad key", "AREA", (2, -4, 5), warm, 760 * power, 3.2, (0, 0, 1.4))
        light("Return", "AREA", (-3, 2, 4), "b1ddff", 620 * power, 2.5, (0, 0, 1.3))
        light("Fill", "AREA", (-3, -3, 3), "ffe5ce", 420 * power, 3, (0, 0, 1.1))
        box("Plinth", (0, 0, -0.04), (100, 100, 0.08), mat("24344a"))
    elif fast:
        light("Key strip", "SUN", (-4, -2, 5), warm, 1.28 * power, 0.016)
    else:
        light("Key strip", "AREA", (-3, -3, 4), warm, 630 * power, 4)
        light("Glacial rim", "AREA", (3, 3, 2), "72cfff", 960 * power, 3)
        light("Edge", "AREA", (-1, 1, -3), "ffa157", 320 * power, 2)
        box("Shadow deck", (0, 0, -1.83), (100, 100, 0.08), mat("142338", 0.4, 0.34, 2))
    scene.view_settings.exposure = 0.45
elif inside:
    import interiors

    interiors.build(s, evaluate, fps, length, power, warm)
else:
    import exterior

    exterior.build(s, evaluate, fps, length, power, warm, cfg)
if not fast and (preset == "Volumetric" or s["environment"]["weather"] == "fog"):
    mist = bpy.data.materials.new("Airborne mist")
    mist.use_nodes = True
    nodes = mist.node_tree.nodes
    nodes.remove(nodes.get("Principled BSDF"))
    volume = nodes.new("ShaderNodeVolumeScatter")
    volume.inputs["Density"].default_value = 0.019 if inside else 0.00075
    volume.inputs["Anisotropy"].default_value = 0.31
    mist.node_tree.links.new(
        volume.outputs[0], nodes["Material Output"].inputs["Volume"]
    )
    box("Light shafts", (0, 0, 0), (300, 60, 20) if inside else (7200, 7200, 500), mist)
if film:
    optics.dress(env, fps, length)
    if ("set", "wind") in tracks:
        for idx, slat in enumerate(
            o for o in scene.objects if o.name.startswith("Venetian blind")
        ):
            for frame in range(0, length, 3):
                t = frame / fps
                wind = evaluate("set", "wind", t, zero)[0]
                slat.rotation_euler.x = 0.38 + 0.084 * math.tanh(wind) * math.sin(
                    2.3 * t - idx * 0.125
                )
                key(slat, frame, "rotation_euler")
    if any(a.get("contact") == "document" for a in s["actions"]):
        paper = mat("f2e5c7")
        box("Dossier", (0.867, -0.123, 0.823), (0.284, 0.211, 0.004), paper)
        for j in range(7):
            box(
                "Record line",
                (0.792 + j * 0.023, -0.123, 0.826),
                (0.004, 0.135, 0.001),
                mat("413b32"),
            )
        box("Record tab", (0.737, -0.167, 0.828), (0.009, 0.072, 0.002), mat("b85c39"))
    if env not in (
        "estuary",
        "cave",
        "district",
        "exhibit",
        "concourse",
        "sorting",
        "cabin",
        "chartroom",
    ):
        optics.illuminate(film, power, env, fast)
    stage("Preparing simulations")
    optics.particles(film, fps, length, cfg["world_start"], s, evaluate)
for lamp in list(bpy.data.lights):
    if lamp.type == "SUN" and preset == "Overcast":
        lamp.angle = 0.75
    if lamp.type == "SUN" and preset in ("Night exterior", "Moonlight"):
        lamp.energy *= 0.25
    if ("set", "light") in tracks:
        start = lamp.energy
        for f in range(length):
            lamp.energy = start * evaluate("set", "light", f / fps, (1, 0, 0))[0]
            key(lamp, f, "energy")
stage("Configuring animations")
stage("Generating procedural geometry")
roots = {}
defaults = {}
for obj in s["objects"]:
    oid = obj["id"]
    asset = obj["asset_id"]
    root = roots[oid] = pivot(oid, obj["position"])
    root.scale = (obj["scale"],) * 3
    root["travel_m"] = obj.get("travel_m", 0)
    root.rotation_euler = obj["rotation"]

    def sample(channel, t, default=zero, target=oid):
        return evaluate(target, channel, t, default)

    for channel in ("location", "rotation"):
        if (oid, channel) in tracks:
            for f in range(length):
                attr = "location" if channel == "location" else "rotation_euler"
                setattr(root, attr, sample(channel, f / fps))
                key(root, f, attr)
    if asset == "cf_belt":
        defaults[oid] = transit.belt(root, fps, length)
    elif asset == "cf_route_line":
        defaults[oid] = transit.chart(root, s, length)
    elif obj.get("performance"):
        import performance

        defaults[oid] = performance.build(
            root, obj, job["models"][asset], fps, length, s
        )
    elif obj.get("clip_id") and asset in job["models"]:
        import imports

        defaults[oid] = imports.place_character(
            job["models"][asset], root, job["axes"][asset],
            job["clips"][obj["clip_id"]], length, obj.get("motion"),
            clips=job["clips"],
        )
    elif asset in ("station", "lift", "solo_lift", "winding", "landform"):
        import northwell

        defaults[oid] = northwell.construct(asset, root, sample, fps, length)
    elif (
        asset.startswith("cf_")
        and asset not in job["models"]
        and asset not in job["characters"]
    ):
        import worlds

        defaults[oid] = worlds.build(asset, root, sample, fps, length, obj)
    elif asset == "turbine":
        import turbine

        defaults[oid] = turbine.build(root, sample, fps, length)
    elif asset == "aircraft":
        import aircraft

        defaults[oid] = aircraft.build(root, sample, fps, length, obj, cfg)
    elif asset in job["characters"] or asset == "character":
        import human

        defaults[oid] = human.build(root, obj, job, sample, fps, length, evaluate)
        if obj.get("interaction") == "roller":
            transit.roller(root, obj, sample, fps, length)
    elif asset in job["models"]:
        import imports

        if env in ("district", "exhibit"):
            parts = imports.read(job["models"][asset], job["axes"][asset])
            lo, hi = imports.measure(parts)
            group = pivot(
                "Metric model", (-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, -lo.z), root
            )
            for part in parts:
                if not part.parent:
                    part.parent = group
                if part.type == "MESH":
                    for surface in part.data.materials:
                        if surface:
                            surface["cineforge_source_material"] = True
            defaults[oid] = ((0, 0, (hi.z - lo.z) / 2), max(hi - lo) * 2.45)
        elif env == "estuary":
            # Metric survey geometry shares one datum with the animated subject.
            parts = imports.read(job["models"][asset], job["axes"][asset])
            for part in parts:
                if not part.parent:
                    part.parent = root
            lo, hi = imports.measure(parts)
            defaults[oid] = (zero, max(hi - lo) * 1.6)
        else:
            defaults[oid] = imports.place(
                job["models"][asset], root, job["axes"][asset]
            )
    else:
        import ground

        defaults[oid] = ground.build(root, obj, sample, fps, length)

    if obj.get("wave_response") is not None:
        from sea import sail

        sail(root, obj, s, sample, fps, length, scene["detail"] == "proxy")
    elif obj.get("follow_path"):
        from path_motion import follow

        follow(root, sample, fps, length, asset, (oid, "rotation") not in tracks)

if env == "studio" and job["characters"]:
    for obj in s["objects"]:
        if obj["asset_id"] == "cf_motor":
            x, y, z = obj["position"]
            height = z - 0.9 * obj["scale"]
            if height > 0:
                box(
                    "Instrument bench",
                    (x, y, height / 2),
                    (2.42, 1, height),
                    mat("1c3240", 0.44, 0.34),
                    r=0.045,
                )
if any(obj.get("mass_kg") for obj in s["objects"]):
    from dynamics import bake

    bake(s["objects"], roots, length)

if (
    env == "studio"
    and len(roots) == 1
    and any(c.get("persona") for c in job["characters"].values())
):
    from atlas import cyclorama

    cyclorama(next(iter(roots.values())))
if any(o.get("grip") for o in s["objects"]):
    from acting import attach

    attach(roots, s["objects"], scene, length)
if film:
    optics.finish_materials(film, job, roots)
if fast and not job["hdri"] and not film:
    from kit import preview_surface

    for m in bpy.data.materials:
        if (
            m.use_nodes
            and m.name[0] in "0123456789abcdef#"
            and not any(n.type == "TEX_IMAGE" for n in m.node_tree.nodes)
        ):
            preview_surface(m, env in ("studio", "section", "hoist"))
    scene.cycles.max_bounces = 0
if cfg.get("delivery") == "production" or cfg.get("fidelity") == "photorealistic":
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.008
    scene.cycles.adaptive_min_samples = min(16, cfg["samples"])
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = max(8, scene.cycles.max_bounces)
    scene.cycles.diffuse_bounces = max(3, scene.cycles.diffuse_bounces)
    scene.cycles.transmission_bounces = 6
stage("Planning cameras")
cuts = [(round(x["start"] * fps), x["camera"]) for x in s["shots"]]
if not cuts or cuts[0][0] > 0:
    cuts.insert(0, (0, s["camera"]))
cameras = {}
for i, (start, c) in enumerate(cuts):
    stop = cuts[i + 1][0] if i + 1 < len(cuts) else length
    target = c["target"] or next(iter(roots))
    subject = roots[target]
    offset, distance = defaults[target]
    distance *= subject.scale[0] * (1.6 if cfg["vertical"] else 1)
    mode = c["preset"]
    lens = c["focal_length_mm"]
    data = bpy.data.cameras.new(mode)
    data.lens = lens
    data.sensor_width = c.get("sensor_mm", 36)
    data.clip_end = 20000
    data.clip_start = 0.025
    cam = add(f"{i + 1:02} {mode}", data)
    cameras[start] = cam
    marker = scene.timeline_markers.new(cam.name, frame=start)
    marker.camera = cam
    data.dof.use_dof = c["aperture"] > 0
    if data.dof.use_dof:
        data.dof.aperture_fstop = c["aperture"]
    solution = None
    if c.get("compose") and not c["position"]:
        import composition

        asset = next(o["asset_id"] for o in s["objects"] if o["id"] == target)
        solution = composition.choose(subject, offset, distance, c, start, stop, asset)
    anchor = None
    tracked = None
    for f in range(start, stop):
        scene.frame_set(f)
        u = smooth((f - start) / max(1, stop - 1 - start))
        if film:
            fraction = (f - start) / max(1, stop - start - 1)
            u = fraction**3 * (10 + fraction * (-15 + 6 * fraction))
        angle = -0.45
        if mode == "Orbit":
            angle = -1.15 + u * 1.8
        if mode.startswith("Pan"):
            angle = (0.5 - u) * (1 if mode == "Pan left" else -1)
        d = distance * {
            "Establishing": 1.55,
            "Wide": 1.26,
            "Medium": 0.69,
            "Close-up": 0.34,
            "Detail": 0.25,
            "Extreme close-up": 0.17,
            "Dolly in": 1.26 - 0.45 * u,
            "Dolly out": 0.81 + 0.45 * u,
        }.get(mode, 1)
        off = Vector(c["offset"]).lerp(Vector(c["end_offset"] or c["offset"]), u)
        point = (
            subject.matrix_world.translation + Vector(offset) * subject.scale[0] + off
        )
        if c["position"]:
            pos = Vector(c["position"]).lerp(
                Vector(c["end_position"] or c["position"]), u
            )
            if c.get("control"):
                pos += (
                    u
                    * (1 - u)
                    * (
                        2 * Vector(c["control"])
                        - Vector(c["position"])
                        - Vector(c["end_position"] or c["position"])
                    )
                )
            if c["follow"]:
                pos += subject.matrix_world.translation
        else:
            delta = Vector((math.sin(angle), -math.cos(angle), 0.24))
            delta = Vector(
                {
                    "Aerial": (0.3, -0.9, 1.2),
                    "Low angle": (0.6, -1, -0.18),
                    "Top down": (0, -0.001, 1),
                    "Over shoulder": (-0.55, -0.2, 0.14),
                }.get(mode, delta)
            )
            # Keep generated moves under the roof and inside the tunnel bore.
            # Operator-specified paths above remain authoritative.
            if env == "tunnel":
                delta = Vector((-0.93, -0.29, 0.16))
            if env in ("office", "corridor", "residential") and mode == "Tracking shot":
                delta = Vector((-0.12, -1, 0.08))
            pos = point + delta * d
            if env == "tunnel":
                pos.y = min(3.45, max(-3.45, pos.y))
                pos.z = min(3.65, pos.z)
            elif env == "hangar":
                pos.z = min(11, pos.z)
            elif inside:
                pos.z = min(2.69, pos.z)
        if solution:
            path, lead = solution
            pos = point + path
            point += lead
            if mode in ("Dolly in", "Dolly out"):
                pos += path * 0.12 * (1 - u if mode == "Dolly in" else u)
        if not c["position"] and mode == "Crane":
            pos.z += u * distance * 0.24
        if not c["position"] and mode == "POV":
            pos = subject.matrix_world @ Vector((0.19, 0, 1.68))
            point = subject.matrix_world @ Vector((3, 0, 1.56)) + off
        if mode == "Static" and (
            not c["position"] or any(o.get("mass_kg") for o in s["objects"])
        ):
            if anchor is None:
                anchor = (pos.copy(), point.copy())
            pos, point = anchor[0].copy(), anchor[1]
        pos.z = max(0.08, pos.z) + c["shake"] * 0.01 * math.sin(32 * f / fps)
        if c.get("lag"):
            alpha = 1 - math.exp(-1 / (fps * c["lag"]))
            tracked = point.copy() if tracked is None else tracked.lerp(point, alpha)
            point = tracked.copy()
        if env == "ocean" and s.get("simulation") and c["follow"]:
            # Dampen heave on the tracking platform and protect surface clearance.
            pos.z = max(
                pos.z - 0.78 * subject.matrix_world.translation.z,
                s["simulation"]["ocean"]["height"] * 0.65 + 0.25,
            )
            point.z -= 0.37 * subject.matrix_world.translation.z
        cam.location = pos
        aim(cam, point)
        key(cam, f, "location", "rotation_euler")
        if data.dof.use_dof:
            data.dof.focus_distance = c["focus_distance"] or (pos - point).length
            key(data.dof, f, "focus_distance")
scene.camera = cameras[0]
scene.frame_set(0)
cache = Path(job["cache"])
out = Path(job["out"])
if job.get("planes"):
    from projection import stage_planes

    stage_planes(scene, job["planes"])
if s.get("direction"):
    from bpy_extras.object_utils import world_to_camera_view

    anchors = {
        **roots,
        **{o.name[4:]: o for o in scene.objects if o.name.startswith("pin_")},
    }

    def project(o):
        p = world_to_camera_view(scene, scene.camera, o.matrix_world.translation)
        return [round(p.x, 6), round(1 - p.y, 6)] if p.z > 0 else None

    samples = []
    from telemetry import recording

    with recording(cache, scene, s, roots, fps) as record:
        for f in range(length):
            scene.frame_set(f)
            samples.append(
                {
                    "eye": list(scene.camera.location),
                    "at": {k: project(v) for k, v in anchors.items()},
                }
            )
            record(f)
    (cache / "camera.json").write_text(json.dumps(samples))
    scene.frame_set(0)
if env == "estuary":
    import estuary

    estuary.build(
        scene, s["environment"].get("water_entry"), evaluate, fps, length, s["seed"]
    )
save_and_render(cameras, env)
