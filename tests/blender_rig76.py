"""Headless transfer/skin regression on authored test data. No production assets."""

import json
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "engine/renderer/stage"))
bpy.ops.wm.read_factory_settings(use_empty=True)

from imports import place_character, read
from kit import add, pivot, scene
from retarget import humanoid
from skin_audit import skin_report

dest = Path(sys.argv[-1])
source = dest / "input.blend"
target = dest / "weighted.blend"
objects = read(str(source))
rig = next(o for o in objects if o.type == "ARMATURE")
rig.animation_data_clear()
for bone in rig.pose.bones:
    bone.matrix_basis.identity()
# Mixamo-style naming on the receiving FK rig, with a different heading.
for role, bone in humanoid(rig).items():
    if role in ("Pelvis", "Spine", "Head"):
        name = "Hips" if role == "Pelvis" else role
    else:
        segment, side = role.split(".")
        name = ("Left" if side == "L" else "Right") + {
            "Thigh": "UpLeg",
            "Shin": "Leg",
        }.get(segment, segment)
    bone.name = "mixamorig:" + name
rig.rotation_euler.z = -1.57079632679
# A connected weight strip with two influences on every vertex. Never rendered.
data = bpy.data.meshes.new("Synthetic binding test")
n = len(rig.data.bones)
data.from_pydata(
    [(x, 0, z * 1.78 / (n - 1)) for z in range(n) for x in (-0.1, 0.1)],
    [],
    [(i, i + 1, i + 3, i + 2) for i in range(0, n * 2 - 2, 2)],
)
skin = add("Strip", data, parent=rig)
groups = [skin.vertex_groups.new(name=b.name) for b in rig.data.bones]
for i, g in enumerate(groups):
    g.add([2 * i, 2 * i + 1], 0.6, "REPLACE")
    groups[i - 1].add([2 * i, 2 * i + 1], 0.4, "REPLACE")
skin.modifiers.new("Bind", "ARMATURE").object = rig
skin.shape_key_add(name="Basis")
skin.shape_key_add(name="Blink")
objects.add(skin)
audit, keys, issues = skin_report(objects)
assert audit["status"] == "pass" and keys == ["Blink"] and not issues
bpy.data.libraries.write(str(target), objects)
groups[0].remove([0, 1])
groups[-1].remove([0])
bad, _, issues = skin_report(objects)
assert bad["status"] == "failed" and bad["unweighted"] == bad["unnormalized"] == 1
try:
    humanoid(rig, {"mixamorig:Head": "Foot.R"})
except ValueError as e:
    assert "Ambiguous" in str(e)
    rejection = str(e)
else:
    raise AssertionError("Ambiguous mapping accepted")
for ob in objects:
    bpy.data.objects.remove(ob, do_unlink=True)
root = pivot("Performer")
root.rotation_euler.z = 0.4
scene.render.fps = 24
place_character(
    str(target),
    root,
    "AUTO",
    [str(source), "AUTO"],
    10,
    {"action": "Acknowledge", "category": "locomotion", "speed": 1.0},
    height=1.95,
)
dst = next(o for o in bpy.data.objects if o.type == "ARMATURE")
assert dst["motion_joints"] == 15
assert dst["motion_contacts"] == 2
assert dst["motion_slip_before_m"] > 0.045
assert dst["motion_slip_after_m"] < 0.005
scene.frame_set(9)
assert abs(dst["motion_scale"] - 1.95 / 1.78) < 1e-4
assert abs(root.location.length - 0.054 * 1.95 / 1.78) < 1e-4
assert dst.pose.bones["mixamorig:LeftArm"].rotation_quaternion.angle > 0.3
# An in-place clip should keep the stage path. Loading the same action on
# a second actor must resolve its own Blender-suffixed action name.
walker = pivot("Path performer")
for f in (0, 9):
    walker.location.y = 0.15 * f
    walker.keyframe_insert("location", frame=f)
place_character(
    str(target),
    walker,
    "AUTO",
    [str(source), "AUTO"],
    10,
    {"action": "Acknowledge", "speed": 1.0, "in_place": True},
)
scene.frame_set(9)
assert abs(walker.location.y - 1.35) < 1e-4 and abs(walker.location.x) < 1e-4
report = {
    "skin": audit,
    "missing_weights": issues,
    "mismatch": rejection,
    "motion": dict(dst.items()),
}
(dest / "transfer.json").write_text(json.dumps(report, indent=2))
print(report)
