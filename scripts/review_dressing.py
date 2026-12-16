"""Offline hero foliage and boulders for the forest-floor inspection."""

import hashlib
import json
from math import radians
from pathlib import Path


def validate(directory):
    root = Path(directory).resolve(strict=True)
    manifest = Path(__file__).resolve().parents[1] / "assets/phase76-nature.json"
    for entry in json.loads(manifest.read_text()):
        path = (root / entry["path"]).resolve(strict=True)
        if not path.is_relative_to(root) or path.stat().st_size != entry["bytes"]:
            raise ValueError(f"Unexpected file or size for {entry['path']}")
        if hashlib.sha256(path.read_bytes()).hexdigest() != entry["sha256"]:
            raise ValueError(f"Checksum failed for {entry['path']}")
    return root


def dress(directory, grade):
    import bpy
    from imports import measure, read
    from kit import pivot, texture_image
    from mathutils import Vector

    root = validate(directory)
    for name, layout in [
        (
            "namaqualand_boulders_01",
            [
                (-6.45, -2.57, 1.06, -12, 0.151),
                (-7.45, -3.14, 1.53, 46, 0.138),
            ],
        ),
        (
            "fern_02",
            [
                (-6.20, -1.99, 1.10, 116, 0.035),
                (-7.18, -2.27, 1.34, 17, 0.036),
                (-7.93, -2.35, 0.91, 219, 0.026),
                (-6.78, -1.63, 0.61, -39, 0.028),
            ],
        ),
    ]:
        models = sorted(
            read(str(root / name / f"{name}_1k.gltf")), key=lambda o: o.name
        )
        if len(models) != len(layout) or any(
            o.type != "MESH" or o.parent or not o.data.uv_layers for o in models
        ):
            raise ValueError("Unexpected dressing asset topology")
        if name == "fern_02":
            alpha = texture_image(
                str(root / name / "textures/fern_02_alpha_1k.png"), data=True
            )
            for mat in {o.active_material for o in models}:
                tree = mat.node_tree
                shader = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED")
                mask = tree.nodes.new("ShaderNodeTexImage")
                mask.image = alpha
                tree.links.new(mask.outputs["Color"], shader.inputs["Alpha"])
        for model, (x, y, span, yaw, sink) in zip(models, layout, strict=True):
            lo, hi = measure([model])
            scale = span / max((hi - lo)[:2])
            anchor = pivot(name + " | preview", (x, y, grade(x, y) - sink))
            anchor.scale = (scale,) * 3
            anchor.rotation_euler.z = radians(yaw)
            model.location -= Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))
            model.parent = anchor
            anchor["source"] = f"https://polyhaven.com/a/{name}"
            anchor["review"] = "Preview only. Illustrative scale and placement."
    bpy.context.view_layer.update()
