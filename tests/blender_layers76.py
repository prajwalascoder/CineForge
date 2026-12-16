"""Non-rendering NLA exercise. Run after blender_rig76.py in a fixture directory."""

import json
import sys
from pathlib import Path

import bpy
from mathutils import Quaternion

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "engine/renderer/stage"))
bpy.ops.wm.read_factory_settings(use_empty=True)

from imports import place_character, read
from kit import pivot, scene

dest = Path(sys.argv[-1])
base = dest / "input.blend"
scene.render.fps = 24


def take(name, arm, leg, stride):
    objects = read(str(base))
    rig = next(o for o in objects if o.type == "ARMATURE")
    rig.animation_data_clear()
    for bone in rig.pose.bones:
        bone.matrix_basis.identity()
    for f in [0, 24]:
        for role, angle in [("Arm.L", arm), ("Thigh.L", leg)]:
            bone = rig.pose.bones[role]
            bone.rotation_quaternion = Quaternion((1, 0, 0), angle)
            bone.keyframe_insert("rotation_quaternion", frame=f)
        hips = rig.pose.bones["Pelvis"]
        hips.location.x = f * stride
        hips.keyframe_insert("location", frame=f)
    rig.animation_data.action.name = name
    path = dest / (name + ".blend")
    bpy.data.libraries.write(str(path), {rig})
    for ob in objects:
        bpy.data.objects.remove(ob, do_unlink=True)
    return [str(path), "AUTO"]


second = take("Continue", -0.6, 0.25, 0.003)
gesture = take("Salute", 1.2, 1.4, 0.08)
layers = [
    {
        "body": "full",
        "at": 0.5,
        "fade": 4 / 24,
        "clip_id": "second",
        "action": "Continue",
    },
    {
        "body": "upper",
        "at": 20 / 24,
        "duration": 8 / 24,
        "fade": 2 / 24,
        "clip_id": "gesture",
        "action": "Salute",
    },
]
scene.frame_set(0)
root = pivot("Operator")
place_character(
    str(dest / "weighted.blend"),
    root,
    "AUTO",
    [str(base), "AUTO"],
    32,
    {"action": "Acknowledge", "layers": layers},
    clips={"second": second, "gesture": gesture},
)
rig = next(o for o in bpy.data.objects if o.type == "ARMATURE")
assert len(rig.animation_data.nla_tracks) == 3
report = []
for f in range(32):
    scene.frame_set(f)
    arm = rig.pose.bones["mixamorig:LeftArm"].rotation_quaternion.to_exponential_map().x
    leg = (
        rig.pose.bones["mixamorig:LeftUpLeg"].rotation_quaternion.to_exponential_map().x
    )
    report.append([f, arm, leg, root.location.x])
print("NLA", report[11::2])
(dest / "layers.json").write_text(json.dumps(report, indent=2))
assert all(report[i][1] > report[i + 1][1] for i in range(12, 16))
assert abs(report[14][1] + 0.073) < 0.005
assert abs(report[23][1] - 1.2) < 0.001 and abs(report[29][1] + 0.6) < 0.001
assert all(abs(report[i][2] - 0.25) < 0.001 for i in range(17, 32))
assert all(0 < report[i + 1][3] - report[i][3] < 0.007 for i in range(31))

# Contact constraints are authored after NLA mixing and must not mute the overlay.
second_actor = pivot("Locomotion")
place_character(
    str(dest / "weighted.blend"),
    second_actor,
    "AUTO",
    [str(base), "AUTO"],
    10,
    {
        "action": "Acknowledge",
        "category": "locomotion",
        "layers": [
            {
                "body": "upper",
                "at": 1 / 24,
                "duration": 8 / 24,
                "fade": 2 / 24,
                "clip_id": "gesture",
                "action": "Salute",
            }
        ],
    },
    clips={"gesture": gesture},
)
walking = next(o for o in bpy.data.objects if o.type == "ARMATURE" and o != rig)
scene.frame_set(5)
assert walking["motion_contacts"] == 2 and walking["motion_slip_after_m"] < 0.005
assert (
    abs(
        walking.pose.bones["mixamorig:LeftArm"]
        .rotation_quaternion.to_exponential_map()
        .x
        - 1.2
    )
    < 0.001
)
print("NLA contact slip", walking["motion_slip_after_m"])

# Check actual saved editable strips survive a fresh scene load.
actor_name = rig.name
saved = dest / "layers.blend"
bpy.ops.wm.save_as_mainfile(copy=True, filepath=str(saved))
bpy.ops.wm.open_mainfile(filepath=str(saved), load_ui=False, use_scripts=False)
bpy.context.scene.frame_set(23)
saved_actor = bpy.data.objects[actor_name]
assert len(saved_actor.animation_data.nla_tracks) == 3
assert (
    abs(
        saved_actor.pose.bones["mixamorig:LeftArm"]
        .rotation_quaternion.to_exponential_map()
        .x
        - 1.2
    )
    < 0.001
)
