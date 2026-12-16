"""Blender-only readback. Measure the baked take independently of the planner."""

import json
import math
import sys
from itertools import combinations
from pathlib import Path

import bpy
from mathutils import Vector


def summary(samples):
    if not samples:
        return None
    return {
        "samples": len(samples),
        "max": max(samples),
        "mean": sum(samples) / len(samples),
    }


def component_tracks(scene):
    """Collect keyed local channels, excluding rigs, camera cuts and lights."""
    for obj in scene.objects:
        if obj.type not in {"EMPTY", "MESH", "CURVE"}:
            continue
        for part in (obj, obj.data):
            if not part or not part.animation_data or not part.animation_data.action:
                continue
            for curve in part.animation_data.action.fcurves:
                key = curve.data_path
                if key not in {
                    "location",
                    "rotation_euler",
                    "rotation_quaternion",
                    "bevel_factor_start",
                    "bevel_factor_end",
                }:
                    continue
                yield obj.name, part, key, curve.array_index


def sample_components(tracks, results):
    # Read the values after frame_set, retaining pauses and stationary tracks.
    for name, part, key, axis in tracks:
        value = getattr(part, key)
        x = float(value if key.startswith("bevel_") else value[axis])
        record = results.setdefault(name, {}).setdefault(
            f"{key}[{axis}]",
            {
                "first": x,
                "last": x,
                "min": x,
                "max": x,
                "moving_steps": 0,
                "max_step": 0.0,
            },
        )
        delta = abs(x - record["last"])
        record["max_step"] = max(record["max_step"], delta)
        record["moving_steps"] += int(delta > 1e-6)
        record["last"] = x
        record["min"] = min(record["min"], x)
        record["max"] = max(record["max"], x)


def inspect():
    scene = bpy.context.scene
    rigs = [
        o
        for o in scene.objects
        if o.type == "ARMATURE" and o.parent and "Hand.R" in o.pose.bones
    ]
    spacing, contact, slip, depth, steps, turns, heads, camera = (
        [],
        [],
        [],
        [],
        [],
        [],
        [],
        [],
    )
    tracks = list(component_tracks(scene))
    components = {}
    peaks = {}
    last = {}
    frames = range(scene.frame_start, scene.frame_end + 1)
    for f in frames:
        scene.frame_set(f)
        sample_components(tracks, components)
        eye = scene.camera.matrix_world.translation.copy()
        if last.get("active_camera") == scene.camera.name:
            camera.append((eye - last[scene.camera.name]).length)
        last[scene.camera.name] = eye
        last["active_camera"] = scene.camera.name
        for left, right in combinations(rigs, 2):
            spacing.append(
                (
                    left.parent.matrix_world.translation
                    - right.parent.matrix_world.translation
                ).length
            )
        for rig in rigs:
            root = rig.parent
            p = root.matrix_world.translation.copy()
            if root in last:
                steps.append((p - last[root]).length)
            last[root] = p
            for name in ("Head", "Shin.L", "Shin.R", "Arm.R", "Forearm.R", "Hand.R"):
                bone = rig.pose.bones.get(name)
                if bone is None:
                    continue
                q = bone.matrix_basis.to_quaternion()
                k = (rig, name)
                if k in last:
                    angle = 2 * math.degrees(math.acos(min(1, abs(q.dot(last[k])))))
                    turns.append(angle)
                    if angle > peaks.get(name, {}).get("degrees", -1):
                        peaks[name] = {
                            "degrees": angle,
                            "frame": f,
                            "subject": root.name,
                        }
                    if name == "Head":
                        heads.append(angle)
                last[k] = q
            for name in ("Foot.L", "Foot.R"):
                if name not in rig.pose.bones:
                    continue
                bone = rig.pose.bones[name]
                # Atlas rest ankle height is 70 mm above the sole.
                sole = rig.matrix_world @ (
                    bone.matrix
                    @ bone.bone.matrix_local.inverted()
                    @ (bone.bone.head_local + Vector((0, 0, -0.07)))
                )
                depth.append(max(0, -sole.z))
                k = (rig, name)
                if k in last and max(abs(sole.z), abs(last[k].z)) <= 0.012:
                    slip.append((sole - last[k]).xy.length)
                last[k] = sole
            grip = next(
                (
                    o
                    for o in root.children_recursive
                    if o.name.split(".")[0] == "Grip"
                    and o.parent.name.startswith("Cabin baggage")
                ),
                None,
            )
            if grip is None and 0.38 <= f / len(frames) <= 0.59:
                loop = scene.objects.get("Loop.002")
                if loop and loop.parent and loop.parent.name.startswith("Checked bag"):
                    grip = loop
            if grip is not None:
                hand = rig.pose.bones["Hand.R"]
                palm = rig.matrix_world @ (
                    hand.matrix
                    @ hand.bone.matrix_local.inverted()
                    @ (hand.bone.head_local + Vector((0, 0, -0.106)))
                )
                contact.append((grip.matrix_world.translation - palm).length)
    return {
        "frames": len(frames),
        "rigs": len(rigs),
        "camera_step_m": summary(camera),
        "root_step_m": summary(steps),
        "hand_to_grip_m": summary(contact),
        "stance_step_m": summary(slip),
        "sole_penetration_m": summary(depth),
        "minimum_spacing_m": min(spacing, default=None),
        "joint_step_deg": summary(turns),
        "head_step_deg": summary(heads),
        "joint_peaks": peaks,
        "component_tracks": components,
    }


if __name__ == "__main__":
    dest = Path(sys.argv[sys.argv.index("--") + 1])
    dest.write_text(json.dumps(inspect(), indent=2, allow_nan=False), encoding="utf8")
