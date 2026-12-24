"""Blender-side geometry audit. Run after exporting the portable scene."""

import json
import sys
from collections import Counter
from pathlib import Path
from math import degrees
import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

scene = bpy.context.scene
cam = scene.camera
fleet = [o for o in scene.objects if "fleet_family" in o]
assert len(fleet) == 25
assert [p["fleet_registration"] for p in fleet if p["fleet_registration"]] == ["A6-FKF"]
target = Path(sys.argv[-1])
plan = json.loads((target.parent / "fleet.json").read_text())
spec = plan["config"]
tracks = {p["stand"]: p["track"] for p in plan["placements"] if "track" in p}
taxi = {o["fleet_position"]: o for o in fleet if o["fleet_position"] in tracks}
assert len(taxi) == len(tracks) == 2
r = scene.render
c = scene.cycles
settings = dict(
    blender=bpy.app.version_string,
    size=[r.resolution_x, r.resolution_y],
    scale=r.resolution_percentage,
    engine=r.engine,
    device=c.device,
    frames=[scene.frame_start, scene.frame_end],
    fps=r.fps / r.fps_base,
    shutter=r.motion_blur_shutter,
    blur=r.use_motion_blur,
    sensor_mm=cam.data.sensor_width,
    lens_mm=cam.data.lens,
    shift_y=cam.data.shift_y,
    max_samples=c.samples,
    min_samples=c.adaptive_min_samples,
    adaptive=c.use_adaptive_sampling,
    threshold=c.adaptive_threshold,
    denoiser=c.denoiser,
    passes=c.denoising_input_passes,
    prefilter=c.denoising_prefilter,
    bounce_limit=c.max_bounces,
    diffuse=c.diffuse_bounces,
    glossy=c.glossy_bounces,
    colour=scene.view_settings.view_transform,
    exposure=scene.view_settings.exposure,
    maps=[i.name for i in bpy.data.images if i.packed_file],
)

audit = {}
for obj in fleet:
    typ = obj["fleet_family"]
    if typ in audit:
        continue
    source = (
        obj.instance_collection.objects
        if obj.instance_collection
        else obj.children_recursive
    )
    engines = sum(o.name.startswith(("LEAP nacelle", "Nacelle")) for o in source)
    tyres = sum(o.name.startswith(("Radial tread", "Tyre")) for o in source)
    audit[typ] = dict(engines=engines, tyres=tyres)
    assert engines == spec["types"][typ]["engines"], audit
    assert tyres == spec["types"][typ]["wheels"], audit
    if typ == "A380-800":
        assert any(o.name.startswith("Two-deck shell") for o in source)
assert len(audit) == 6
assert all(
    i.packed_file or i.source != "FILE" or not i.filepath for i in bpy.data.images
)
positions = []
shots = {}
for f in range(240):
    scene.frame_set(f)
    for ref, obj in taxi.items():
        x, y, yaw = tracks[ref][f]
        assert (obj.matrix_world.translation - Vector((x, y, -0.05))).length < 0.001
        assert abs(obj.rotation_euler.z - yaw) < 1e-5
    eye = cam.matrix_world.translation.copy()
    positions.append(eye)
    if f not in (0, 60, 120, 180, 239):
        continue

    def projection(p):
        x, y, z = world_to_camera_view(scene, cam, Vector(p))
        return (round(x, 5), round(1 - y, 5), z)

    horizon = projection((-3601, -9468, eye.z))[1]
    pitch = 90 - degrees(cam.rotation_euler.x)
    assert 0.10 < horizon < 0.20 and 34.99 < pitch < 50.01
    inside = []
    for o in fleet:
        centre = o.matrix_world @ Vector(
            (-spec["types"][o["fleet_family"]]["length"] * 0.5, 0, 4)
        )
        x, y, z = projection(centre)
        if z > 0 and 0 < x < 1 and 0 < y < 1:
            inside.append(o["fleet_position"])
    shots[f] = dict(
        eye_m=list(eye),
        pitch_deg=pitch,
        horizon_y=horizon,
        gate=projection((0, 0, 0))[:2],
        spire=projection((-3601, -9468, 828))[:2],
        projected_centres=inside,
    )
    assert "F8" in inside
vel = [(b - a) * 24 for a, b in zip(positions, positions[1:])]
assert all(0.1 < v.length < 45 and v.z < 0.01 for v in vel)
target.write_text(
    json.dumps(
        dict(
            settings=settings,
            taxi_positions_checked=len(taxi) * len(positions),
            families=audit,
            cameras=shots,
            airlines=Counter(p["fleet_airline"] for p in fleet),
            speed_mps=[min(v.length for v in vel), max(v.length for v in vel)],
            objects=len(scene.objects),
            mesh_faces=sum(len(m.polygons) for m in bpy.data.meshes),
        ),
        indent=2,
    )
)
