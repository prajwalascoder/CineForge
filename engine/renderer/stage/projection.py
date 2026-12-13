"""Camera projection for explicit, licensed 2.5D plates in world space."""

import bpy
from kit import mesh


def stage_planes(scene, planes):
    camera = scene.camera
    # Freeze world-space rays so subsequent camera translation gives parallax.
    frustum = camera.data.view_frame(scene=scene)
    for path, depth in planes:
        image = bpy.data.images.load(path)
        material = bpy.data.materials.new("2.5D • " + image.name)
        material.use_nodes = True
        tree = material.node_tree
        picture = tree.nodes.new("ShaderNodeTexImage")
        picture.image = image
        shader = tree.nodes.get("Principled BSDF")
        tree.links.new(picture.outputs["Color"], shader.inputs["Emission Color"])
        tree.links.new(picture.outputs["Alpha"], shader.inputs["Alpha"])
        shader.inputs["Emission Strength"].default_value = 1
        shader.inputs["Base Color"].default_value = (0, 0, 0, 1)
        shader.inputs["Specular IOR Level"].default_value = 0
        # Preserve source aspect and leave overscan for small camera moves.
        extent = max(abs(p.x) for p in frustum)
        aspect = image.size[0] / image.size[1]
        height = max(abs(p.y) for p in frustum)
        width = max(extent, height * aspect) * 1.13
        verts = [camera.matrix_world @ (v * (depth / -v.z * 1.13)) for v in frustum]
        obj = mesh(image.name, verts, [(0, 1, 2, 3)], material)
        obj.visible_shadow = False
        uv = obj.data.uv_layers.new(name="Camera projection")
        for loop in obj.data.loops:
            point = frustum[loop.vertex_index]
            uv.data[loop.index].uv = (
                0.5 + point.x * 1.13 / (2 * width),
                0.5 + point.y * 1.13 * aspect / (2 * width),
            )
