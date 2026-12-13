"""Sample Atlas foot contact and projected heads from a saved Blender scene."""

import json
from itertools import combinations
from math import dist

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

scene = bpy.context.scene
people = [o for o in scene.objects if o.type == "ARMATURE" and "Head" in o.pose.bones]
soles = [o for o in scene.objects if o.name.startswith("Oxford sole")]
if not people or len(soles) != 2 * len(people):
    raise ValueError("Expected a pair of Atlas shoes per person")
ground = []
drift = []
contacts = {}
clearance = []
visible = 0
samples = 0
for frame in range(scene.frame_end + 1):
    scene.frame_set(frame)
    graph = bpy.context.evaluated_depsgraph_get()
    for rig in people:
        p = world_to_camera_view(
            scene, scene.camera, rig.matrix_world @ rig.pose.bones["Head"].head
        )
        samples += 1
        visible += int(p.z > 0 and 0 <= p.x <= 1 and 0 <= p.y <= 1)
    for a, b in combinations(people, 2):
        clearance.append(dist(a.matrix_world.translation, b.matrix_world.translation))
    for sole in soles:
        obj = sole.evaluated_get(graph)
        points = [obj.matrix_world @ v.co for v in obj.data.vertices]
        height = min(v.z for v in points)
        ground.append(height)
        if height <= 0.0015:
            center = sum(points, Vector()) / len(points)
            start = contacts.setdefault(sole.name, center)
            drift.append(dist(center.xy, start.xy))
        else:
            contacts.pop(sole.name, None)

print(
    "FOOTING "
    + json.dumps(
        {
            "people": len(people),
            "heads_in_frame": visible,
            "head_samples": samples,
            "min_root_spacing_m": round(min(clearance), 3) if clearance else None,
            "max_penetration_mm": round(1000 * max(0, -min(ground)), 3),
            "max_contact_motion_mm": round(1000 * max(drift, default=0), 3),
            "contact_samples": len(drift),
        }
    )
)
