"""Bake Blender rigid-body results to the editable stage, including partial frame jobs."""

import bpy
from kit import box, key, navy, scene


def bake(objects, roots, length):
    def select(obj):
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj

    floor = box("Impact surface", (0, 0, -0.1), (24, 24, 0.2), navy)
    from kit import mat

    for i in range(-10, 11):
        for j in range(2):
            box(
                "Deck ruling",
                (i * 0.5 if j else 0, 0 if j else i * 0.5, 0.001),
                (0.012, 10, 0.002) if j else (10, 0.012, 0.002),
                mat("6593a6", glow=0.14),
            )
    select(floor)
    bpy.ops.rigidbody.object_add(type="PASSIVE")
    floor.rigid_body.collision_shape = "BOX"
    floor.rigid_body.restitution = 0.73
    active = []
    for item in objects:
        if not item.get("mass_kg"):
            continue
        root = roots[item["id"]]
        sphere = root.children[0]
        sphere.parent = None
        sphere.location = root.location
        sphere.scale = root.scale
        select(sphere)
        bpy.ops.rigidbody.object_add(type="ACTIVE")
        body = sphere.rigid_body
        body.collision_shape = "SPHERE"
        body.mass = item["mass_kg"]
        body.restitution = 0.81
        if contact := item.get("contact_material"):
            body.friction = contact["friction"]
            body.restitution = contact["restitution"]
            body.linear_damping = contact["linear_damping"]
            body.angular_damping = contact["angular_damping"]
        active.append((sphere, root, []))
    sim = scene.rigidbody_world
    # Use equal physical time steps at 12/24/30 fps. At 80 steps per
    # frame at 12 fps, Bullet suppressed the demonstration's rebound.
    sim.substeps_per_frame = max(1, round(480 / scene.render.fps))
    sim.point_cache.frame_start = 0
    sim.point_cache.frame_end = length
    for frame in range(length):
        scene.frame_set(frame)
        for sphere, _, samples in active:
            samples.append(sphere.matrix_world.copy())
    for sphere, root, samples in active:
        select(sphere)
        bpy.ops.rigidbody.object_remove()
        sphere.parent = root
        sphere.location = (0, 0, 0)
        sphere.scale = (1, 1, 1)
        for frame, matrix in enumerate(samples):
            root.location = matrix.translation
            root.rotation_euler = matrix.to_euler()
            key(root, frame, "location", "rotation_euler")
    scene.frame_set(0)
