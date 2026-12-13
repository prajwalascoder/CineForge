"""Inspect evaluated transforms and mesh contact in saved, editable scenes."""

import json
import sys
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

study, dest = sys.argv[-2:]
scene = bpy.context.scene
subjects = {
    "A": ["lead", "Hinged door"],
    "B": ["m07", "Inlet fan", "Gear hinge", "Tyres"],
    "C": ["Low pressure rotor", "Intake casing", "Compressor stage"],
}[study]
animated = {k: set() for k in subjects}


def signature(mat):
    return tuple(round(v, 6) for row in mat for v in row)


markers = sorted(scene.timeline_markers, key=lambda m: m.frame)
if study == "A":
    (actor,) = [o for o in scene.objects if o.type == "ARMATURE"]
    soles = [o for o in scene.objects if o.name.startswith("Oxford sole")]
    assert len(soles) == 2
    bones = {b.name: set() for b in actor.pose.bones}
    last = {}
    feet = []
    slips = []
    targets = {"Handle contact": [], "Mouse": []}
    deltas = []
    previous = {}
cameras = {m.camera.name: set() for m in markers}
turns = []
steps = []
speed = []
centers = []
old = prev = location = None
for f in range(scene.frame_end + 1):
    scene.frame_set(f)
    t = f / scene.render.fps
    cam = scene.camera
    assert (
        cam == max((m for m in markers if m.frame <= f), key=lambda m: m.frame).camera
    )
    matrix = cam.matrix_world.copy()
    cameras[cam.name].add(signature(matrix))
    if old == cam:
        a = matrix.to_quaternion().rotation_difference(prev.to_quaternion()).angle
        turns.append(min(a, 6.28318531 - a))
        steps.append((matrix.translation - prev.translation).length)
    prev = matrix
    old = cam
    for k, values in animated.items():
        ob = scene.objects[k]
        values.add(signature(ob.matrix_basis))
    sub = scene.objects[subjects[0]]
    if study in ("A", "B"):
        if f:
            speed.append((sub.location - location).length * scene.render.fps)
        location = sub.location.copy()
        screen = world_to_camera_view(
            scene, cam, location + Vector((0, 0, 0.86 if study == "A" else 0))
        )
        centers.append(tuple(round(v, 3) for v in screen))
    if study == "A":
        dg = bpy.context.evaluated_depsgraph_get()
        for b in actor.pose.bones:
            bones[b.name].add(signature(b.matrix_basis))
            pos = actor.matrix_world @ b.tail
            if b.name in previous:
                deltas.append(((pos - previous[b.name]).length, f, b.name))
            previous[b.name] = pos
        pair = []
        for o in soles:
            mesh = o.evaluated_get(dg)
            z = min((mesh.matrix_world @ v.co).z for v in mesh.data.vertices)
            pair.append(z)
            ankle = actor.pose.bones[
                next(g.name for g in o.vertex_groups if g.name.startswith("Foot"))
            ]
            p = actor.matrix_world @ ankle.head
            if (
                z < 0.0015
                and o.name in last
                and last[o.name][0] < 0.0015
                and (t < 11.44 or t > 16.4)
            ):
                slips.append((p - last[o.name][1]).length)
            last[o.name] = (z, p)
        feet.append(pair)
        hand = actor.pose.bones["Hand.R"]
        palm = actor.matrix_world @ hand.head.lerp(hand.tail, 0.112 / 0.172)
        for name, start, end, offset in [
            ("Handle contact", 5.37, 5.68, 0),
            ("Mouse", 17.68, 19.68, 0.051),
        ]:
            if start <= t <= end:
                p = scene.objects[name].matrix_world.translation + Vector(
                    (0, 0, offset)
                )
                targets[name].append((p - palm).length)
report = {
    "frames": scene.frame_end + 1,
    "cameras": {k: len(v) for k, v in cameras.items()},
    "transforms": {k: len(v) for k, v in animated.items()},
    "max_camera_rotation": max(turns),
    "max_camera_step": max(steps),
    "peak_subject_speed": max(speed, default=0),
    "subject_center_outside": sum(
        not (0 <= x <= 1 and 0 <= y <= 1 and z > 0) for x, y, z in centers
    ),
}
if study == "A":
    report.update(
        bones={k: len(v) for k, v in bones.items()},
        max_bone_step=max(deltas),
        max_support_error=max(abs(min(f)) for f in feet),
        max_swing=max(max(f) for f in feet),
        max_walk_stance_step=max(slips),
        max_hand_offset={k: max(v) for k, v in targets.items()},
    )
Path(dest).write_text(json.dumps(report, indent=2))
assert all(len(v) > 2 for v in animated.values())
assert all(len(v) > 2 for v in cameras.values()) and max(turns) < 0.33
if study == "A":
    assert (
        report["max_support_error"] < 0.012
        and report["max_swing"] > 0.055
        and report["max_walk_stance_step"] < 0.025
    ), report
    assert (
        max(report["max_hand_offset"].values()) < 0.03
        and report["bones"]["Thigh.R"] > 30
    ), report
