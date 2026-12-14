"""Rank camera paths against evaluated scene geometry once per cut."""

import math

from kit import scene
from mathutils import Vector


def sight(deps, eye, goal, subject):
    ray = goal - eye
    start = eye.copy()
    for _ in range(10):
        ray = goal - start
        if ray.length < 0.025:
            return True, 1
        hit, p, _, _, obj, _ = scene.ray_cast(
            deps, start, ray.normalized(), distance=ray.length
        )
        if not hit:
            return True, 1
        if obj.visible_camera:
            root = obj
            while root.parent:
                root = root.parent
            return root == subject, (p - eye).length
        start = p + ray.normalized() * 0.014
    return False, 0


def choose(subject, offset, distance, camera, start, end, identity):
    import bpy

    mode = camera["preset"]
    near = mode in ("Close-up", "Detail", "Extreme close-up")
    role = (
        "actor"
        if identity not in ("aircraft", "turbine", "vehicle", "truck", "ship")
        else identity
    )
    span = {
        "actor": 1.8,
        "aircraft": 36,
        "turbine": 4,
        "vehicle": 4.5,
        "truck": 6,
        "ship": 12,
    }[role] * subject.scale.x
    target_size = {
        "Wide": 0.53,
        "Establishing": 0.36,
        "Medium": 0.93,
        "Tracking shot": 0.69,
        "Detail": 1.9,
        "Extreme close-up": 2.3,
        "Close-up": 1.36,
    }.get(mode, 0.66)
    focal = camera["focal_length_mm"]
    long_edge = camera.get("sensor_mm", 36)
    aspect = scene.render.resolution_x / scene.render.resolution_y
    width = long_edge * min(1, aspect)
    height = long_edge * min(1, 1 / aspect)
    sensor = height if role == "actor" else width
    radius = span * focal / sensor / target_size
    views = []
    for f in sorted({start + round((end - start - 1) * i / 4) for i in range(5)}):
        scene.frame_set(f)
        views.append((f, subject.matrix_world.translation.copy()))
    direction = (views[-1][1] - views[0][1]).normalized()
    lead = direction * min(span * 0.14, 0.13 * radius)
    best = None
    for angle in (-0.4, 0.3, -0.78, 0.74, 0, 1.22, -1.19):
        for scale in (0.97, 1.24):
            z = {"Aerial": 0.92, "Low angle": -0.145, "Crane": 0.47}.get(mode, 0.058)
            path = (
                Vector((math.sin(angle), -math.cos(angle), z)).normalized()
                * radius
                * scale
            )
            total = 0
            for f, root in views:
                scene.frame_set(f)
                deps = bpy.context.evaluated_depsgraph_get()
                center = (
                    root + Vector(offset) * subject.scale.x + Vector(camera["offset"])
                )
                eye = center + path
                if eye.z < 0.14:
                    break
                look = center + lead
                forward = (look - eye).normalized()
                right = forward.cross(Vector((0, 0, 1))).normalized()
                up = right.cross(forward)
                axis = Vector((0, 0, 1)) if role == "actor" else Vector((1, 0, 0))
                probes = [center + axis * span * u for u in (-0.35, 0, 0.38)]
                hits = [sight(deps, eye, p, subject) for p in probes]
                if min(h[1] for h in hits) < 0.09 or not hits[1][0]:
                    break
                visible = sum(h[0] for h in hits) / 3
                if visible < 0.65:
                    break
                # Projected size, top clearance, lead space, level horizon and background depth.
                size = (
                    span
                    * axis.cross(forward).length
                    * focal
                    / (sensor * (eye - center).length)
                )
                top = 0.5 - (probes[2] - eye).dot(up) * focal / (
                    height * (probes[2] - eye).dot(forward)
                )
                if not near and (top < 0.015 or size > 1.16):
                    break
                x = 0.5 + (center - eye).dot(right) * focal / (
                    width * (center - eye).dot(forward)
                )
                if not 0.13 < x < 0.87:
                    break
                third = min(abs(x - 0.333), abs(x - 0.667))
                bg = scene.ray_cast(
                    deps, center + forward * span, forward, distance=span * 4
                )
                separation = (
                    min(1, (bg[1] - center).length / (span * 4)) if bg[0] else 1
                )
                total += (
                    3 * visible
                    - abs(size - target_size)
                    - third
                    - 0.4 * abs(top - 0.13)
                    - 0.2 * abs(forward.z)
                    - 0.3 * abs(direction.dot(forward))
                    + 0.15 * separation
                )
            else:
                if best is None or total > best[0]:
                    best = total, path.copy()
    if best is None:
        raise ValueError("No clear camera path. Provide a manual camera position.")
    scene[f"camera_score_{start}"] = best[0] / len(views)
    return best[1], lead
