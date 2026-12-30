"""Blender-side inspection of an exported DXB chat take, independent of pixels.

Run with the scene loaded, passing a JSON report destination after --.
"""

import itertools
import json
import sys
from collections import Counter
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector


def inspect():
    scene = bpy.context.scene
    folder = Path(bpy.data.filepath).parent
    manifest = json.loads((folder / "manifest.json").read_text())
    assert scene["world_digest"] == manifest["plan"]["digest"]
    assert scene.render.engine == "CYCLES"
    assert scene.frame_end - scene.frame_start + 1 == manifest["requested"]
    assert scene.render.fps == manifest["plan"]["fps"]
    assert scene.render.resolution_percentage == 100
    assert [scene.render.resolution_x, scene.render.resolution_y] == manifest[
        "compiled"
    ]["size"]
    assert not any(
        i.source == "FILE" and i.filepath and not i.packed_file for i in bpy.data.images
    )
    types = json.loads(
        (
            Path(__file__).resolve().parents[1] / "templates/fleets/omdb_fleet.json"
        ).read_text()
    )["types"]
    planes = [o for o in scene.objects if "fleet_family" in o and not o.hide_render]
    vehicles = [
        o
        for o in scene.objects
        if o.animation_data
        and not o.hide_render
        and o.name.startswith(
            (
                "Apron service",
                "Apron patrol",
                "Apron transfer bus",
                "Service road",
                "Baggage convoy",
                "High lift service",
                "Catering lift",
            )
        )
    ]
    counts = Counter(o["fleet_airline"] for o in planes)
    assert counts["EK"] >= 2 and counts["FZ"] >= 2
    samples = []
    origins = {}
    movements = {}
    for i in range(5):
        frame = round(scene.frame_start + (scene.frame_end - scene.frame_start) * i / 4)
        scene.frame_set(frame)
        eye = scene.camera

        def inside(p, eye=eye):
            x, y, z = world_to_camera_view(scene, eye, p)
            return z > 0 and 0 < x < 1 and 0 < y < 1

        visible = Counter()
        for plane in planes:
            centre = plane.matrix_world @ Vector(
                (-types[plane["fleet_family"]]["length"] * 0.5, 0, 4)
            )
            if inside(centre):
                visible[plane["fleet_airline"]] += 1
        for obj in vehicles:
            point = obj.matrix_world.translation.copy()
            start = origins.setdefault(obj.name, point)
            if inside(point) and (point - start).length > 0.1:
                movements[obj.name] = round((point - start).length, 3)
        samples.append(
            {
                "frame": frame,
                "camera_m": list(eye.matrix_world.translation),
                "projected_aircraft_centres": visible,
            }
        )
    assert all(
        a["camera_m"][2] > b["camera_m"][2] for a, b in itertools.pairwise(samples)
    )
    assert movements, "No displaced service vehicle in camera frustum"
    return {
        "blender": bpy.app.version_string,
        "engine": scene.render.engine,
        "device": scene.cycles.device,
        "world_sha256": scene["world_digest"],
        "fleet": counts,
        "samples": samples,
        "vehicle_displacement_m": movements,
        "note": "Projection tests use object centres and do not measure visibility through occlusion or legibility.",
    }


if __name__ == "__main__":
    Path(sys.argv[sys.argv.index("--") + 1]).write_text(json.dumps(inspect(), indent=2))
