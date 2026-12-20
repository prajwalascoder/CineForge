"""Prepare separate, reversible static proxies for already inspected models."""

import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from imports import measure, read


def generate(path, axis, span, target):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    objects = read(path, axis)
    if any(
        o.type not in ("MESH", "EMPTY")
        or o.animation_data
        or o.constraints
        or o.instance_type != "NONE"
        or o.modifiers
        or (o.type == "MESH" and o.data.shape_keys)
        for o in objects
    ):
        raise ValueError(
            "Prepare an unanimated static mesh without modifiers, instances or constraints first"
        )
    lo, hi = measure(objects)
    scale = span / max(hi - lo)
    holder = bpy.data.objects.new("Metres · grounded proxy", None)
    bpy.context.scene.collection.objects.link(holder)
    holder.scale = (scale,) * 3
    holder.location = -scale * Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))
    for obj in objects:
        if not obj.parent:
            obj.parent = holder
    meshes = [o for o in objects if o.type == "MESH"]
    # Do not destroy the source geometry or reduce already small parts.
    levels = {}
    for key, ratio in [("mid", 0.50), ("far", 0.15)]:
        for obj in meshes:
            if len(obj.data.polygons) >= 512:
                mod = obj.modifiers.get("Distance proxy") or obj.modifiers.new(
                    "Distance proxy", "DECIMATE"
                )
                mod.ratio = ratio
                mod.use_collapse_triangulate = True
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        evaluated = [o.evaluated_get(dg) for o in meshes]
        low, high = measure(evaluated)
        if any(not o.data.polygons for o in evaluated):
            raise ValueError("Decimation removed part of the asset")
        levels[key] = {
            "ratio": ratio,
            "polygons": sum(len(o.data.polygons) for o in evaluated),
            "dimensions_m": list(high - low),
            "lowest_z_m": low.z,
            "review_required": True,
        }
        bpy.ops.wm.save_as_mainfile(
            filepath=str(target / f"{key}.blend"), compress=True, copy=True
        )
    (target / "levels.json").write_text(json.dumps(levels))


if __name__ == "__main__":
    path, axis, span, target = sys.argv[sys.argv.index("--") + 1 :]
    generate(path, axis, float(span), Path(target))
