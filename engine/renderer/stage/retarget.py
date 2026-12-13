"""Transfer BVH rotation deltas into the Meridian bind frame, normalized to bone length."""

import re

import bpy
from imports import read
from kit import key, scene


def canonical(name):
    n = re.sub("[^a-z0-9]", "", name.lower()).removeprefix("mixamorig")
    aliases = {"hips": "Pelvis", "pelvis": "Pelvis", "head": "Head", "spine": "Spine"}
    for long, short in [("left", ".L"), ("right", ".R")]:
        for source, target in [
            ("upleg", "Thigh"),
            ("leg", "Shin"),
            ("foot", "Foot"),
            ("arm", "Arm"),
            ("forearm", "Forearm"),
            ("hand", "Hand"),
        ]:
            aliases[long + source] = target + short
            aliases[(target + short[1]).lower()] = target + short
    return aliases.get(n)


def bake(rig, root, clip, length):
    src = next(o for o in read(*clip) if o.type == "ARMATURE")
    mapped = {canonical(b.name): b for b in src.pose.bones if canonical(b.name)}
    if not mapped or "Pelvis" not in mapped:
        raise ValueError("BVH requires a Hips or Pelvis root")
    start, end = src.animation_data.action.frame_range
    hips = mapped["Pelvis"]
    factor = 0.43 / max(0.001, mapped.get("Thigh.L", hips).length)
    rest = root.location.copy()
    for f in range(length):
        t = start + (end - start) * f / max(1, length - 1)
        scene.frame_set(int(t), subframe=t - int(t))
        if not f:
            origin = hips.matrix.translation.copy()
        root.location = rest + (hips.matrix.translation - origin) * factor
        key(root, f, "location")
        for name, bone in mapped.items():
            dst = rig.pose.bones[name]
            change = (
                dst.bone.matrix_local.to_quaternion().inverted()
                @ bone.bone.matrix_local.to_quaternion()
            )
            dst.rotation_quaternion = (
                change @ bone.matrix_basis.to_quaternion() @ change.inverted()
            )
            key(dst, f, "rotation_quaternion")
    bpy.data.objects.remove(src, do_unlink=True)
