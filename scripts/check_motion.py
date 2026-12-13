"""Blender-only interchange exercise with an authored FK fixture, never a capture claim."""

import json
import sys
from math import pi, sin
from pathlib import Path

import bpy
from mathutils import Quaternion

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "engine/renderer/stage"))
bpy.ops.wm.read_factory_settings(use_empty=True)
from kit import add, pivot, scene
from retarget import bake

dest = Path(sys.argv[-1]).resolve()
dest.mkdir(exist_ok=True, parents=True)


def skeleton(label, root):
    bpy.ops.object.select_all(action="DESELECT")
    data = bpy.data.armatures.new(label)
    obj = add(label, data, parent=root)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")

    def bone(name, head, tail, parent=None):
        b = data.edit_bones.new(name)
        b.head = head
        b.tail = tail
        if parent:
            b.parent = data.edit_bones[parent]

    bone("Pelvis", (0, 0, 0.93), (0, 0, 1.045))
    bone("Spine", (0, 0, 1.045), (0, 0, 1.49), "Pelvis")
    bone("Head", (0, 0, 1.49), (0, 0, 1.78), "Spine")
    for side, tag in [(1, ".L"), (-1, ".R")]:
        x = side * 0.097
        y = side * 0.205
        bone("Thigh" + tag, (0, x, 0.93), (0, x, 0.50), "Pelvis")
        bone("Shin" + tag, (0, x, 0.50), (0, x, 0.07), "Thigh" + tag)
        bone("Foot" + tag, (0, x, 0.07), (0.17, x, 0.07), "Shin" + tag)
        bone("Arm" + tag, (0, y, 1.435), (0, y, 1.116), "Spine")
        bone("Forearm" + tag, (0, y, 1.116), (0, y, 0.837), "Arm" + tag)
        bone("Hand" + tag, (0, y, 0.837), (0, y, 0.665), "Forearm" + tag)
    bpy.ops.object.mode_set(mode="OBJECT")
    return obj


scene.render.fps = 24
scene.frame_start = 1
scene.frame_end = 25
src = skeleton("Source", None)
for i in range(25):
    for b in src.pose.bones:
        if b.name == "Pelvis":
            b.location.x = 0.006 * i
            b.keyframe_insert("location", frame=i + 1)
        if b.name in ("Arm.L", "Head"):
            b.rotation_quaternion = Quaternion((1, 0, 0), sin(pi * i / 24) * 0.47)
        b.keyframe_insert("rotation_quaternion", frame=i + 1)
src.animation_data.action.name = "Acknowledge"
bpy.ops.wm.save_as_mainfile(copy=True, filepath=str(dest / "input.blend"))
bpy.ops.export_anim.bvh(filepath=str(dest / "input.bvh"), frame_start=1, frame_end=25)
bpy.ops.export_scene.fbx(
    filepath=str(dest / "input.fbx"),
    object_types={"ARMATURE"},
    add_leaf_bones=False,
    bake_anim_use_all_actions=False,
    bake_anim_use_nla_strips=False,
)
bpy.ops.export_scene.gltf(
    filepath=str(dest / "input.glb"),
    export_format="GLB",
    export_animations=True,
    export_skins=True,
    export_def_bones=False,
)
bpy.data.objects.remove(src, do_unlink=True)
for a in list(bpy.data.actions):
    bpy.data.actions.remove(a, do_unlink=True)
report = {}
for ext in ("blend", "bvh", "fbx", "glb"):
    try:
        scene.frame_set(0)
        root = pivot("Placement")
        dst = skeleton("Target", root)
        bake(
            dst,
            root,
            [str(dest / f"input.{ext}"), "Z" if ext == "bvh" else "AUTO"],
            48,
            {"speed": 1.1, "start": 0.04, "stop": 0.94, "loop": True, "blend": 0.12},
        )
        pts = []
        angles = []
        for f in range(48):
            scene.frame_set(f)
            pts.append(root.location.copy())
            angles.append(dst.pose.bones["Arm.L"].rotation_quaternion.angle)
        result = {
            "bones": dst["motion_joints"],
            "displacement_m": (pts[-1] - pts[0]).length,
            "rotation_rad": max(angles) - min(angles),
        }
        assert (
            result["bones"] == 15
            and 0.18 < result["displacement_m"] < 0.41
            and result["rotation_rad"] > 0.22
        ), result
        report[ext] = result
    except Exception as exc:  # noqa: BLE001 - collect all importer diagnostics
        report[ext] = str(exc) or type(exc).__name__
(dest / "report.json").write_text(json.dumps(report, indent=2) + "\n")
print(report)
assert all(isinstance(r, dict) for r in report.values())
