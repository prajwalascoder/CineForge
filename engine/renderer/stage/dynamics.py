"""Bake Blender rigid-body results to the editable stage, including partial frame jobs."""

import bpy
from kit import box, key, navy, scene


def bake(objects, roots, length):
    def select(obj):
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj

    floor = box("Impact surface", (0, 0, -0.1), (24, 24, 0.2), navy)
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
        active.append((sphere, root, []))
    sim = scene.rigidbody_world
    sim.substeps_per_frame = 80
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
