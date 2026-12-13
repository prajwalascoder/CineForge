"""Bind-space FK transfer from one licensed action, with trajectory extraction."""

import itertools
import math
import re
from pathlib import Path

import bpy
from imports import read
from kit import key, scene, smooth

CORE = {"Pelvis", "Spine", "Head"} | {
    stem + tag
    for stem in ("Thigh", "Shin", "Foot", "Arm", "Forearm", "Hand")
    for tag in (".L", ".R")
}


def canonical(name):
    n = re.sub("[^a-z0-9]", "", name.lower().split(":")[-1]).removeprefix("mixamorig")
    aliases = {
        "hips": "Pelvis",
        "pelvis": "Pelvis",
        "spine": "Spine",
        "head": "Head",
        "neck": "Neck",
    }
    for word, tag in (("left", ".L"), ("right", ".R")):
        for src, dst in [
            ("upleg", "Thigh"),
            ("leg", "Shin"),
            ("foot", "Foot"),
            ("arm", "Arm"),
            ("forearm", "Forearm"),
            ("hand", "Hand"),
            ("shoulder", "Shoulder"),
            ("toebase", "Toe"),
        ]:
            aliases[word + src] = dst + tag
            aliases[(dst + tag[1]).lower()] = dst + tag
    return aliases.get(n)


def validate_matrix(mat):
    det = mat.to_3x3().determinant()
    if not all(math.isfinite(x) for row in mat for x in row) or det < 1e-12:
        raise ValueError("Mirrored, singular or non-finite skeleton transform")
    scale = mat.to_scale()
    if max(scale) > min(scale) * 1.01:
        raise ValueError("Apply nonuniform rig scale before transfer")


def mapping(src, dst, manual, strict):
    mapped = {}
    validate_matrix(src.matrix_world)
    for name, target in manual.items():
        if (
            name not in src.pose.bones
            or target not in dst.pose.bones
            or target.startswith("IK.")
        ):
            raise ValueError(f"Unknown mapping {name} to {target}")
    for b in src.pose.bones:
        target = manual.get(b.name, canonical(b.name))
        if not target or target not in dst.pose.bones:
            continue
        if target in mapped or b.bone.length < 1e-6:
            raise ValueError(f"Ambiguous or zero-length bone for {target}")
        validate_matrix(b.bone.matrix_local)
        mapped[target] = b
    missing = CORE - mapped.keys()
    if strict and missing:
        raise ValueError("Missing humanoid bones: " + ", ".join(sorted(missing)))
    if "Pelvis" not in mapped or len(mapped) < 2:
        raise ValueError("Need Hips/Pelvis and at least one mapped joint")
    if strict:
        for side in (".L", ".R"):
            for chain in (("Arm", "Forearm", "Hand"), ("Thigh", "Shin", "Foot")):
                for first, second in itertools.pairwise(chain):
                    if (
                        mapped[first + side]
                        not in mapped[second + side].parent_recursive
                    ):
                        raise ValueError(f"Invalid parent chain for {second + side}")
            vec = (
                mapped["Foot" + side].bone.head_local
                - mapped["Thigh" + side].bone.head_local
            )
            if (src.matrix_world.to_3x3() @ vec).normalized().z > -0.48:
                raise ValueError("Check up axis and leg orientation")
        rise = mapped["Head"].bone.head_local - mapped["Pelvis"].bone.head_local
        if (src.matrix_world.to_3x3() @ rise).normalized().z < 0.48:
            raise ValueError("Check spine orientation")
    return mapped


def bake(rig, root, clip, length, options=None):
    path, axis = clip
    before = set(bpy.data.actions)
    fps = scene.render.fps
    opts = options or {}
    loaded = read(path, axis, scale_time=bool(options))
    sources = [o for o in loaded if o.type == "ARMATURE"]
    if len(sources) != 1:
        raise ValueError("A motion requires exactly one source skeleton")
    src = sources[0]
    actions = set(bpy.data.actions) - before
    anim = src.animation_data_create()
    if opts.get("action"):
        named = [a for a in actions if a.name == opts["action"]]
        if len(named) != 1:
            raise ValueError("Named action missing from motion asset")
        anim.action = named[0]
    if not anim.action and len(actions) == 1:
        anim.action = next(iter(actions))
    if not anim.action or anim.action not in actions:
        raise ValueError("Choose a skeletal action from this asset")
    anim.use_nla = False
    action = anim.action
    strict = bool(options or rig.get("skeleton") or Path(path).suffix.lower() != ".bvh")
    mapped = mapping(src, rig, opts.get("mapping", {}), strict)
    rate = scene.render.fps / scene.render.fps_base
    first, last = action.frame_range
    start = first + opts.get("start", 0) * rate
    end = last if opts.get("stop") is None else first + opts["stop"] * rate
    if end > last + 0.01 or end <= start:
        raise ValueError("Trim must be within the action")
    scene.render.fps = fps
    hips = mapped["Pelvis"]
    up = src.matrix_world.to_quaternion()
    factor = 0.43 / (
        mapped.get("Thigh.L", hips).bone.length * src.matrix_world.to_scale().z
    )
    rest = root.location.copy()
    heading = root.rotation_euler.to_matrix()
    bases = {}
    for name, b in mapped.items():
        dst = rig.pose.bones[name]
        bases[name] = (
            dst.bone.matrix_local.to_quaternion().inverted()
            @ up
            @ b.bone.matrix_local.to_quaternion()
        )

    def sample(t):
        scene.frame_set(math.floor(t), subframe=t - math.floor(t))
        validate_matrix(src.matrix_world)
        pose = {}
        for name, b in mapped.items():
            validate_matrix(b.matrix_basis)
            pose[name] = (
                bases[name] @ b.matrix_basis.to_quaternion() @ bases[name].inverted()
            )
        p = src.matrix_world @ hips.head
        return p, pose

    origin, initial = sample(start)
    stop, final = sample(end)
    span = end - start
    prev = {}
    looping = opts.get("loop")
    blend = min(span * 0.45, rate * opts.get("blend", 0.18))
    rig["motion_source"] = action.name
    rig["motion_joints"] = len(mapped)
    rig["motion_category"] = opts.get("category", "performance")
    # Align the last pose with the first over a bounded overlap. Keep travel
    # per cycle, including the end-to-start root displacement.
    for f in range(length):
        clock = (
            f * rate * opts["speed"] / fps if options else span * f / max(1, length - 1)
        )
        loops, u = divmod(clock, span) if looping else (0, min(clock, span))
        pos, pose = sample(start + u)
        move = pos - origin + (stop - origin) * loops
        if opts.get("in_place"):
            move.x = move.y = 0
        root.location = rest + (heading @ move) * (factor * root.scale.x)
        key(root, f, "location")
        for name, q in pose.items():
            if looping and blend and u > span - blend:
                delta = initial[name] @ final[name].inverted()
                q = q.slerp(delta @ q, smooth((u - span + blend) / blend))
            if name in prev and prev[name].dot(q) < 0:
                q.negate()
            prev[name] = q.copy()
            dst = rig.pose.bones[name]
            dst.rotation_quaternion = q
            key(dst, f, "rotation_quaternion")
    for ob in loaded:
        bpy.data.objects.remove(ob, do_unlink=True)
    scene.frame_set(0)
