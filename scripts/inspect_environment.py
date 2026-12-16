"""Inspect matched production studies in Blender and compare evaluated water geometry."""

import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

import bpy
import numpy as np


def samples(scene):
    water = scene.objects["Floodline"]
    for frame in (0, 6, 12, 23):
        scene.frame_set(frame)
        data = water.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
        points = np.empty(len(data.vertices) * 3, dtype="f")
        data.vertices.foreach_get("co", points)
        yield hashlib.sha256(points.tobytes()).hexdigest()


def mesh_checks(objects):
    """Audit generated surface data once per unique local mesh."""
    meshes = {o.data for o in objects if o.type == "MESH"}
    issues = []
    for mesh in sorted(meshes, key=lambda data: data.name):
        xyz = np.empty(len(mesh.vertices) * 3, dtype="f")
        mesh.vertices.foreach_get("co", xyz)
        area = np.empty(len(mesh.polygons), dtype="f")
        mesh.polygons.foreach_get("area", area)
        uv = mesh.uv_layers.active
        if not np.isfinite(xyz).all() or not np.isfinite(area).all():
            issues.append([mesh.name, "non-finite coordinates or area"])
        if (area <= 1e-12).any():
            issues.append([mesh.name, "zero-area faces", int((area <= 1e-12).sum())])
        if uv is None or not len(uv.data):
            issues.append([mesh.name, "missing UV layer"])
        if not mesh.materials:
            issues.append([mesh.name, "missing material"])
    return {"meshes": len(meshes), "issues": issues}


def tile_checks(tiles):
    """Check common edge samples after Blender evaluates all terrain modifiers."""
    graph = bpy.context.evaluated_depsgraph_get()
    heights = {}
    faces, shared, delta = 0, 0, 0
    for obj in tiles:
        data = obj.evaluated_get(graph).data
        faces += len(data.polygons)
        points = np.empty(len(data.vertices) * 3, dtype="f")
        data.vertices.foreach_get("co", points)
        coords = points.reshape((-1, 3))
        xy = coords[:, :2]
        edge = ((xy == xy.min(axis=0)) | (xy == xy.max(axis=0))).any(axis=1)
        for x, y, z in coords[edge]:
            key = (round(float(x), 3), round(float(y), 3))
            if key in heights:
                shared += 1
                delta = max(delta, abs(float(z) - heights[key]))
            heights[key] = float(z)
    return {"evaluated_faces": faces, "common_points": shared, "max_gap_m": delta}


def inspect(path):
    bpy.ops.wm.open_mainfile(
        filepath=str(path.resolve()), load_ui=False, use_scripts=False
    )
    s = bpy.context.scene
    foliage = [
        o
        for o in s.objects
        if o.name.split(".")[0] in ("Heath", "tuft", "arum", "broadleaf", "fern")
    ]
    faces = {
        o.name: len(o.data.polygons)
        for o in s.objects
        if o.name
        in (
            "Limestone passage",
            "Valley floor",
            "Karst escarpment",
            "Stalactite",
            "Stalagmite",
            "Floodline",
            "Broken calcite",
            "Flowstone",
            "Talus",
            "Dry shelf",
        )
    }
    tiles = [o for o in s.objects if o.name.startswith("Ridge ")]
    target = [o for o in s.objects if o.name.split(".")[0] in faces]
    maps = {}
    for m in bpy.data.materials:
        if m.name not in ("Escarpment", "Limestone", "Alluvium") or not m.use_nodes:
            continue
        for role in ("albedo", "height", "roughness"):
            key = "source_" + role
            if key not in m:
                continue
            img = bpy.data.images[m[key]]
            color = img.colorspace_settings.name
            if not img.packed_file or color != (
                "sRGB" if role == "albedo" else "Non-Color"
            ):
                raise ValueError(
                    f"Inspect packed image and colour space of {m.name} {role}"
                )
            maps[f"{m.name} {role}"] = {
                "space": color,
                "size": list(img.size),
                "packed": True,
            }
    return {
        "name": path.parent.name,
        "materials": len(bpy.data.materials),
        "file_images": len([im for im in bpy.data.images if im.source == "FILE"]),
        "objects": len(s.objects),
        "plants": dict(Counter(o.name.split(".")[0] for o in foliage)),
        "plant_meshes": len({o.data for o in foliage}),
        "tile_faces": sum(len(o.data.polygons) for o in tiles),
        "joined_tiles": tile_checks(tiles),
        "surface_audit": mesh_checks(target + tiles + foliage),
        "faces": faces,
        "maps": maps,
        "water_hashes": list(samples(s)),
        "lights": dict(Counter(o.data.type for o in s.objects if o.type == "LIGHT")),
        "animated_armatures": len(
            [o for o in s.objects if o.type == "ARMATURE" and o.animation_data]
        ),
        "lenses_mm": {o.name: o.data.lens for o in s.objects if o.type == "CAMERA"},
        "cycles_samples": s.cycles.samples,
        "diffuse_bounces": s.cycles.diffuse_bounces,
        "denoise": s.cycles.use_denoising,
        "view_transform": s.view_settings.view_transform,
        "exposure": s.view_settings.exposure,
    }


if __name__ == "__main__":
    previous, current, out = [Path(arg) for arg in sys.argv[sys.argv.index("--") + 1 :]]
    old = inspect(previous)
    new = inspect(current)
    result = {
        "before": old,
        "revised": new,
        "matching_water_samples": old["water_hashes"] == new["water_hashes"],
    }
    out.write_text(json.dumps(result, indent=2))
    if new["joined_tiles"]["max_gap_m"] > 0.001:
        raise ValueError("A shared elevation sample diverges by over 1 mm.")
    if new["surface_audit"]["issues"]:
        raise ValueError("Inspect the generated meshes listed in the surface audit.")
    if not result["matching_water_samples"] or len(new["maps"]) != 9:
        raise ValueError("Check water geometry and mapped materials before review.")
