"""Headless, matched-camera Cycles stills from the previous and current set.

Run inside Blender with --disable-autoexec. See docs/PHASE76_ENVIRONMENT.md.
"""

import argparse
import json
import sys
from pathlib import Path
from time import perf_counter

import bpy

SHOTS = {
    "D-wide": ((-82, -10, 35), (1, 0, 28), 24),
    "D-close": ((-9, -2.4, 2.37), (-4.2, -4.48, 2.56), 32),
    "E-entry": ((-12.5, -2.1, 4.1), (0, 0, 3.52), 27),
    "E-pool": ((2.63, -1.22, 2.62), (8, 1.22, 2.42), 23),
}


def prepare(args):
    if args.previous:
        bpy.ops.wm.open_mainfile(
            filepath=str(args.previous.resolve()), load_ui=False, use_scripts=False
        )
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True)
    sys.path.insert(
        0, str(Path(__file__).resolve().parents[1] / "engine/renderer/stage")
    )
    from kit import add, aim, channels, ramp, scene

    if not args.previous:
        import karst

        scene["world_start_s"] = 0.0
        scene["detail"] = "full"
        scene.frame_start = 0
        scene.frame_end = 23
        scene.world = bpy.data.worlds.new("Daylight")
        scene.world.use_nodes = True
        tree = scene.world.node_tree
        bg = tree.nodes["Background"]
        sky = ramp(
            tree,
            channels(tree, tree.nodes.new("ShaderNodeTexCoord").outputs["Normal"]),
            [(0, "7395c1"), (0.46, "f1f4ff"), (0.58, "b5d2db"), (1, "495161")],
        )
        tree.links.new(sky, bg.inputs[0])
        args_dict = {
            "world": {"detail": "full", "vista": True, "water_level": 1.35, "seed": 37},
            "camera": {"position": SHOTS["D-wide"][0], "focal_length_mm": 24},
            "shots": [],
        }
        maps = json.loads(args.terrain_maps.read_text()) if args.terrain_maps else {}
        karst.build(
            args_dict,
            12,
            24,
            1,
            {"profile": "Preview", "viewport": False, "terrain_maps": maps},
        )
    if args.nature:
        from biome import entrance_grade
        from kit import light

        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from review_dressing import dress

        dress(args.nature, lambda x, y: entrance_grade(x, y, 37))
        light(
            "Sky opening",
            "AREA",
            (-7.8, -1.4, 4.2),
            "fff6e0",
            155,
            1.45,
            (-7, -2.3, 1.8),
        )
        SHOTS["D-close"] = ((-8.64, -0.79, 2.54), (-6.96, -2.46, 1.93), 47)
    scene.timeline_markers.clear()
    for o in list(scene.objects):
        if o.type == "CAMERA":
            bpy.data.objects.remove(o, do_unlink=True)
    for name, (eye, at, lens) in SHOTS.items():
        camera = add(name, bpy.data.cameras.new(name), eye)
        camera.data.lens = lens
        camera.data.sensor_width = 36
        camera.data.clip_start = 0.025
        camera.data.clip_end = 20000
        aim(camera, at)
    scene.camera = scene.objects["D-close" if args.nature else "D-wide"]
    if args.nature:
        focus = scene.camera.data.dof
        focus.use_dof = True
        focus.focus_distance = 2.39
        focus.aperture_fstop = 4.5
    scene.frame_set(6)
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = args.samples
    scene.cycles.use_adaptive_sampling = False
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 4
    scene.cycles.diffuse_bounces = 1
    scene.cycles.sample_clamp_indirect = 3
    scene.render.use_persistent_data = True
    scene.render.resolution_percentage = 100
    scene.render.resolution_x = args.width
    scene.render.resolution_y = round(args.width * 9 / 16)
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = 0
    scene["review"] = "Illustrative diagnostic. No survey data or production approval."
    bpy.context.preferences.filepaths.save_version = 0
    if not args.previous or args.nature:
        if (
            args.previous
            and args.previous.resolve() == args.folder / "environment.blend"
        ):
            raise ValueError(
                "Choose a separate output directory to preserve the reference"
            )
        bpy.ops.file.pack_all()
        bpy.ops.wm.save_as_mainfile(
            filepath=str(args.folder / "environment.blend"), compress=True
        )
    return scene


def benchmark():
    p = argparse.ArgumentParser()
    p.add_argument("folder", type=Path)
    p.add_argument("--previous", type=Path)
    p.add_argument("--nature", type=Path)
    p.add_argument("--terrain-maps", type=Path)
    p.add_argument("--samples", type=int, default=6)
    p.add_argument("--width", type=int, default=960)
    p.add_argument("--neutral", action="store_true")
    p.add_argument("--shots", nargs="+", choices=SHOTS, default=list(SHOTS))
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    args.folder = args.folder.resolve()
    args.folder.mkdir(exist_ok=True, parents=True)
    start = perf_counter()
    scene = prepare(args)
    report = {
        "version": bpy.app.version_string,
        "samples": args.samples,
        "width": args.width,
        "objects": len(scene.objects),
        "geometry": len(bpy.data.meshes),
        "device": "CPU",
        "setup_s": round(perf_counter() - start, 2),
        "measurements": [],
    }
    from kit import light

    for profile in ["lit", "neutral"] if args.neutral else ["lit"]:
        if profile == "neutral":
            scene.view_settings.look = "None"
            for obj in scene.objects:
                if obj.type == "LIGHT":
                    obj.hide_render = True
            light("Diagnostic sun", "SUN", (-6, -3, 7), "ffffff", 2, 0.42)
            light(
                "Diagnostic fill", "AREA", (4, -1, 3.8), "ffffff", 480, 3, (7, 1, 1.7)
            )
            light(
                "Diagnostic reflector", "AREA", (-4, 2, 6), "ffffff", 640, 4, (0, 0, 3)
            )
        for name in args.shots:
            scene.camera = scene.objects[name]
            path = args.folder / f"{name}-{profile}.png"
            scene.render.filepath = str(path)
            start = perf_counter()
            bpy.ops.render.render(write_still=True)
            report["measurements"].append(
                {
                    "file": path.name,
                    "s": round(perf_counter() - start, 2),
                    "camera": SHOTS[name],
                }
            )
            (args.folder / "measurements.json").write_text(json.dumps(report, indent=2))


if __name__ == "__main__":
    benchmark()
