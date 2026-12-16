"""Bind-space FK transfer from one licensed action, with trajectory extraction."""

import math
from pathlib import Path

import bpy
from imports import read, skeletal_action
from kit import key, scene, smooth
from mathutils import Quaternion
from skeleton import assignments, problems


def validate_matrix(mat):
    det = mat.to_3x3().determinant()
    if not all(math.isfinite(x) for row in mat for x in row) or det < 1e-12:
        raise ValueError("Mirrored, singular or non-finite skeleton transform")
    scale = mat.to_scale()
    if max(scale) > min(scale) * 1.01:
        raise ValueError("Apply nonuniform rig scale before transfer")


def humanoid(arm, manual=None, strict=True, basis=None):
    hierarchy = {b.name: b.parent.name if b.parent else "" for b in arm.data.bones}
    roles = assignments(hierarchy, manual)
    basis = arm.matrix_world if basis is None else basis
    validate_matrix(basis)
    issues = problems(hierarchy, roles)
    if issues and strict:
        raise ValueError("; ".join(issues))
    result = {}
    for role, names in roles.items():
        bone = arm.pose.bones[names[0]]
        if len(names) != 1 or bone.bone.length < 1e-6:
            raise ValueError(f"Ambiguous or zero-length bone for {role}")
        validate_matrix(bone.bone.matrix_local)
        result[role] = bone
    if "Pelvis" not in result or len(result) < 2:
        raise ValueError("Need Hips/Pelvis and at least one mapped joint")
    if strict:
        for side in (".L", ".R"):
            vec = (
                result["Foot" + side].bone.head_local
                - result["Thigh" + side].bone.head_local
            )
            if (basis.to_3x3() @ vec).normalized().z > -0.48:
                raise ValueError("Check up axis and leg orientation")
        rise = result["Head"].bone.head_local - result["Pelvis"].bone.head_local
        if (basis.to_3x3() @ rise).normalized().z < 0.48:
            raise ValueError("Check spine orientation")
    return result


def proportions(roles, matrix):
    """Rest leg length and heading, including intermediate twist segments."""

    def point(name):
        return matrix @ roles[name].bone.head_local

    sideways = point("Thigh.L") - point("Thigh.R")
    leg = (point("Thigh.L") - point("Shin.L")).length + (
        point("Shin.L") - point("Foot.L")
    ).length
    if sideways.xy.length < 1e-6 or leg < 1e-6:
        raise ValueError("Degenerate hip spacing or leg length")
    return leg, math.atan2(sideways.y, sideways.x)


