"""A real context and draw are needed to check headless EEVEE availability."""

import bpy

scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE_NEXT"
scene.render.resolution_percentage = 100
scene.render.resolution_x = scene.render.resolution_y = 16
scene.eevee.taa_render_samples = 1
if "FINISHED" in bpy.ops.render.render():
    print("EEVEE_DRAW_OK")
