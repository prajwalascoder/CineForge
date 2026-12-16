"""Freeze one registered stage recipe as measured, static mesh data only."""

import json
import math
import random
import sys
from pathlib import Path

import bmesh
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from recipes import RECIPES, STRUCTURES


def collapsed(mesh):
    if not mesh.uv_layers.active:
        return True
    mesh.calc_loop_triangles()
    coordinates = mesh.uv_layers.active.data
    for tri in mesh.loop_triangles:
        a, b, c = (coordinates[j].uv for j in tri.loops)
        determinant = (b - a).cross(c - a)
        if not math.isfinite(determinant) or abs(determinant) < 1e-12:
            return True
    return False


def project_faces(bm):
    # Deterministic per-face atlas for untextured meshes with missing or
    # collapsed UVs. Do not overwrite valid generator-authored islands.
    layer = bm.loops.layers.uv.verify()
    tiles = math.ceil(math.sqrt(len(bm.faces)))
    for index, face in enumerate(bm.faces):
        i, j = sorted(range(3), key=lambda k: abs(face.normal[k]))[:2]
        u, v = zip(*[(loop.vert.co[i], loop.vert.co[j]) for loop in face.loops])
        span = max(max(u) - min(u), max(v) - min(v))
        if span <= 0:
            raise ValueError("Unprojectable face in the model.")
        for loop, x, y in zip(face.loops, u, v):
            loop[layer].uv = (
                (index % tiles + 0.02 + 0.96 * (x - min(u)) / span) / tiles,
                (index // tiles + 0.02 + 0.96 * (y - min(v)) / span) / tiles,
            )


def inspect(mesh, repairs):
    if not mesh.materials or any(m is None for m in mesh.materials):
        raise ValueError(f"Assign materials on {mesh.name}.")
    bm = bmesh.new()
    try:
        bm.from_mesh(mesh)
        flat = [f for f in bm.faces if f.calc_area() <= 1e-14]
        uv_repair = collapsed(mesh)
        inconsistent = any(e.is_manifold and not e.is_contiguous for e in bm.edges)
        if flat or uv_repair or inconsistent:
            if flat:
                repairs.add("Removed zero-area faces")
                bmesh.ops.delete(bm, geom=flat, context="FACES")
            if inconsistent:
                repairs.add("Aligned adjacent normals")
                bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
            if uv_repair:
                repairs.add("Projected missing or collapsed UVs")
                bm.normal_update()
                project_faces(bm)
            bm.to_mesh(mesh)
            mesh.update()
        if (
            not mesh.polygons
            or collapsed(mesh)
            or any(f.area <= 1e-14 or f.normal.length < 0.99 for f in mesh.polygons)
            or any(len(e.link_faces) > 2 or e.is_wire for e in bm.edges)
            or any(e.is_manifold and not e.is_contiguous for e in bm.edges)
        ):
            raise ValueError(f"Unresolved topology or UV issue on {mesh.name}.")
        return sum(e.is_boundary for e in bm.edges)
    finally:
        bm.free()


def freeze(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    from kit import pivot, scene
    from worlds import build

    job = json.loads(path.read_bytes())
    generator = job["generator"]
    if generator not in STRUCTURES:
        raise ValueError("Unknown generator.")
    params = RECIPES[generator].validate(job["parameters"])
    random.seed(params["seed"])
    scene["detail"] = "full" if params["detail"] else "proxy"
    scene["seed"] = params["seed"]
    scene["world_start_s"] = 0
    root = pivot("Model")
    build(generator, root, None, 12, 1, job)
    scene.frame_set(0)
    graph = bpy.context.evaluated_depsgraph_get()
    output = set()
    repairs = set()
    open_edges = 0
    count = 0
    for source in root.children_recursive:
        if source.type == "EMPTY" or source.hide_render:
            continue
        if source.type not in ("MESH", "CURVE", "SURFACE"):
            raise ValueError("Only static geometry may enter the library.")
        evaluated = source.evaluated_get(graph)
        mesh = bpy.data.meshes.new_from_object(
            evaluated,
            preserve_all_data_layers=True,
            depsgraph=graph,
        )
        count += len(mesh.polygons)
        if count > 500000 or len(output) >= 4000:
            raise ValueError("Static model exceeds the local geometry budget.")
        mesh.transform(evaluated.matrix_world)
        mesh.update()
        open_edges += inspect(mesh, repairs)
        output.add(bpy.data.objects.new(source.name + " baked", mesh))
    if count <= 12:
        raise ValueError("Insufficient geometry for a reusable model.")
    bpy.data.libraries.write(str(path.with_name(job["asset_id"] + ".blend")), output)
    report = {
        "attempts": 2 if repairs else 1,
        "repairs": sorted(repairs),
        "open_edges": open_edges,
    }
    path.with_name("mesh.json").write_text(json.dumps(report))


if __name__ == "__main__":
    freeze(Path(sys.argv[sys.argv.index("--") + 1]))
