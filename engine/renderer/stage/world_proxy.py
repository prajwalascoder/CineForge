"""Headless readback of real scene triangles in world metres. No source writes."""

import gzip
import json
import re
import sys
from pathlib import Path

import bpy
import numpy as np

s = bpy.context.scene
s.frame_set(s.frame_start)
out = Path(sys.argv[-1])
if not s.camera:
    raise ValueError("A world needs an active camera")
missing = [
    i.name
    for i in bpy.data.images
    if i.source == "FILE" and not i.packed_file and i.filepath
]
if missing or bpy.data.libraries:
    raise ValueError(
        "Pack images and localize linked data before importing: " + str(missing[:8])
    )
aircraft = [o for o in s.objects if "fleet_family" in o]
dxb = (
    any(o.get("fleet_registration") == "A6-FKF" for o in aircraft)
    and len(aircraft) >= 18
)


def meta(o):
    return {
        "name": o.name,
        "position": list(o.matrix_world.translation),
        "yaw": o.rotation_euler.z,
        "family": o.get("fleet_family"),
        "airline": o.get("fleet_airline"),
        "stand": o.get("fleet_position"),
        "registration": o.get("fleet_registration"),
    }


planes = [meta(o) for o in aircraft]
groups = []
budget = 345000


def batch(o):
    global budget
    m = o.data
    if not m.polygons or budget <= 0:
        return
    verts = np.empty(len(m.vertices) * 3, "f")
    m.vertices.foreach_get("co", verts)
    matrix = np.array(o.matrix_world)
    xyz = verts.reshape(-1, 3) @ matrix[:3, :3].T + matrix[:3, 3]
    indices = np.empty(len(m.loop_triangles) * 3, "i")
    m.loop_triangles.foreach_get("vertices", indices)
    tri = xyz[indices.reshape(-1, 3)]
    if dxb:
        mask = (np.abs(tri[:, :, :2]) < [3200, 2400]).all(axis=2).any(axis=1)
        tri = tri[mask]
    if not len(tri):
        return
    color = "859097"
    if o.active_material:
        rgb = re.search(r"([0-9a-fA-F]{6})(?:\.\d+)?$", o.active_material.name)
        if rgb:
            color = rgb.group(1)
    pts = tri[:budget]
    budget -= len(pts)
    groups.append(
        {
            "name": o.name,
            "color": color,
            "points": np.rint(pts.flatten() * 10).astype(int).tolist(),
        }
    )


for o in sorted(s.objects, key=lambda o: o.name.startswith("Dubai")):
    if o.type != "MESH" or o.hide_render or o.parent:
        continue
    if dxb and not o.name.startswith(
        ("OMDB", "Barrel glazing", "Dubai", "Airside", "ATC", "Expansion joints")
    ):
        continue
    batch(o)
s.frame_set(s.frame_end)
for o, p in zip(aircraft, planes):
    p["end"] = list(o.matrix_world.translation)
s.frame_set(s.frame_start)
summary = {
    "kind": "dxb" if dxb else "custom",
    "aircraft": planes,
    "objects": len(s.objects),
    "camera": list(s.camera.matrix_world.translation),
    "start": s.frame_start,
    "end": s.frame_end,
    "rate": s.render.fps / s.render.fps_base,
    "triangles": 345000 - budget,
}
with gzip.open(out / "proxy.gz", "wt", compresslevel=3) as f:
    json.dump(groups, f, separators=(",", ":"))
(out / "scene.json").write_text(json.dumps(summary, allow_nan=False))
