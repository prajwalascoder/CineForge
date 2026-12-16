"""Blender-side skin evidence. Geometry checks never imply artistic approval."""

import math

import numpy as np


def components(mesh):
    """Count edge-connected islands without allocating a Python graph per vertex."""
    n = len(mesh.vertices)
    edges = np.empty((len(mesh.edges), 2), dtype=np.int32)
    mesh.edges.foreach_get("vertices", edges.ravel())
    roots = np.arange(n, dtype=np.int32)
    for _ in range(32):
        a, b = roots[edges[:, 0]], roots[edges[:, 1]]
        different = a != b
        if not different.any():
            return len(np.unique(roots))
        a, b = a[different], b[different]
        np.minimum.at(roots, np.maximum(a, b), np.minimum(a, b))
        roots = roots[roots]
    raise ValueError("Cannot verify skin connectivity within the inspection budget.")


def skin_report(objects):
    armatures = [o for o in objects if o.type == "ARMATURE"]
    if not armatures:
        return {}, [], []
    meshes = [o for o in objects if o.type == "MESH" and o.data.vertices]
    deformers = {
        arm: {b.name for b in arm.data.bones if b.use_deform} for arm in armatures
    }
    keys = set()
    weighted = set()
    issues = []
    audit = {
        "skinned_meshes": 0,
        "vertices": 0,
        "unweighted": 0,
        "unnormalized": 0,
        "max_influences": 0,
        "unbound_meshes": 0,
        "split_components": 0,
        "deform_bones": sum(map(len, deformers.values())),
        "animated_keys": 0,
        "rigid_vertices": 0,
        "bone_attachments": 0,
    }
    if sum(len(o.data.vertices) for o in meshes) > 3_000_000:
        raise ValueError("Character exceeds the skin inspection budget.")
    for o in meshes:
        shape = o.data.shape_keys
        if shape:
            keys.update(k.name for k in shape.key_blocks if k != shape.reference_key)
            if shape.animation_data and shape.animation_data.action:
                audit["animated_keys"] += len(shape.animation_data.action.fcurves)
        bindings = [m for m in o.modifiers if m.type == "ARMATURE" and m.show_render]
        if not bindings:
            mount = o
            while mount.parent and mount.parent_type == "OBJECT":
                mount = mount.parent
            if (
                mount.parent_type == "BONE"
                and mount.parent in deformers
                and mount.parent_bone in mount.parent.pose.bones
            ):
                audit["bone_attachments"] += 1
            else:
                audit["unbound_meshes"] += 1
            continue
        if len(bindings) != 1 or bindings[0].object not in deformers:
            issues.append(f"{o.name} has an ambiguous or missing armature")
            continue
        binding = bindings[0]
        if not binding.use_vertex_groups or binding.vertex_group:
            issues.append(f"{o.name} requires an unrestricted vertex-group skin")
            continue
        arm = binding.object
        groups = {g.index: g.name for g in o.vertex_groups if g.name in deformers[arm]}
        audit["skinned_meshes"] += 1
        audit["vertices"] += len(o.data.vertices)
        audit["split_components"] += components(o.data) - 1
        for vertex in o.data.vertices:
            count = 0
            total = 0.0
            for influence in vertex.groups:
                if influence.group not in groups or influence.weight <= 1e-6:
                    continue
                if not math.isfinite(influence.weight) or influence.weight > 1.0001:
                    raise ValueError("Invalid skin weights.")
                count += 1
                total += influence.weight
                weighted.add((arm.name, groups[influence.group]))
            if not count:
                audit["unweighted"] += 1
            elif abs(total - 1) > 0.02:
                audit["unnormalized"] += 1
            if count == 1:
                audit["rigid_vertices"] += 1
            audit["max_influences"] = max(audit["max_influences"], count)
    audit["unused_rig"] = audit["deform_bones"] - len(weighted)
    if not meshes:
        audit["status"] = "clip"
        return audit, [], []
    if not audit["skinned_meshes"]:
        issues.append("No armature-bound vertex skin")
    if audit["unweighted"]:
        issues.append(f"{audit['unweighted']} vertices have no deform weights")
    if audit["unnormalized"]:
        issues.append(f"{audit['unnormalized']} vertices have weights outside 1 ± 0.02")
    if audit["vertices"] and audit["rigid_vertices"] == audit["vertices"]:
        issues.append("Rigid-only weights lack blended joint deformation")
    if audit["unbound_meshes"]:
        issues.append(
            f"{audit['unbound_meshes']} meshes have no skin or bone attachment"
        )
    audit["status"] = (
        "failed"
        if issues
        else "review"
        if audit["split_components"] or audit["max_influences"] > 8
        else "pass"
    )
    return audit, sorted(keys), issues
