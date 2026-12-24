"""Run via Blender -b with the generated Shot 01 loaded."""

import json
import sys
import math
from pathlib import Path
import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

scene = bpy.context.scene
camera = scene.camera
points = {
    "12L": (-1408.165, 898.707),
    "30R": (2936.913, 903.802),
    "12R": (203.375, 517.288),
    "30L": (4638.309, 523.574),
    "C": (40, -44),
    "B": (952, -41),
    "A": (2166, 21),
    "D": (-1108, -93),
    "T1": (160, -418),
    "T2": (-464, 1387),
    "T3": (965, -388),
}
approach = camera.name.startswith("01 • Concourse C")
if approach:
    points = {
        "C15": (0, 0),
        "F8": (6.605, 25.115),
        "C": (40, -44),
        "Downtown": (-3601, -9468),
    }
positions = []
result = {}
aircraft = [o for o in scene.objects if o.name.startswith("Taxi K")]
assert len(aircraft) == 2
for i in range(240):
    scene.frame_set(i)
    eye = camera.matrix_world.translation.copy()
    xyz = {}
    for k, (x, y) in points.items():
        u, v, d = world_to_camera_view(scene, camera, Vector((x, y, 0)))
        assert 0.01 < u < 0.99 and 0.01 < v < 0.99 and d > camera.data.clip_start, (
            i,
            k,
            u,
            v,
            d,
        )
        xyz[k] = [round(u, 5), round(1 - v, 5)]
    if approach:
        _, horizon, _ = world_to_camera_view(
            scene, camera, Vector((-3601, -9468, eye.z))
        )
        _, tip, _ = world_to_camera_view(scene, camera, Vector((-3601, -9468, 828)))
        assert 0.305 < 1 - horizon < 0.395 and 0.05 < 1 - tip < 0.30
        assert 0.40 < xyz["F8"][0] < 0.60 and 0.49 < xyz["F8"][1] < 0.68
        xyz["horizon_y"] = round(1 - horizon, 5)
        xyz["spire_top_y"] = round(1 - tip, 5)
    positions.append(eye)
    if i in (0, 120, 239):
        result[i] = dict(
            eye=list(eye),
            projection_top_left=xyz,
            pitch_down_deg=math.degrees(
                math.asin((camera.matrix_world.to_quaternion() @ Vector((0, 0, 1))).z)
            ),
            aircraft=[list(o.location) for o in aircraft],
        )
velocity = [(b - a) * 24 for a, b in zip(positions, positions[1:])]
acc = [(b - a).length * 24 for a, b in zip(velocity, velocity[1:])]
assert all(0 < v.length < 50 and v.z <= 0.01 for v in velocity)
assert max(acc) < 20
assert all(
    math.dist(a, b) > 60 for a, b in zip(result[0]["aircraft"], result[239]["aircraft"])
)
result["speed_mps"] = [min(v.length for v in velocity), max(v.length for v in velocity)]
result["max_acceleration_mps2"] = max(acc)
result["linked_aircraft"] = len(
    [o for o in scene.objects if o.type == "MESH" and "palette" in o.data.name]
)
result["service_runs"] = scene["service_runs"]
result["highway"] = len([o for o in scene.objects if o.name.startswith("Highway")])
if approach:
    jet = scene.objects["FlyDubai • illustrative Z"]
    poses = []
    for frame in [0, 239]:
        scene.frame_set(frame)
        poses.append(list(jet.location))
    result["taxi_travel_m"] = math.dist(*poses)
    assert 70 < result["taxi_travel_m"] < 74
    result["linked_approach_instances"] = sum(
        o.instance_type == "COLLECTION" and o.name.startswith("FlyDubai")
        for o in scene.objects
    )
    assert scene.objects.get("Pressure shell") and scene.objects.get("Flexible seal")
    assert not [
        i.name
        for i in bpy.data.images
        if i.source == "FILE" and not i.packed_file and i.filepath
    ]
result["objects"] = len(scene.objects)
result["unique_mesh_faces"] = sum(len(m.polygons) for m in bpy.data.meshes)
Path(sys.argv[-1]).write_text(json.dumps(result, indent=2))
