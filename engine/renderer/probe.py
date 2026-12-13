import bpy

for engine in ("CYCLES", "BLENDER_EEVEE_NEXT", "BLENDER_WORKBENCH"):
    try:
        bpy.context.scene.render.engine = engine
    except (TypeError, ValueError):
        continue
    print("ENGINE " + engine)
prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.refresh_devices()
for d in prefs.devices:
    if d.type != "CPU":
        print("DEVICE " + d.type + " " + d.name)
