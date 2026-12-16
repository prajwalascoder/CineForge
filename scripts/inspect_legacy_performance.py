"""Measure the previous passage scene through a read-only Blender inspection."""

import collections
import json
import sys
from pathlib import Path

import bpy

src = Path(sys.argv[sys.argv.index("--") + 1])
dest = Path(sys.argv[-1])
if (
    src.suffix.lower() != ".blend"
    or dest.suffix.lower() != ".json"
    or dest.is_symlink()
):
    raise ValueError("Specify an archived Blender scene and a separate JSON report.")
bpy.ops.wm.open_mainfile(filepath=str(src), load_ui=False, use_scripts=False)
s = bpy.context.scene
o = s.objects
report = {
    "counts": dict(collections.Counter(ob.type for ob in o)),
    "frames": s.frame_end + 1,
    "mats": len(bpy.data.materials),
    "textures": len(
        [
            n
            for m in bpy.data.materials
            if m.use_nodes
            for n in m.node_tree.nodes
            if n.type == "TEX_IMAGE"
        ]
    ),
    "skin_modifiers": sum(
        1 for obj in o for m in obj.modifiers if m.type == "ARMATURE"
    ),
    "settings": [
        s.render.engine,
        s.render.fps,
        s.cycles.samples,
        s.cycles.diffuse_bounces,
        s.cycles.max_bounces,
        s.render.resolution_x,
        s.render.resolution_y,
        s.view_settings.view_transform,
        s.view_settings.exposure,
        s.cycles.use_denoising,
    ],
    "cameras": [(c.name, c.data.lens) for c in o if c.type == "CAMERA"],
    "meshes": {},
}
for ob in o:
    if (
        ob.type == "MESH"
        and ob.name.split(".")[0]
        in [
            "Helmet",
            "Glove finger",
            "Drysuit",
            "Forearm",
            "Upper arm",
            "Thigh",
            "Fin blade",
            "Boot",
            "Metacarpals",
            "Thumb",
            "Shin",
            "Harness",
            "Limestone passage",
            "Flowstone",
            "Broken calcite",
            "Floodline",
            "Dry shelf",
        ]
        and "." not in ob.name
    ):
        report["meshes"][ob.name] = {
            "verts": len(ob.data.vertices),
            "faces": len(ob.data.polygons),
            "groups": len(ob.vertex_groups),
            "uv": len(ob.data.uv_layers),
            "dims": [round(i, 3) for i in ob.dimensions],
            "mats": [m.name for m in ob.data.materials],
        }
report["actions"] = len(bpy.data.actions)
if o.get("Heel") and o["Heel"].animation_data and o["Heel"].animation_data.action:
    curves = [
        c
        for c in o["Heel"].animation_data.action.fcurves
        if c.data_path == "rotation_euler"
    ]
    if len(curves) > 1:
        report["heel_y"] = [
            (k.co.x, round(k.co.y, 3), k.interpolation)
            for k in curves[1].keyframe_points[:6]
        ]
    for name in ["diver", "Glove", "Heel"]:
        if o.get(name) and s.frame_end >= 1:
            a = []
            for frame in range(s.frame_end + 1):
                s.frame_set(frame)
                a.append(o[name].matrix_world.translation.copy())
            speeds = [s.render.fps * (p - q).length for p, q in zip(a[1:], a)]
            report[name + " speed"] = [min(speeds), max(speeds)]
print(json.dumps(report, indent=2), flush=True)
dest.write_text(json.dumps(report, indent=2))
