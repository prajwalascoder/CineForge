"""Inspect actual animated transforms in a reopened Meridian .blend."""

import json
import sys
from pathlib import Path

import bpy

study, destination = sys.argv[sys.argv.index("--") + 1 :]
scene = bpy.context.scene
markers = sorted(scene.timeline_markers, key=lambda m: m.frame)
assert len(markers) == {"A": 6, "B": 5, "C": 4}[study]
subjects = {
    "A": ["lead", "Sliding partition"],
    "B": ["m07", "Wheel axle", "Tyres", "Gear hinge", "Inlet fan"],
    "C": ["Intake casing", "Low pressure rotor", "Compressor stage"],
}[study]
poses = {k: set() for k in subjects}
cameras = {m.camera.name: set() for m in markers}
steps = {k: [] for k in cameras}


def signature(matrix):
    return tuple(round(v, 5) for row in matrix for v in row)


for k in subjects:
    assert (
        bpy.data.objects[k].animation_data or bpy.data.objects[k].parent.animation_data
    ), k
if study == "A":
    actor = next(o for o in scene.objects if o.type == "ARMATURE")
    assert actor.animation_data.action.fcurves
    joints = {b.name: set() for b in actor.pose.bones}
    soles = [o for o in scene.objects if o.name.startswith("Oxford sole")]
    assert len(soles) == 2 and all(o.find_armature() == actor for o in soles)
    contact = []
previous = pos = orientation = None
turns = []
for f in range(scene.frame_end + 1):
    scene.frame_set(f)
    camera = max((m for m in markers if m.frame <= f), key=lambda m: m.frame).camera
    assert scene.camera == camera
    cameras[camera.name].add(signature(camera.matrix_world))
    rotation = camera.matrix_world.to_quaternion()
    if previous == camera:
        turns.append(orientation.rotation_difference(rotation).angle)
        steps[camera.name].append((camera.location - pos).length)
    orientation = rotation
    previous = camera
    pos = camera.location.copy()
    for k in subjects:
        o = bpy.data.objects[k]
        poses[k].add(signature(o.matrix_basis if k != "Wheel axle" else o.matrix_world))
    if study == "A":
        for bone in actor.pose.bones:
            joints[bone.name].add(signature(bone.matrix_basis))
        dg = bpy.context.evaluated_depsgraph_get()
        contact.append(
            [
                min((o.matrix_world @ v.co).z for v in o.data.vertices)
                for o in (shoe.evaluated_get(dg) for shoe in soles)
            ]
        )
assert all(len(v) > 2 for v in poses.values()), {k: len(v) for k, v in poses.items()}
assert all(len(v) > 2 for v in cameras.values())


assert max(turns) < 0.3, max(turns)
assert max(map(max, steps.values())) < {"A": 0.24, "B": 10, "C": 0.47}[study]


def counts(groups):
    return {k: len(v) for k, v in groups.items()}


report = {
    "maximum_camera_rotation_rad": round(max(turns), 5),
    "transforms": counts(poses),
    "camera_poses": counts(cameras),
    "maximum_camera_step_m": {k: round(max(v), 5) for k, v in steps.items()},
}
if study == "A":
    assert min(len(joints[n]) for n in ["Thigh.L", "Shin.R", "Head", "Spine"]) > 15
    report.update(
        bone_poses=counts(joints),
        max_nearest_sole_error_m=max(abs(min(pair)) for pair in contact),
        max_lift_m=max(map(max, contact)),
    )
    assert report["max_nearest_sole_error_m"] < 0.025 and report["max_lift_m"] > 0.06, (
        report
    )
Path(destination).write_text(json.dumps(report))
