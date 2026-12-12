import bpy

prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.refresh_devices()
for d in prefs.devices:
    if d.type != "CPU":
        print("DEVICE " + d.type + " " + d.name)
