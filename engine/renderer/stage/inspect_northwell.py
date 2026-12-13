"""Reopen the authored Blender projects and measure evaluated transforms."""

import json
import sys
from pathlib import Path

import bpy

folder = Path(sys.argv[-1])
subjects = {
    "inlet": ["pin_launch"],
    "crest": ["Wind rotor"],
    "core": ["Wind rotor"],
    "dispatch": ["chief", "second"],
    "crossing": ["chief", "second"],
    "panel": [],
    "cutaway": ["Front slice"],
    "fault": ["Coupling"],
    "couple": ["Coupling", "Winding drum"],
    "ascent": ["Cabin", "Sheave"],
    "return": ["Wind rotor"],
}


def signature(m):
    return tuple(round(v, 5) for row in m for v in row)


def inspect(shot, names):
    bpy.ops.wm.open_mainfile(
        filepath=str(folder / "Blender" / (shot + ".blend")),
        load_ui=False,
        use_scripts=False,
    )
    scene = bpy.context.scene
    animated = [
        o for o in scene.objects if any(o.name.split(".")[0] == n for n in names)
    ]
    rigs = [o for o in scene.objects if o.type == "ARMATURE"]
    if shot in ("dispatch", "crossing", "panel"):
        assert len(rigs) == 2 and all(r.animation_data.action.fcurves for r in rigs)
    bones = {r.name: {b.name: set() for b in r.pose.bones} for r in rigs}
    poses = {o.name: set() for o in animated}
    turns = []
    cameras = set()
    last = None
    for f in range(scene.frame_start, scene.frame_end + 1):
        scene.frame_set(f)
        cam = scene.camera.matrix_world
        cameras.add(signature(cam))
        rotation = cam.to_quaternion()
        if last is not None:
            turns.append(last.rotation_difference(rotation).angle)
        last = rotation
        for o in animated:
            poses[o.name].add(signature(o.matrix_basis))
        for r in rigs:
            for b in r.pose.bones:
                bones[r.name][b.name].add(signature(b.matrix_basis))
    assert len(cameras) > 2 and max(turns) < 0.3, shot
    moving = {k: len(v) for k, v in poses.items() if len(v) > 2}
    assert all(any(k.split(".")[0] == n for k in moving) for n in names), (
        shot,
        moving,
        names,
    )
    joints = {
        r: {k: len(v) for k, v in group.items() if len(v) > 2}
        for r, group in bones.items()
    }
    for group in joints.values():
        assert group, (shot, joints)
        if shot != "panel":
            assert group["Thigh.L"] > 10 and group["Shin.R"] > 10
    return {
        "camera_poses": len(cameras),
        "max_turn_radians": round(max(turns), 5),
        "animated_objects": moving,
        "animated_joints": joints,
        "frames": scene.frame_end - scene.frame_start + 1,
    }


report = {k: inspect(k, v) for k, v in subjects.items()}
(folder / "motion.json").write_text(json.dumps(report, indent=2))