def bake(rig, root, clip, length, options=None, *, capture=None):
    path, axis = clip
    before = set(bpy.data.actions)
    fps = scene.render.fps / scene.render.fps_base
    bpy.context.view_layer.update()
    bind = root.matrix_world.inverted() @ rig.matrix_world
    targets = humanoid(rig, basis=bind)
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
        if not named:
            # Blender suffixes duplicate action names when reusing an asset.
            named = [
                a
                for a in actions
                if a.name.rpartition(".")[0] == opts["action"]
                and a.name.rpartition(".")[2].isdigit()
            ]
        if len(named) != 1:
            raise ValueError("Named action missing from motion asset")
        anim.action = named[0]
    if not anim.action and len(actions) == 1:
        anim.action = next(iter(actions))
    if not anim.action or anim.action not in actions:
        raise ValueError("Choose a skeletal action from this asset")
    anim.use_nla = False
    action = anim.action
    if not skeletal_action(action, src):
        raise ValueError("Select an action containing skeletal keyframes")
    strict = bool(options or rig.get("skeleton") or Path(path).suffix.lower() != ".bvh")
    destinations = {b.name: role for role, b in targets.items()}
    manual = {}
    for name, target in opts.get("mapping", {}).items():
        role = destinations.get(target, target)
        if role not in targets:
            raise ValueError(f"Unknown mapping {name} to {target}")
        manual[name] = role
    source = humanoid(src, manual, strict)
    mapped = {k: b for k, b in source.items() if k in targets}
    if len(mapped) < 2:
        raise ValueError("Insufficient shared joints")
    rate = scene.render.fps / scene.render.fps_base
    first, last = action.frame_range
    start = first + opts.get("start", 0) * rate
    end = last if opts.get("stop") is None else first + opts["stop"] * rate
    if end > last + 0.01 or end <= start:
        raise ValueError("Trim must be within the action")
    hips = mapped["Pelvis"]
    if strict:
        target_length, target_heading = proportions(targets, bind)
        source_length, source_heading = proportions(mapped, src.matrix_world)
        factor = target_length / source_length
        align = Quaternion((0, 0, 1), target_heading - source_heading)
    else:
        # Keep the original partial, two-joint BVH preview convention.
        factor = 0.43 / (
            mapped.get("Thigh.L", hips).bone.length * src.matrix_world.to_scale().z
        )
        align = Quaternion()
    rest = root.location.copy()
    heading = root.rotation_euler.to_matrix()
    # Snapshot authored stage tracks before adding clip travel to them.
    placements = []
    if capture is None and root.animation_data and root.animation_data.action:
        for frame in range(length):
            scene.frame_set(frame)
            placements.append((root.location.copy(), root.rotation_euler.to_matrix()))
    inverse_bind = {
        name: bone.bone.matrix_local.to_quaternion().inverted()
        for name, bone in mapped.items()
    }
    target_basis = {
        name: (bind @ targets[name].bone.matrix_local).to_quaternion().inverted()
        @ align
        for name in mapped
    }
    by_name = {b.name: name for name, b in mapped.items()}
    parent = {
        name: next(
            (by_name[p.name] for p in b.parent_recursive if p.name in by_name), None
        )
        for name, b in mapped.items()
    }
    reference = src.matrix_world.to_quaternion().inverted()
    # T, A and relaxed binds have different joint directions. Match the
    # segment between joint centres, ignoring twist subdivisions and bone roll.
    correction = {name: Quaternion() for name in mapped}
    if strict:
        for side in (".L", ".R"):
            for first_joint, next_joint in (
                ("Thigh", "Shin"),
                ("Shin", "Foot"),
                ("Arm", "Forearm"),
                ("Forearm", "Hand"),
            ):
                a, b = first_joint + side, next_joint + side
                source_dir = src.matrix_world.to_3x3() @ (
                    mapped[b].bone.head_local - mapped[a].bone.head_local
                )
                target_dir = align.inverted() @ (
                    bind.to_3x3()
                    @ (targets[b].bone.head_local - targets[a].bone.head_local)
                )
                if min(source_dir.length, target_dir.length) < 1e-6:
                    raise ValueError("Coincident joint centres for " + a)
                correction[a] = target_dir.rotation_difference(source_dir)
            correction["Hand" + side] = correction["Forearm" + side]

    def sample(t):
        scene.frame_set(math.floor(t), subframe=t - math.floor(t))
        validate_matrix(src.matrix_world)
        world = src.matrix_world.to_quaternion()
        # Compare the evaluated pose to the bind pose in world space. Relative
        # deltas also carry unmapped spine, twist and root motion across rigs.
        deltas = {}
        for name, b in mapped.items():
            validate_matrix(b.matrix)
            deltas[name] = (
                world
                @ b.matrix.to_quaternion()
                @ inverse_bind[name]
                @ reference
                @ correction[name]
            )
        pose = {}
        for name, delta in deltas.items():
            if parent[name]:
                delta = deltas[parent[name]].inverted() @ delta
            basis = target_basis[name]
            pose[name] = basis @ delta @ basis.inverted()
        return align @ (src.matrix_world @ hips.head), pose

    origin, initial = sample(start)
    stop, final = sample(end)
    span = end - start
    prev = {}
    looping = opts.get("loop")
    blend = min(span * 0.45, rate * opts.get("blend", 0.18))
    if (
        capture is not None
        and not looping
        and (length - 1) * opts.get("speed", 1) / fps > span / rate + 0.0001
    ):
        raise ValueError(
            "The motion clip cannot cover its full transition. Extend it or enable looping."
        )
    rig["motion_scale"] = factor
    rig["motion_source"] = action.name
    rig["motion_joints"] = len(mapped)
    rig["motion_category"] = opts.get("category", "performance")
    # Align the last pose with the first over a bounded overlap. Keep travel
    # per cycle, including the end-to-start root displacement.
    for f in range(length):
        clock = (
            f * rate * opts.get("speed", 1.0) / fps
            if options
            else span * f / max(1, length - 1)
        )
        loops, u = divmod(clock, span) if looping else (0, min(clock, span))
        pos, pose = sample(start + u)
        move = pos - origin + (stop - origin) * loops
        if looping and opts.get("category") == "locomotion":
            # Keep flat-ground loops from accumulating a different hip height.
            move.z = pos.z - origin.z - (stop.z - origin.z) * smooth(u / span)
        if opts.get("in_place"):
            move.x = move.y = 0
        if placements:
            rest, heading = placements[f]
        if capture is not None:
            capture.travel.append(move * factor)
        else:
            root.location = rest + (heading @ move) * (factor * root.scale.x)
            key(root, f, "location")
        for name, q in pose.items():
            if (
                capture is not None
                and capture.window.upper
                and name.startswith(("Pelvis", "Thigh.", "Shin.", "Foot.", "Toe."))
            ):
                continue
            if looping and blend and u > span - blend:
                delta = initial[name] @ final[name].inverted()
                q = q.slerp(delta @ q, smooth((u - span + blend) / blend))
            if name in prev and prev[name].dot(q) < 0:
                q.negate()
            prev[name] = q.copy()
            dst = targets[name]
            dst.rotation_mode = "QUATERNION"
            dst.rotation_quaternion = q
            key(dst, f, "rotation_quaternion")
    for ob in loaded:
        bpy.data.objects.remove(ob, do_unlink=True)
    scene.frame_set(0)
    if capture is None and opts.get("category") == "locomotion":
        from contact_lock import plant

        plant(rig, root, targets, length, fps)
